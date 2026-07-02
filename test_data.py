import yfinance as yf
import pandas as pd
import datetime

# Test German 10Y Bund yield from Yahoo Finance
tickers_to_test = ["^DE10Y-YY", "DE10Y=X", "^DE10Y"]
for t in tickers_to_test:
    ticker = yf.Ticker(t)
    history = ticker.history(period="1mo")
    if not history.empty:
        print(f"SUCCESS: {t} works for German 10Y!")
        break
else:
    print("FAILED to find Yahoo Finance ticker for German 10Y")
