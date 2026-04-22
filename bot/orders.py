import logging
from dataclasses import dataclass
from typing import Optional

from .client import BinanceFuturesClient, BinanceAPIError
from .validators import SymbolFilters, validate_all

logger = logging.getLogger("bot.orders")


@dataclass
class OrderResult:
    order_id:        int
    symbol:          str
    side:            str
    order_type:      str
    status:          str
    orig_qty:        str
    executed_qty:    str
    avg_price:       str
    price:           str
    stop_price:      Optional[str]
    client_order_id: str
    raw:             dict

    @classmethod
    def from_response(cls, data: dict) -> "OrderResult":
        return cls(
            order_id        = data["orderId"],
            symbol          = data["symbol"],
            side            = data["side"],
            order_type      = data["type"],
            status          = data["status"],
            orig_qty        = data.get("origQty", "0"),
            executed_qty    = data.get("executedQty", "0"),
            avg_price       = data.get("avgPrice", "0"),
            price           = data.get("price", "0"),
            stop_price      = data.get("stopPrice", None),
            client_order_id = data.get("clientOrderId", ""),
            raw             = data,
        )

def _get_filters(client: BinanceFuturesClient, symbol: str) -> SymbolFilters:
    logger.info(f"Fetching exchange info for {symbol}")
    try:
        info = client.get_exchange_info(symbol)
        symbols = info.get("symbols", [])
        symbol_info = next(
            (s for s in symbols if s["symbol"] == symbol.upper()), None
        )
        if not symbol_info:
            raise ValueError(f"Symbol '{symbol}' not found on exchange.")
        filters = SymbolFilters.from_exchange_info(symbol_info)
        logger.debug(
            f"Filters loaded | step_size={filters.step_size} "
            f"tick_size={filters.tick_size} min_qty={filters.min_qty}"
        )
        return filters
    except BinanceAPIError as e:
        logger.error(f"Failed to fetch exchange info: {e}")
        raise


def place_market_order(
    client:   BinanceFuturesClient,
    symbol:   str,
    side:     str,
    quantity: float,
) -> OrderResult:

    filters = _get_filters(client, symbol)

    validated = validate_all(
        symbol     = symbol,
        side       = side,
        order_type = "MARKET",
        quantity   = quantity,
        filters    = filters,
    )

    qty_str = filters.round_quantity(validated["quantity"])

    params = {
        "symbol":   validated["symbol"],
        "side":     validated["side"],
        "type":     "MARKET",
        "quantity": qty_str,
    }

    logger.info(
        f"Placing MARKET order | "
        f"{validated['side']} {qty_str} {validated['symbol']}"
    )

    try:
        response = client.place_order(**params)
        result = OrderResult.from_response(response)
        logger.info(
            f"MARKET order placed successfully | "
            f"orderId={result.order_id} status={result.status} "
            f"executedQty={result.executed_qty} avgPrice={result.avg_price}"
        )
        return result
    except BinanceAPIError as e:
        logger.error(f"MARKET order failed | code={e.code} msg={e.message}")
        raise


def place_limit_order(
    client:   BinanceFuturesClient,
    symbol:   str,
    side:     str,
    quantity: float,
    price:    float,
) -> OrderResult:

    filters = _get_filters(client, symbol)

    validated = validate_all(
        symbol     = symbol,
        side       = side,
        order_type = "LIMIT",
        quantity   = quantity,
        price      = price,
        filters    = filters,
    )

    # 3. Round to correct precision
    qty_str   = filters.round_quantity(validated["quantity"])
    price_str = filters.round_price(validated["price"])

    params = {
        "symbol":      validated["symbol"],
        "side":        validated["side"],
        "type":        "LIMIT",
        "quantity":    qty_str,
        "price":       price_str,
        "timeInForce": "GTC",
    }

    logger.info(
        f"Placing LIMIT order | "
        f"{validated['side']} {qty_str} {validated['symbol']} @ {price_str}"
    )

    try:
        response = client.place_order(**params)
        result = OrderResult.from_response(response)
        logger.info(
            f"LIMIT order placed successfully | "
            f"orderId={result.order_id} status={result.status} "
            f"price={result.price} executedQty={result.executed_qty}"
        )
        return result
    except BinanceAPIError as e:
        logger.error(f"LIMIT order failed | code={e.code} msg={e.message}")
        raise


def place_stop_order(
    client:     BinanceFuturesClient,
    symbol:     str,
    side:       str,
    quantity:   float,
    price:      float,
    stop_price: float,
) -> OrderResult:

    filters = _get_filters(client, symbol)

    validated = validate_all(
        symbol     = symbol,
        side       = side,
        order_type = "STOP",
        quantity   = quantity,
        price      = price,
        stop_price = stop_price,
        filters    = filters,
    )

    qty_str        = filters.round_quantity(validated["quantity"])
    price_str      = filters.round_price(validated["price"])
    stop_price_str = filters.round_price(validated["stop_price"])

    params = {
        "symbol":    validated["symbol"],
        "side":      validated["side"],
        "type":      "STOP",
        "quantity":  qty_str,
        "price":     price_str,
        "stopPrice": stop_price_str,
        "timeInForce": "GTC",
    }

    logger.info(
        f"Placing STOP order | "
        f"{validated['side']} {qty_str} {validated['symbol']} "
        f"@ {price_str} trigger={stop_price_str}"
    )

    try:
        response = client.place_order(**params)
        result = OrderResult.from_response(response)
        logger.info(
            f"STOP order placed successfully | "
            f"orderId={result.order_id} status={result.status} "
            f"stopPrice={result.stop_price}"
        )
        return result
    except BinanceAPIError as e:
        logger.error(f"STOP order failed | code={e.code} msg={e.message}")
        raise