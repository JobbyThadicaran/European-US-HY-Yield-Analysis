import pandas as pd
import requests
import io

url = "https://api.statistiken.bundesbank.de/rest/data/BBSSY/D.REN.EUR.A607.000000WT7070.A"
headers = {'Accept': 'text/csv'}
response = requests.get(url, headers=headers)
print("Status code (BBSSY):", response.status_code)

url2 = "https://api.statistiken.bundesbank.de/rest/data/BBK01/WT3220"
response2 = requests.get(url2, headers=headers)
print("Status code (BBK01):", response2.status_code)
if response2.status_code == 200:
    df = pd.read_csv(io.StringIO(response2.text))
    print(df.head())
    print("Columns:", df.columns)
