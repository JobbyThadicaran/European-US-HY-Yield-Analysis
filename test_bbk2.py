import pandas as pd
import requests
import io

url = "https://api.statistiken.bundesbank.de/rest/data/BBSSY/D.REN.EUR.A607.000000WT7070.A?detail=dataonly"
headers = {'Accept': 'text/csv'}
response = requests.get(url, headers=headers)
df = pd.read_csv(io.StringIO(response.text))
print(df.head())
print("Columns:", df.columns)
