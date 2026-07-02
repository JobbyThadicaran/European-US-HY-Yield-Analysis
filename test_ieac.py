import yfinance as yf
ticker = yf.Ticker("IEAC.AS") # or IEAC.L
info = ticker.info
print(info.get('yield'))
print(info.get('dividendYield'))
print(info.keys())
