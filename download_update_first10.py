#!/usr/bin/env python3
import os
from datetime import datetime, timedelta
from pytz import timezone

import pandas as pd
import yfinance as yf
import talib

# Config
TICKER_FILE_PATH = r"D:\1 TECHNICAL ANALYSIS\s&p500stocks.csv"
OUTPUT_DIR = r"D:\1 TECHNICAL ANALYSIS\S&PDailyData"
DAYS = 365
MAX_TICKERS = 10
EASTERN = timezone("US/Eastern")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Read tickers
tickers_df = pd.read_csv(TICKER_FILE_PATH)
tickers = tickers_df["Ticker"].astype(str).str.strip().tolist()[:MAX_TICKERS]

start_date = (datetime.utcnow() - timedelta(days=DAYS)).strftime("%Y-%m-%d")
end_date = datetime.utcnow().strftime("%Y-%m-%d")

failed = []

for ticker in tickers:
    try:
        data = yf.download(ticker, start=start_date, end=end_date, interval="1d", progress=False)
        if not isinstance(data, pd.DataFrame) or data.empty:
            failed.append(ticker)
            continue

        # Normalize timezone: yfinance may return tz-aware or naive index
        if isinstance(data.index, pd.DatetimeIndex):
            if data.index.tz is None:
                data.index = data.index.tz_localize("UTC").tz_convert(EASTERN)
            else:
                data.index = data.index.tz_convert(EASTERN)

        # Keep required columns
        expected = {"Open", "High", "Low", "Close", "Volume"}
        if not expected.issubset(set(data.columns)):
            failed.append(ticker)
            continue
        df = data.loc[:, ["Open", "High", "Low", "Close", "Volume"]].copy()

        # Technicals
        df["EMA5"] = talib.EMA(df["Close"].values, timeperiod=5)
        df["EMA21"] = talib.EMA(df["Close"].values, timeperiod=21)
        df["EMA26"] = talib.EMA(df["Close"].values, timeperiod=26)
        df["ATR50"] = talib.ATR(df["High"].values, df["Low"].values, df["Close"].values, timeperiod=50)

        out_path = os.path.join(OUTPUT_DIR, f"{ticker.upper()}.csv")
        df.to_csv(out_path)
        print(f"{ticker}: saved -> {out_path}")

    except Exception as e:
        print(f"{ticker}: error -> {e}")
        failed.append(ticker)

if failed:
    print("Failed tickers:", ", ".join(sorted(set(failed))))
else:
    print("All tickers processed successfully.")