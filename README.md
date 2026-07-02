# European & US Credit Strategy Dashboard

This dashboard is a practical tool for monitoring and analyzing European and US credit markets. It tracks daily movements in Investment Grade (IG) and High Yield (HY) credit spreads, overlaying them against risk-free rates (US Treasuries and German Bunds) to provide a clear view of market conditions. 

## Methodology

### Data Sources
* **US IG, US HY, and Euro HY Spreads**: Sourced daily from FRED using ICE BofA Option-Adjusted Spread (OAS) indices. These represent the extra yield required by investors over the risk-free rate, adjusted for embedded options (like call provisions).
* **Euro IG Spread**: Since a broad, daily Euro IG OAS index is not publicly available on FRED, we use the iShares Core € Corp Bond UCITS ETF (ticker IEAC) as a proxy. The spread is calculated by taking the ETF's published Yield to Worst and subtracting the current 10-year German Bund yield. This is treated as a lower-frequency estimate rather than a daily time series.
* **Risk-Free Rates**: The US 10-year Treasury yield is sourced from FRED. The 10-year German Bund yield is pulled directly from the Deutsche Bundesbank's SDMX web service, ensuring it is a primary, daily series rather than a secondary proxy.

### Current Level Context (Percentiles & Z-Scores)
Looking at a spread in isolation (e.g., "350 bps") provides little value without historical context. The dashboard calculates a rolling 1-year percentile and z-score for each series.
* **Percentile**: Indicates where today's spread sits relative to the last 252 trading days. A 90th percentile means spreads are wider than they have been 90% of the time over the past year (often indicating market stress).
* **Z-Score**: Measures how many standard deviations the current spread is away from its 1-year rolling average, helping identify extreme market moves.

### Spread Decomposition (Rolling Beta)
Credit spreads and risk-free rates often move together, but the driver of the move matters. If yields rise and spreads tighten, the move is largely rates-driven (investors are selling duration but remaining comfortable with credit risk). If both yields and spreads rise, it is a credit-driven selloff.

To separate these effects, the dashboard runs a rolling 90-day linear regression of daily spread changes against daily yield changes. The resulting slope (beta) is plotted over time. A negative beta confirms that credit is absorbing rates volatility, while a beta moving toward zero or turning positive suggests shifting fundamentals or credit-specific weakness.

### AI Strategist Note
The dashboard integrates a Large Language Model (Gemini) to generate a concise, daily market note. Rather than dropping numbers into a static template, the app passes the latest calculated metrics—daily changes, current levels, and percentiles—directly into the prompt. The model is instructed to write in the specific, declarative register of a sell-side credit strategist: leading with numbers, omitting filler, and highlighting divergences between markets.

## Running the Dashboard Locally

1. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Create a `.env` file in the root directory and add your Google Gemini API key to enable the AI note generator:
   ```text
   GEMINI_API_KEY=your_api_key_here
   ```
3. Run the Streamlit application:
   ```bash
   streamlit run app.py
   ```
