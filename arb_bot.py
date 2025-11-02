import os
import time
import requests
import ccxt
from dotenv import load_dotenv
from datetime import datetime
import pytz

load_dotenv()

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
SYMBOLS = [s.strip() for s in os.getenv("SYMBOLS", "BTC/USDT,ETH/USDT").split(",")]
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "3"))
MIN_EDGE_PCT = float(os.getenv("MIN_EDGE_PCT", "0.40"))
TRADE_NOTIONAL = float(os.getenv("TRADE_NOTIONAL", "100"))

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

TZ = pytz.timezone("Europe/Rome")

TAKER_FEE_BINANCE = 0.08 / 100   # 0.08%
TAKER_FEE_KRAKEN  = 0.16 / 100   # 0.16%
SLIPPAGE_BUFFER   = 0.05 / 100   # 0.05%

def now_str():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %Z")

def send_telegram(msg: str):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg})
    except Exception as e:
        print(f"[{now_str()}] Telegram error: {e}")

def create_exchanges():
    binance = ccxt.binance({"enableRateLimit": True, "options": {"defaultType": "spot"}})
    kraken = ccxt.kraken({"enableRateLimit": True})

    if os.getenv("BINANCE_API_KEY") and os.getenv("BINANCE_API_SECRET"):
        binance.apiKey = os.getenv("BINANCE_API_KEY")
        binance.secret = os.getenv("BINANCE_API_SECRET")

    if os.getenv("KRAKEN_API_KEY") and os.getenv("KRAKEN_API_SECRET"):
        kraken.apiKey = os.getenv("KRAKEN_API_KEY")
        kraken.secret = os.getenv("KRAKEN_API_SECRET")

    return binance, kraken

def fetch_best_prices(ex, symbol):
    try:
        ob = ex.fetch_order_book(symbol, limit=5)
        asks = ob.get("asks", [])
        bids = ob.get("bids", [])
        best_ask = asks[0][0] if asks else None
        best_bid = bids[0][0] if bids else None
        return best_ask, best_bid
    except Exception as e:
        print(f"[{now_str()}] {ex.id} book error {symbol}: {e}")
        return None, None

def calc_effective_edge(buy_price, sell_price):
    if not buy_price or not sell_price:
        return None, None, None
    gross_edge = (sell_price - buy_price) / buy_price * 100.0
    fee_pct = (TAKER_FEE_BINANCE + TAKER_FEE_KRAKEN) * 100.0
    effective_edge = gross_edge - fee_pct - (SLIPPAGE_BUFFER * 100.0)
    return gross_edge, fee_pct, effective_edge

def notional_to_amount(price, notional):
    if not price:
        return None
    amt = notional / price
    return round(amt, 6)

def opportunity_str(symbol, buy_leg, buy_price, sell_leg, sell_price, eff_edge, gross_edge, fee_pct):
    return (f"🟢 ARB {symbol} | Buy {buy_leg} @ {buy_price:.6f} → Sell {sell_leg} @ {sell_price:.6f} | "
            f"Gross {gross_edge:.3f}% | Fees {fee_pct:.3f}% | Effective {eff_edge:.3f}%")

def execute_trade_pair(buy_ex, sell_ex, symbol, buy_price, sell_price, amount):
    if DRY_RUN:
        print(f"[{now_str()}] DRY_RUN trade: BUY {symbol} on {buy_ex.id} amount {amount}, SELL on {sell_ex.id} amount {amount}")
        return True
    else:
        # Implement real orders here with proper error handling
        print(f"[{now_str()}] (Simulated) Executed live orders for {symbol} amount {amount}")
        return True

def main():
    print(f"[{now_str()}] Starting arbitrage monitor | DRY_RUN={DRY_RUN} | MIN_EDGE_PCT={MIN_EDGE_PCT}%")
    binance, kraken = create_exchanges()

    while True:
        try:
            for symbol in SYMBOLS:
                b_ask, b_bid = fetch_best_prices(binance, symbol)
                k_ask, k_bid = fetch_best_prices(kraken, symbol)

                # Path 1: Buy on Binance (ask), sell on Kraken (bid)
                if b_ask and k_bid:
                    gross, fees, eff = calc_effective_edge(b_ask, k_bid)
                    if eff is not None and eff >= MIN_EDGE_PCT:
                        msg = opportunity_str(symbol, "Binance", b_ask, "Kraken", k_bid, eff, gross, fees)
                        print(f"[{now_str()}] {msg}")
                        send_telegram(msg)
                        amt = notional_to_amount(b_ask, TRADE_NOTIONAL)
                        execute_trade_pair(binance, kraken, symbol, b_ask, k_bid, amt)

                # Path 2: Buy on Kraken (ask), sell on Binance (bid)
                if k_ask and b_bid:
                    gross, fees, eff = calc_effective_edge(k_ask, b_bid)
                    if eff is not None and eff >= MIN_EDGE_PCT:
                        msg = opportunity_str(symbol, "Kraken", k_ask, "Binance", b_bid, eff, gross, fees)
                        print(f"[{now_str()}] {msg}")
                        send_telegram(msg)
                        amt = notional_to_amount(k_ask, TRADE_NOTIONAL)
                        execute_trade_pair(kraken, binance, symbol, k_ask, b_bid, amt)

            time.sleep(POLL_INTERVAL)
        except KeyboardInterrupt:
            print(f"\\n[{now_str()}] Stopping...")
            break
        except Exception as e:
            print(f"[{now_str()}] Loop error: {e}")
            time.sleep(2)

if __name__ == "__main__":
    main()