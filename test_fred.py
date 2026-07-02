import pandas_datareader.data as web
import datetime

start = datetime.datetime(2023, 1, 1)
end = datetime.datetime(2023, 1, 10)

candidates = [
    "BAMLEC0A0CM"
]

for c in candidates:
    try:
        df = web.DataReader(c, 'fred', start, end)
        print(f"SUCCESS: {c} - {df.columns[0]}")
    except Exception as e:
        print(f"FAILED: {c}")

