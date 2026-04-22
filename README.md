# Binance Futures Testnet Trading Bot (CLI)

A small Python CLI application to place USDT-M futures orders on Binance Futures Testnet using direct REST API calls.

---

## 🚀 Features

- Place `MARKET` and `LIMIT` orders
- Support both sides: `BUY` and `SELL`
- Bonus: `STOP` order support
- CLI input with validation and clear error messages
- Clean, modular architecture:
  - `bot/client.py` → API client + request signing
  - `bot/orders.py` → order execution logic
  - `bot/validators.py` → input + exchange rule validation
  - `bot/logging_config.py` → structured logging
  - `cli.py` → CLI entry point
- JSON logging for:
  - API requests
  - responses
  - validation events
  - errors

Logs are stored in:
```
logs/trading_bot.log
```

---

## 📦 Requirements

- Python 3.10+
- Binance Futures Testnet account
- API Key and Secret
- Base URL:
```
https://testnet.binancefuture.com
```

---

## 🔑 Getting Testnet API Keys

1. Go to: https://testnet.binancefuture.com  
2. Register / Login  
3. Create API Key + Secret  
4. Copy them into your `.env` file  

---

## ⚙️ Setup

```bash
# from project root
uv venv .venv
source .venv/bin/activate
uv pip install -e .
```

---

## 🔐 Environment Variables

Create a `.env` file in the project root:

```env
API_KEY=your_binance_testnet_api_key
SECRET_KEY=your_binance_testnet_secret_key
BASE_URL=https://testnet.binancefuture.com
```

---

## ▶️ Run

```bash
source .venv/bin/activate
trading-bot --help
```

Or:

```bash
python cli.py --help
```

---

## 🧪 Usage Examples

### MARKET Order

```bash
trading-bot --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

### LIMIT Order

```bash
trading-bot --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.002 --price 80000
```

> Note: Quantity is chosen to satisfy minimum notional requirements.

---

### STOP Order (Bonus)

```bash
trading-bot --symbol BTCUSDT --side SELL --type STOP --quantity 0.002 --price 79000 --stop-price 79500
```

---

## 📊 Output

The CLI displays:

- Order request summary
- Order response details:
  - `orderId`
  - `status`
  - `executedQty`
  - `avgPrice` (if available)
- Success / failure messages

---

## 🧾 Logging

- File: `logs/trading_bot.log`
- Format: JSON
- Includes:
  - API requests (sanitized)
  - responses
  - validation events
  - errors

---

## 📁 Sample Logs (Submission Requirement)

The `logs/` directory contains:

- `market_order.log` → successful MARKET order
- `limit_order.log` → successful LIMIT order

These demonstrate:
- working API integration
- proper logging
- correct order execution

---

## ⚠️ Validation & Error Handling

The application handles:

- Invalid input (symbol, side, quantity, etc.)
- Missing required parameters
- Exchange constraints:
  - step size
  - tick size
  - minimum notional
- API errors from Binance
- Network failures and timeouts

---

## 🧠 Assumptions

- Only Binance Futures Testnet (USDT-M) is supported
- Exchange constraints are fetched dynamically via `exchangeInfo`
- Minimum notional is validated locally for LIMIT and STOP orders
- Focus is on order placement flow (not trading strategies or risk management)

---

## 🏗️ Project Structure

```
trading_bot/
  bot/
    client.py
    orders.py
    validators.py
    logging_config.py
  cli.py
  logs/
  README.md
  requirements.txt / pyproject.toml
```

---

## ✅ Quick Sanity Check

Run:

```bash
trading-bot --help
```

If you see available options, the setup is correct.

---

## 📌 Notes

- This project uses **direct REST API calls** (no external Binance SDK)
- Designed for clarity, validat