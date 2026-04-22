import os
import logging
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from dotenv import load_dotenv
from time import perf_counter

from bot.logging_config import setup_logging
from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.orders import place_market_order, place_limit_order, place_stop_order

load_dotenv()
setup_logging()

logger  = logging.getLogger("bot.cli")
console = Console()
app     = typer.Typer(
    name="trading-bot",
    help="Binance Futures Testnet Trading Bot — place MARKET, LIMIT, and STOP orders.",
    add_completion=False,
)


def print_request_summary(
    symbol:     str,
    side:       str,
    order_type: str,
    quantity:   float,
    price:      Optional[float] = None,
    stop_price: Optional[float] = None,
) -> None:
    lines = [
        f"[bold]Symbol    :[/bold]  {symbol}",
        f"[bold]Side      :[/bold]  {side}",
        f"[bold]Type      :[/bold]  {order_type}",
        f"[bold]Quantity  :[/bold]  {quantity}",
    ]
    if price is not None:
        lines.append(f"[bold]Price     :[/bold]  {price}")
    if stop_price is not None:
        lines.append(f"[bold]Stop Price:[/bold]  {stop_price}")

    content = "\n".join(lines)
    console.print(
        Panel(content, title="[bold yellow]Order Request[/bold yellow]", box=box.ROUNDED)
    )


def print_order_result(result) -> None:
    table = Table(
        title="[bold green] Order Placed Successfully[/bold green]",
        box=box.SIMPLE_HEAVY,
        show_header=True,
        header_style="bold cyan",
    )

    table.add_column("Field",    style="bold white", width=20)
    table.add_column("Value",    style="green")

    table.add_row("Order ID",        str(result.order_id))
    table.add_row("Symbol",          result.symbol)
    table.add_row("Side",            result.side)
    table.add_row("Type",            result.order_type)
    table.add_row("Status",          result.status)
    table.add_row("Original Qty",    result.orig_qty)
    table.add_row("Executed Qty",    result.executed_qty)
    table.add_row("Avg Price",       result.avg_price)

    if result.price and result.price != "0":
        table.add_row("Limit Price",     result.price)

    if result.stop_price:
        table.add_row("Stop Price",      result.stop_price)

    table.add_row("Client Order ID", result.client_order_id)

    console.print(table)


def print_error(title: str, message: str) -> None:
    console.print(
        Panel(
            f"[red]{message}[/red]",
            title=f"[bold red]❌ {title}[/bold red]",
            box=box.ROUNDED,
        )
    )


def load_credentials() -> tuple[str, str, str]:

    api_key    = os.getenv("API_KEY")
    secret_key = os.getenv("SECRET_KEY")
    base_url   = os.getenv("BASE_URL", "https://testnet.binancefuture.com")

    if not api_key:
        print_error("Missing Credentials", "API_KEY not found. Check your .env file.")
        raise typer.Exit(code=1)

    if not secret_key:
        print_error("Missing Credentials", "SECRET_KEY not found. Check your .env file.")
        raise typer.Exit(code=1)

    return api_key, secret_key, base_url


@app.command()
def place_order(
    symbol: str = typer.Option(
        ...,
        "--symbol", "-s",
        help="Trading pair symbol. Example: BTCUSDT",
    ),
    side: str = typer.Option(
        ...,
        "--side",
        help="Order side: BUY or SELL",
    ),
    order_type: str = typer.Option(
        ...,
        "--type", "-t",
        help="Order type: MARKET, LIMIT, or STOP",
    ),
    quantity: float = typer.Option(
        ...,
        "--quantity", "-q",
        help="Order quantity. Example: 0.001",
    ),
    price: Optional[float] = typer.Option(
        None,
        "--price", "-p",
        help="Limit price. Required for LIMIT and STOP orders.",
    ),
    stop_price: Optional[float] = typer.Option(
        None,
        "--stop-price",
        help="Stop trigger price. Required for STOP orders.",
    ),
) -> None:
    """
    Place a futures order on Binance Testnet.

    Examples:\n
        python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001\n
        python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 80000\n
        python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.001 --price 79000 --stop-price 79500
    """

    order_type_upper = order_type.strip().upper()
    side_upper       = side.strip().upper()
    symbol_upper     = symbol.strip().upper()

    logger.info(
        f"CLI invoked | symbol={symbol_upper} side={side_upper} "
        f"type={order_type_upper} qty={quantity} price={price} stop={stop_price}"
    )

    # ── Early checks for required fields ─────────────────
    if order_type_upper in ("LIMIT", "STOP") and price is None:
        print_error(
            "Missing Argument",
            f"--price is required for {order_type_upper} orders."
        )
        raise typer.Exit(code=1)

    if order_type_upper == "STOP" and stop_price is None:
        print_error(
            "Missing Argument",
            "--stop-price is required for STOP orders."
        )
        raise typer.Exit(code=1)

    print_request_summary(
        symbol     = symbol_upper,
        side       = side_upper,
        order_type = order_type_upper,
        quantity   = quantity,
        price      = price,
        stop_price = stop_price,
    )

    api_key, secret_key, base_url = load_credentials()

    client = BinanceFuturesClient(
        api_key    = api_key,
        secret_key = secret_key,
        base_url   = base_url,
    )

    try:
        if order_type_upper == "MARKET":
            result = place_market_order(
                client   = client,
                symbol   = symbol_upper,
                side     = side_upper,
                quantity = quantity,
            )

        elif order_type_upper == "LIMIT":
            result = place_limit_order(
                client   = client,
                symbol   = symbol_upper,
                side     = side_upper,
                quantity = quantity,
                price    = price,
            )

        elif order_type_upper == "STOP":
            result = place_stop_order(
                client     = client,
                symbol     = symbol_upper,
                side       = side_upper,
                quantity   = quantity,
                price      = price,
                stop_price = stop_price,
            )

        else:
            print_error(
                "Invalid Order Type",
                f"'{order_type}' is not supported. Use MARKET, LIMIT, or STOP."
            )
            raise typer.Exit(code=1)


    except ValueError as e:
        # Bad input caught by validators.py
        logger.warning(f"Validation error: {e}")
        print_error("Validation Error", str(e))
        raise typer.Exit(code=1)

    except BinanceAPIError as e:
        # API rejected the order
        logger.error(f"API error [{e.code}]: {e.message}")
        print_error("API Error", f"[{e.code}]: {e.message}")
        raise typer.Exit(code=1)

    except Exception as e:
        # Network failure, timeout, anything unexpected
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print_error("Unexpected Error", str(e))
        raise typer.Exit(code=1)
    print_order_result(result)
    logger.info(f"Command completed successfully | orderId={result.order_id}")


if __name__ == "__main__":
    app()
