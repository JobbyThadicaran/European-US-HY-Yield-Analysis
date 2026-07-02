import pandas_datareader.data as web
import datetime

start = datetime.datetime(2023, 1, 1)
end = datetime.datetime(2023, 1, 10)

candidates = ["BAMLC0A0CM", "DGS10"]

for c in candidates:
    df = web.DataReader(c, 'fred', start, end)
    print(df.head())
