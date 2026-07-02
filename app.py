import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas_datareader.data as web
import datetime
import requests
import io
import os
import statsmodels.api as sm
from dotenv import load_dotenv

# Try importing google-generativeai, but handle if it fails or API key is missing
try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False

load_dotenv()

st.set_page_config(page_title="European/US Credit Strategy", layout="wide")
st.title("European/US Credit Strategy Dashboard")

# -----------------------------------------------------------------------------
# Data Fetching
# -----------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def load_data():
    end = datetime.datetime.now()
    start = end - datetime.timedelta(days=3 * 365) # 3 years of data
    
    # 1. Fetch FRED data
    # BAMLC0A0CM: US IG OAS (percent)
    # BAMLH0A0HYM2: US HY OAS (percent)
    # BAMLHE00EHYIOAS: Euro HY OAS (percent)
    # DGS10: US 10Y Treasury Yield (percent)
    fred_series = {
        'US_IG_OAS': 'BAMLC0A0CM',
        'US_HY_OAS': 'BAMLH0A0HYM2',
        'EUR_HY_OAS': 'BAMLHE00EHYIOAS',
        'US_10Y_Yield': 'DGS10'
    }
    df_fred = web.DataReader(list(fred_series.values()), 'fred', start, end)
    df_fred.columns = list(fred_series.keys())
    
    # Convert OAS from percent to basis points
    for col in ['US_IG_OAS', 'US_HY_OAS', 'EUR_HY_OAS']:
        df_fred[col] = df_fred[col] * 100
        
    # 2. Fetch Bundesbank data (German 10Y Bund Yield)
    # Series: BBSSY.D.REN.EUR.A607.000000WT7070.A
    url = "https://api.statistiken.bundesbank.de/rest/data/BBSSY/D.REN.EUR.A607.000000WT7070.A?detail=dataonly"
    headers = {'Accept': 'text/csv'}
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            df_bbk = pd.read_csv(io.StringIO(response.text), sep=';')
            df_bbk = df_bbk[['TIME_PERIOD', 'OBS_VALUE']].rename(columns={'TIME_PERIOD': 'Date', 'OBS_VALUE': 'EUR_10Y_Yield'})
            df_bbk['Date'] = pd.to_datetime(df_bbk['Date'])
            df_bbk['EUR_10Y_Yield'] = pd.to_numeric(df_bbk['EUR_10Y_Yield'], errors='coerce')
            df_bbk.set_index('Date', inplace=True)
        else:
            df_bbk = pd.DataFrame(columns=['EUR_10Y_Yield'])
    except Exception as e:
        df_bbk = pd.DataFrame(columns=['EUR_10Y_Yield'])

    # Merge data
    df = df_fred.join(df_bbk, how='outer')
    df = df.ffill().dropna()
    
    return df

# -----------------------------------------------------------------------------
# Calculations
# -----------------------------------------------------------------------------
def calculate_metrics(df):
    # Rolling 1-year (252 trading days) percentile and z-score
    rolling_window = 252
    
    metrics = {}
    for col in ['US_IG_OAS', 'US_HY_OAS', 'EUR_HY_OAS']:
        if len(df) > 0:
            latest = df[col].iloc[-1]
            window_data = df[col].iloc[-rolling_window:]
            pctile = (window_data < latest).mean() * 100
            zscore = (latest - window_data.mean()) / window_data.std()
            
            # 1-day change
            change = latest - df[col].iloc[-2]
            
            metrics[col] = {
                'latest': latest,
                'change_1d': change,
                'pctile_1yr': pctile,
                'zscore_1yr': zscore
            }
            
    return metrics

def calculate_spread_decomposition(df, spread_col, yield_col, window=90):
    """
    Regress daily spread changes on daily yield changes over a rolling window.
    Returns the rolling beta (rates sensitivity).
    """
    df_diff = df[[spread_col, yield_col]].diff().dropna()
    
    betas = pd.Series(index=df_diff.index, dtype=float)
    
    for i in range(window, len(df_diff)):
        y = df_diff[spread_col].iloc[i-window:i]
        X = df_diff[yield_col].iloc[i-window:i]
        X = sm.add_constant(X)
        model = sm.OLS(y, X).fit()
        betas.iloc[i] = model.params[yield_col]
        
    return betas

# -----------------------------------------------------------------------------
# App Layout
# -----------------------------------------------------------------------------

data_load_state = st.text('Loading data from FRED and Bundesbank...')
df = load_data()
data_load_state.empty()

if df.empty:
    st.error("Failed to load data. Please try again later.")
    st.stop()

metrics = calculate_metrics(df)

# Sidebar for Euro IG input
st.sidebar.header("Euro IG Estimate")
st.sidebar.markdown("""
Since a broad daily Euro IG OAS index is not freely available, we proxy it using 
the **iShares Core € Corp Bond UCITS ETF (IEAC)**. 
""")
ieac_ytw = st.sidebar.number_input("IEAC Published Yield to Worst (%)", value=3.50, step=0.05)
latest_bund = df['EUR_10Y_Yield'].iloc[-1] if 'EUR_10Y_Yield' in df.columns else 2.50
euro_ig_spread_bps = (ieac_ytw - latest_bund) * 100

st.sidebar.markdown(f"**Calculated Euro IG Spread:** {euro_ig_spread_bps:.0f} bps")
st.sidebar.caption("Based on inputted YTW minus latest Bund yield.")


# Top level metrics
cols = st.columns(4)
col_mapping = [
    ('US IG', 'US_IG_OAS'),
    ('US HY', 'US_HY_OAS'),
    ('Euro HY', 'EUR_HY_OAS')
]

for idx, (label, col) in enumerate(col_mapping):
    m = metrics.get(col, {})
    cols[idx].metric(
        label=label,
        value=f"{m.get('latest', 0):.0f} bps",
        delta=f"{m.get('change_1d', 0):.0f} bps"
    )
    cols[idx].caption(f"1Yr %ile: {m.get('pctile_1yr', 0):.0f}th | Z: {m.get('zscore_1yr', 0):.2f}")

cols[3].metric(
    label="Euro IG (IEAC Proxy)",
    value=f"{euro_ig_spread_bps:.0f} bps",
    delta="N/A"
)
cols[3].caption("Lower frequency estimate based on ETF YTW")

st.markdown("---")

# -----------------------------------------------------------------------------
# Charts
# -----------------------------------------------------------------------------

col1, col2 = st.columns(2)

with col1:
    st.subheader("Credit Spreads Over Time")
    overlay = st.multiselect("Select series to plot:", 
                             ['US IG', 'US HY', 'Euro HY'], 
                             default=['US IG', 'Euro HY'])
    
    fig_spreads = go.Figure()
    if 'US IG' in overlay:
        fig_spreads.add_trace(go.Scatter(x=df.index, y=df['US_IG_OAS'], name='US IG'))
    if 'US HY' in overlay:
        fig_spreads.add_trace(go.Scatter(x=df.index, y=df['US_HY_OAS'], name='US HY'))
    if 'Euro HY' in overlay:
        fig_spreads.add_trace(go.Scatter(x=df.index, y=df['EUR_HY_OAS'], name='Euro HY'))
        
    fig_spreads.update_layout(height=400, yaxis_title="Spread (bps)", margin=dict(l=0, r=0, t=30, b=0))
    st.plotly_chart(fig_spreads, use_container_width=True)

with col2:
    st.subheader("Rates Overlay")
    target_spread = st.selectbox("Select Spread for Rates Overlay:", ['US IG', 'US HY', 'Euro HY'])
    
    fig_rates = make_subplots(specs=[[{"secondary_y": True}]])
    
    if target_spread == 'Euro HY':
        fig_rates.add_trace(go.Scatter(x=df.index, y=df['EUR_HY_OAS'], name='Euro HY Spread', line=dict(color='blue')), secondary_y=False)
        fig_rates.add_trace(go.Scatter(x=df.index, y=df['EUR_10Y_Yield'], name='German 10Y Yield', line=dict(color='orange', dash='dot')), secondary_y=True)
    elif target_spread == 'US IG':
        fig_rates.add_trace(go.Scatter(x=df.index, y=df['US_IG_OAS'], name='US IG Spread', line=dict(color='blue')), secondary_y=False)
        fig_rates.add_trace(go.Scatter(x=df.index, y=df['US_10Y_Yield'], name='US 10Y Yield', line=dict(color='orange', dash='dot')), secondary_y=True)
    elif target_spread == 'US HY':
        fig_rates.add_trace(go.Scatter(x=df.index, y=df['US_HY_OAS'], name='US HY Spread', line=dict(color='blue')), secondary_y=False)
        fig_rates.add_trace(go.Scatter(x=df.index, y=df['US_10Y_Yield'], name='US 10Y Yield', line=dict(color='orange', dash='dot')), secondary_y=True)
        
    fig_rates.update_layout(height=400, margin=dict(l=0, r=0, t=30, b=0))
    fig_rates.update_yaxes(title_text="Spread (bps)", secondary_y=False)
    fig_rates.update_yaxes(title_text="Yield (%)", secondary_y=True)
    st.plotly_chart(fig_rates, use_container_width=True)

st.markdown("---")

st.subheader("Spread Decomposition (90-Day Rolling Beta)")
st.markdown("Regressing daily spread changes against daily yield changes. A negative beta implies spreads tighten when yields rise (rates-driven), while a positive beta or moving toward zero indicates credit-driven moves.")

decomp_target = st.selectbox("Select Spread for Decomposition:", ['US IG', 'Euro HY'])
if decomp_target == 'US IG':
    betas = calculate_spread_decomposition(df, 'US_IG_OAS', 'US_10Y_Yield')
elif decomp_target == 'Euro HY':
    betas = calculate_spread_decomposition(df, 'EUR_HY_OAS', 'EUR_10Y_Yield')

fig_decomp = go.Figure()
fig_decomp.add_trace(go.Scatter(x=betas.index, y=betas.values, name='Rolling Beta (Spread Sensitivity to Yield)', fill='tozeroy'))
fig_decomp.add_hline(y=0, line_dash="dash", line_color="red")
fig_decomp.update_layout(height=300, yaxis_title="Beta (bps per 1% yield change)", margin=dict(l=0, r=0, t=30, b=0))
st.plotly_chart(fig_decomp, use_container_width=True)

# -----------------------------------------------------------------------------
# AI Market Note
# -----------------------------------------------------------------------------
st.markdown("---")
st.subheader("Strategist Market Note")

api_key = os.getenv("GEMINI_API_KEY")

if st.button("Generate Today's Note"):
    if not GENAI_AVAILABLE:
        st.error("The google-generativeai library is not installed.")
    elif not api_key:
        st.error("GEMINI_API_KEY is not set in the .env file. Please add it to generate the note.")
    else:
        with st.spinner("Writing note..."):
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            prompt = f"""
            You are a sell-side credit strategist on a trading desk. Write a short daily morning market note (2-3 sentences max).
            Tone: Short, declarative sentences. Numbers first, adjectives second. No filler. No introductory phrases like "It's worth noting".
            Match this register exactly: "Euro HY OAS widened 8bp to 342, tracking the broader risk-off move in equities rather than any single credit event. US IG held flat at 92, underscoring the divergence versus high yield this week."
            
            Here is today's data:
            - Euro HY OAS: {metrics['EUR_HY_OAS']['latest']:.0f} bps (change: {metrics['EUR_HY_OAS']['change_1d']:+.0f} bps, 1yr percentile: {metrics['EUR_HY_OAS']['pctile_1yr']:.0f}th)
            - US IG OAS: {metrics['US_IG_OAS']['latest']:.0f} bps (change: {metrics['US_IG_OAS']['change_1d']:+.0f} bps, 1yr percentile: {metrics['US_IG_OAS']['pctile_1yr']:.0f}th)
            - US HY OAS: {metrics['US_HY_OAS']['latest']:.0f} bps (change: {metrics['US_HY_OAS']['change_1d']:+.0f} bps, 1yr percentile: {metrics['US_HY_OAS']['pctile_1yr']:.0f}th)
            - Euro IG Proxy (IEAC ETF): {euro_ig_spread_bps:.0f} bps
            - German 10Y Yield: {latest_bund:.2f}%
            
            Write the note based on these numbers. Focus on the most significant moves or divergence.
            """
            
            try:
                response = model.generate_content(prompt)
                st.info(response.text)
            except Exception as e:
                st.error(f"Failed to generate note: {e}")
