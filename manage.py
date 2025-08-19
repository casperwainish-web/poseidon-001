#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import osimport MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta

# === CONFIG ===
ACCOUNT_BALANCE = 1000  # Set your test balance here
RISK_PER_TRADE = 0.05   # 5%
RR_RATIO = 3            # 1:3
SYMBOLS = ["USDJPY", "AUDUSD"]
TIMEFRAME = mt5.TIMEFRAME_H1  # Change to H4 or D1 later
LOOKBACK_CANDLES = 500

# === INIT MT5 ===
if not mt5.initialize():
    print("Initialize failed")
    mt5.shutdown()

# === Fetch Historical Data ===
def fetch_data(symbol):
    rates = mt5.copy_rates_from(symbol, TIMEFRAME, datetime.now() - timedelta(days=30), LOOKBACK_CANDLES)
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    return df

# === Detect Impulse Move (3 candles) ===
def detect_impulse(df):
    for i in range(len(df) - 5):
        c1, c2, c3 = df.iloc[i], df.iloc[i+1], df.iloc[i+2]
        if c1['close'] > c1['open'] and c2['close'] > c2['open'] and c3['close'] > c3['open']:
            zone_low = min(c1['low'], c2['low'], c3['low'])
            zone_high = max(c1['high'], c2['high'], c3['high'])
            return i+3, zone_low, zone_high, 'buy'
        elif c1['close'] < c1['open'] and c2['close'] < c2['open'] and c3['close'] < c3['open']:
            zone_low = min(c1['low'], c2['low'], c3['low'])
            zone_high = max(c1['high'], c2['high'], c3['high'])
            return i+3, zone_low, zone_high, 'sell'
    return None

# === Simulate Trade ===
def simulate_trade(df, entry_idx, zone_low, zone_high, direction):
    for i in range(entry_idx, len(df)):
        candle = df.iloc[i]
        entry_price = candle['close']

        if direction == 'buy' and zone_low <= candle['low'] <= zone_high:
            sl = zone_low
            tp = entry_price + RR_RATIO * (entry_price - sl)
        elif direction == 'sell' and zone_high >= candle['high'] >= zone_low:
            sl = zone_high
            tp = entry_price - RR_RATIO * (sl - entry_price)
        else:
            continue

        risk_amount = ACCOUNT_BALANCE * RISK_PER_TRADE
        pip_value = 0.01 if entry_price > 100 else 0.0001
        position_size = risk_amount / abs(entry_price - sl)

        # Check if TP or SL hit first
        for j in range(i+1, min(i+25, len(df))):
            next_candle = df.iloc[j]
            if direction == 'buy':
                if next_candle['low'] <= sl:
                    return 'Loss', entry_price, sl, tp, position_size
                elif next_candle['high'] >= tp:
                    return 'Win', entry_price, sl, tp, position_size
            else:
                if next_candle['high'] >= sl:
                    return 'Loss', entry_price, sl, tp, position_size
                elif next_candle['low'] <= tp:
                    return 'Win', entry_price, sl, tp, position_size
        break
    return 'No Entry', None, None, None, None

# === Main Runner ===
for symbol in SYMBOLS:
    df = fetch_data(symbol)
    result = detect_impulse(df)

    if result:
        idx, zone_low, zone_high, direction = result
        trade = simulate_trade(df, idx, zone_low, zone_high, direction)
        print(f"{symbol} | {direction.upper()} | Result: {trade[0]} | Entry: {trade[1]} | SL: {trade[2]} | TP: {trade[3]} | Lot: {trade[4]:.2f}")
    else:
        print(f"{symbol} | No valid impulse found.")

mt5.shutdown()

import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'poseidon 001.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
