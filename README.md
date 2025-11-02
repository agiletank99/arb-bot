# Minimal Crypto Arbitrage Bot (Inter-Exchange)

A lightweight **inter-exchange arbitrage monitor** using `ccxt` for price discovery on **Binance** and **Kraken**.
It detects when buying on one exchange and selling on the other yields an **effective edge** above your threshold,
optionally sends **Telegram alerts**, and can be extended to auto-trade.

> ⚠️ Educational use only. Trading involves risk. Always start in **DRY_RUN**.

## Features
- Monitors multiple symbols (e.g., `BTC/USDT,ETH/USDT`)
- Computes **effective edge** after spread + taker-fee assumptions
- Optional **Telegram** alerts
- **DRY_RUN** mode by default (no orders)
- Clean, extensible Python code

## Quick Start

1) Create a virtualenv (recommended)
```
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```
2) Install dependencies
```
pip install -r requirements.txt
```
3) Configure environment
- Copy `.env.example` to `.env`
- Fill exchange API keys (optional for price-only monitoring)
- Fill Telegram bot token & chat id if you want alerts
- Keep `DRY_RUN=true` while testing

4) Run the bot
```
python arb_bot.py
```

## How the Edge is Calculated

For each symbol:
- Fetch best ask on Exchange A and best bid on Exchange B.
- Gross edge = (sell - buy) / buy * 100
- Effective edge = gross edge - taker fees (both legs) - slippage buffer

By default, the bot **does NOT place orders**. You can extend `execute_trade_pair()` to add real orders
once you are comfortable and have funds **pre-positioned** on both exchanges to avoid transfer delays.

## Notes & Tips
- Keep funds pre-positioned on both exchanges to execute simultaneously.
- Start with small sizes and high MIN_EDGE_PCT (e.g., 0.7–1.0%).
- Account for withdrawal fees only if you plan to rebalance across exchanges.
- Consider rate limits and API permissions (enable trading if/when you implement orders).

## Extending to Auto-Trade
- Implement authenticated `create_order` for market/limit on each side.
- Add fail-safe logic (if one leg fails, hedge or immediately exit).
- Track inventory and rebalance logic over time.
- Persist logs and PnL (SQLite/CSV).

## Legal / Risk
- Check terms of service: some venues restrict HFT/market-making activity.
- Know your tax obligations.
- No strategy is risk-free. This is a starting framework, not financial advice.