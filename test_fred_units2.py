import pandas_datareader.data as web
import datetime

end = datetime.datetime.now()
start = end - datetime.timedelta(days=30)

candidates = ["BAMLC0A0CM"]

for c in candidates:
    df = web.DataReader(c, 'fred', start, end)
    print(df.tail())
