import requests
import logging
import hashlib
import hmac
import time
import json
from urllib.parse import urlencode
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger("bot.client")


class BinanceAPIError(Exception):
    def __init__(self, code, message, raw=None):
        self.code = code
        self.message = message
        self.raw = raw or {}
        super().__init__(f"Binance error [{code}]: {message}")


class BinanceFuturesClient:

    def __init__(self, api_key, secret_key, base_url):
        self.api_key = api_key
        self.secret_key = secret_key
        self.base_url = base_url
        self.session = self._build_session()

    def _build_session(self):
        session = requests.Session()
        session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded"
        })
        retry = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        return session

    def _sign(self, params: dict) -> dict:
        """Add timestamp and HMAC-SHA256 signature to params."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.secret_key.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method, endpoint, params=None, signed=False):
        params = params or {}
        url = f"{self.base_url}{endpoint}"

        if signed:
            params = self._sign(params)

        safe_params = {k: v for k, v in params.items() if k != "signature"}
        logger.debug(f"→ {method} {endpoint} | params: {safe_params}")

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params if method == "GET" else None,
                data=params if method == "POST" else None,
                timeout=10
            )
        except requests.exceptions.ConnectionError:
            logger.error("Connection failed — check internet or base URL")
            raise
        except requests.exceptions.Timeout:
            logger.error("Request timed out after 10 seconds")
            raise

        return self._handle_response(response, endpoint)

    def _summarize_for_log(self, endpoint, data):
        if endpoint == "/fapi/v1/exchangeInfo" and isinstance(data, dict):
            symbols = data.get("symbols", [])
            first_symbol = symbols[0].get("symbol") if symbols else None
            return {
                "timezone": data.get("timezone"),
                "serverTime": data.get("serverTime"),
                "symbolCount": len(symbols),
                "firstSymbol": first_symbol,
            }

        try:
            if len(json.dumps(data, default=str)) <= 1200:
                return data
        except Exception:
            pass

        return {"summary": "response omitted (too large)"}

    def _handle_response(self, response, endpoint):
        try:
            data = response.json()
        except Exception:
            logger.error(f"Non-JSON response: {response.text}")
            raise

        if not response.ok or (isinstance(data, dict) and "code" in data and data["code"] < 0):
            code = data.get("code", response.status_code)
            message = data.get("msg", "Unknown error")
            logger.error(f"API error [{code}]: {message}")
            raise BinanceAPIError(code=code, message=message, raw=data)

        summary = self._summarize_for_log(endpoint, data)
        logger.debug(f"← Response {response.status_code}: {summary}")
        return data

    def get_exchange_info(self, symbol):
        return self._request("GET", "/fapi/v1/exchangeInfo", {"symbol": symbol}, signed=False)

    def get_mark_price(self, symbol):
        return self._request("GET", "/fapi/v1/premiumIndex", {"symbol": symbol}, signed=False)

    def place_order(self, **params):
        return self._request("POST", "/fapi/v1/order", params, signed=True)
