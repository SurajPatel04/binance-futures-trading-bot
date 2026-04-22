import logging
from decimal import Decimal, ROUND_DOWN
from dataclasses import dataclass

logger = logging.getLogger("bot.validators")

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}


@dataclass
class SymbolFilters:
    price_precision:  int     = 2
    qty_precision:    int     = 3
    min_qty:          Decimal = Decimal("0.001")
    max_qty:          Decimal = Decimal("1000000")
    min_price:        Decimal = Decimal("0.01")
    max_price:        Decimal = Decimal("1000000")
    tick_size:        Decimal = Decimal("0.01")
    step_size:        Decimal = Decimal("0.001")
    min_notional:     Decimal = Decimal("5")

    @classmethod
    def from_exchange_info(cls, symbol_info: dict) -> "SymbolFilters":

        filters = {}
        for f in symbol_info.get("filters", []):
            filters[f["filterType"]] = f

        lot    = filters.get("LOT_SIZE", {})
        price  = filters.get("PRICE_FILTER", {})
        notion = filters.get("MIN_NOTIONAL", {})

        step_size = Decimal(lot.get("stepSize", "0.001"))
        tick_size = Decimal(price.get("tickSize", "0.01"))

        return cls(
            price_precision = symbol_info.get("pricePrecision", 2),
            qty_precision   = symbol_info.get("quantityPrecision", 3),
            min_qty         = Decimal(lot.get("minQty", "0.001")),
            max_qty         = Decimal(lot.get("maxQty", "1000000")),
            min_price       = Decimal(price.get("minPrice", "0.01")),
            max_price       = Decimal(price.get("maxPrice", "1000000")),
            tick_size       = tick_size,
            step_size       = step_size,
            min_notional    = Decimal(notion.get("notional", "5")),
        )

    def round_quantity(self, qty: float) -> str:
        d = Decimal(str(qty)).quantize(self.step_size, rounding=ROUND_DOWN)
        return format(d, "f")

    def round_price(self, price: float) -> str:
        d = Decimal(str(price)).quantize(self.tick_size, rounding=ROUND_DOWN)
        return format(d, "f")



def _is_step_aligned(value: Decimal, step: Decimal) -> bool:
    if step <= 0:
        return True
    return (value % step) == 0


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not s:
        raise ValueError("Symbol cannot be empty.")
    if not s.isalnum():
        raise ValueError(
            f"Invalid symbol '{s}'. Must be alphanumeric e.g. BTCUSDT."
        )
    logger.debug(f"Symbol validated: {s}")
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValueError(
            f"Side '{side}' is invalid. Must be one of: {VALID_SIDES}."
        )
    logger.debug(f"Side validated: {s}")
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type '{order_type}' is invalid. "
            f"Must be one of: {VALID_ORDER_TYPES}."
        )
    logger.debug(f"Order type validated: {t}")
    return t


def validate_quantity(qty: float, filters: SymbolFilters = None) -> float:
    if qty is None:
        raise ValueError("Quantity is required.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive. Got: {qty}")
    if filters:
        d = Decimal(str(qty))
        if d < filters.min_qty:
            raise ValueError(
                f"Quantity {qty} is below the minimum allowed: {filters.min_qty}."
            )
        if d > filters.max_qty:
            raise ValueError(
                f"Quantity {qty} exceeds the maximum allowed: {filters.max_qty}."
            )
        if not _is_step_aligned(d, filters.step_size):
            raise ValueError(
                f"Quantity {qty} must be a multiple of step size {filters.step_size}."
            )
    logger.debug(f"Quantity validated: {qty}")
    return qty


def validate_price(
    price: float,
    order_type: str,
    filters: SymbolFilters = None
) -> float:
    if order_type in ("LIMIT", "STOP"):
        if price is None or price <= 0:
            raise ValueError(
                f"A positive price is required for {order_type} orders."
            )
        if filters:
            d = Decimal(str(price))
            if d < filters.min_price:
                raise ValueError(
                    f"Price {price} is below the minimum allowed: {filters.min_price}."
                )
            if d > filters.max_price:
                raise ValueError(
                    f"Price {price} exceeds the maximum allowed: {filters.max_price}."
                )
            if not _is_step_aligned(d, filters.tick_size):
                raise ValueError(
                    f"Price {price} must be a multiple of tick size {filters.tick_size}."
                )
    logger.debug(f"Price validated: {price}")
    return price


def validate_stop_price(stop_price: float, order_type: str) -> float:
    if order_type == "STOP":
        if stop_price is None or stop_price <= 0:
            raise ValueError(
                "A positive stop_price is required for STOP orders."
            )
    logger.debug(f"Stop price validated: {stop_price}")
    return stop_price

def validate_all(
    symbol:     str,
    side:       str,
    order_type: str,
    quantity:   float,
    price:      float = None,
    stop_price: float = None,
    filters:    SymbolFilters = None,
) -> dict:

    result = {
        "symbol":     validate_symbol(symbol),
        "side":       validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity":   validate_quantity(quantity, filters),
        "price":      validate_price(price, order_type, filters),
        "stop_price": validate_stop_price(stop_price, order_type),
    }

    # For LIMIT/STOP orders, we can validate minimum notional locally.
    if filters and result["order_type"] in ("LIMIT", "STOP"):
        notional = Decimal(str(result["quantity"])) * Decimal(str(result["price"]))
        if notional < filters.min_notional:
            raise ValueError(
                f"Order notional {notional} is below minimum {filters.min_notional}."
            )

    logger.info(
        f"Validation passed | "
        f"{result['order_type']} {result['side']} "
        f"{result['quantity']} {result['symbol']}"
    )
    return result
