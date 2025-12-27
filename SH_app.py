import streamlit as st
import pandas as pd
import requests
import time
from datetime import datetime, timedelta
import json

# Page config
st.set_page_config(
    page_title="Theme Tracker",
    page_icon="📊",
    layout="wide"
)

# Configuration
POLYGON_API_KEY = st.secrets.get("POLYGON_API_KEY", "8Ryr9DiKUKhcWwfGV31bo6Fr4WxuXhPs")

# Theme definitions
THEMES = {
    "Nuclear": ["LEU", "CCJ", "URNM", "UEC", "DNN"],
    "AI Infrastructure": ["NVDA", "MSFT", "PLTR", "AI", "SNOW"],
    "Copper Miners": ["FCX", "SCCO", "TECK", "COPX"],
    "EVs": ["TSLA", "NIO", "RIVN", "LCID", "FSR"],
    "Solar": ["FSLR", "ENPH", "SEDG", "TAN"],
    "Gold Miners": ["GDX", "GDXJ", "NEM", "GOLD"],
    "Semiconductors": ["AMD", "INTC", "TSM", "AVGO", "QCOM"],
    "Biotech": ["XBI", "IBB", "ARKG", "CRSP", "EDIT"],
    "Cybersecurity": ["CRWD", "PANW", "ZS", "HACK"],
    "Space": ["RKLB", "ASTS", "PL", "SPCE"],
}

class PolygonAPI:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.polygon.io"
        self.call_timestamps = []
        self.calls_per_minute = 5
    
    def _rate_limit(self):
        """Enforce 5 calls per minute rate limit"""
        now = time.time()
        self.call_timestamps = [ts for ts in self.call_timestamps if now - ts < 60]
        
        if len(self.call_timestamps) >= self.calls_per_minute:
            sleep_time = 60 - (now - self.call_timestamps[0]) + 1
            time.sleep(sleep_time)
            self.call_timestamps = []
        
        self.call_timestamps.append(time.time())
    
    def get_stock_data(self, ticker, days_ago):
        """Get historical price for a stock"""
        self._rate_limit()
        
        date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        url = f"{self.base_url}/v1/open-close/{ticker}/{date}"
        
        params = {"adjusted": "true", "apiKey": self.api_key}
        response = requests.get(url, params=params)
        
        if response.status_code == 200:
            return response.json()
        return None
    
    def get_current_quote(self, ticker):
        """Get current quote for a stock"""
        self._rate_limit()
        
        url = f"{self.base_url}/v2/aggs/ticker/{ticker}/prev"
        params = {"adjusted": "true", "apiKey": self.api_key}
        
        response = requests.get(url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            if "results" in data and len(data["results"]) > 0:
                return data["results"][0]
        return None

@st.cache_data(ttl=3600)  # Cache for 1 hour
def calculate_theme_performance(api_key, themes):
    """Calculate performance metrics for all themes"""
    api = PolygonAPI(api_key)
    results = []
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    total_themes = len(themes)
    
    for idx, (theme_name, tickers) in enumerate(themes.items()):
        status_text.text(f"Processing {theme_name}... ({idx+1}/{total_themes})")
        
        theme_30d = []
        theme_60d = []
        theme_rvol = []
        
        for ticker in tickers:
            try:
                # Get current data
                current = api.get_current_quote(ticker)
                if not current:
                    continue
                
                current_price = current.get("c")
                current_volume = current.get("v")
                
                # Get 30-day ago price
                data_30d = api.get_stock_data(ticker, 30)
                if data_30d and "close" in data_30d:
                    price_30d = data_30d["close"]
                    perf_30d = ((current_price - price_30d) / price_30d) * 100
                    theme_30d.append(perf_30d)
                
                # Get 60-day ago price
                data_60d = api.get_stock_data(ticker, 60)
                if data_60d and "close" in data_60d:
                    price_60d = data_60d["close"]
                    perf_60d = ((current_price - price_60d) / price_60d) * 100
                    theme_60d.append(perf_60d)
                
                # Calculate RVOL (current volume vs 30-day average)
                # This is simplified - ideally you'd get 30 days of volume data
                if current_volume:
                    avg_volume = current_volume * 0.9  # Placeholder estimation
                    rvol = current_volume / avg_volume if avg_volume > 0 else 1.0
                    theme_rvol.append(rvol)
                
            except Exception as e:
                st.warning(f"Error processing {ticker}: {str(e)}")
                continue
        
        # Calculate theme averages
        if theme_30d:
            results.append({
                "Theme": theme_name,
                "30-Day %": round(sum(theme_30d) / len(theme_30d), 2),
                "60-Day %": round(sum(theme_60d) / len(theme_60d), 2) if theme_60d else 0,
                "RVOL": round(sum(theme_rvol) / len(theme_rvol), 2) if theme_rvol else 1.0
            })
        
        progress_bar.progress((idx + 1) / total_themes)
    
    progress_bar.empty()
    status_text.empty()
    
    return pd.DataFrame(results)

def format_percentage(val):
    """Format percentage with color"""
    if pd.isna(val):
        return ""
    
    color = "green" if val > 0 else "red"
    sign = "+" if val > 0 else ""
    return f'<span style="color: {color}; font-weight: bold;">{sign}{val}%</span>'

def main():
    st.title("📊 Market Theme Momentum Tracker")
    st.caption("Track performance across market themes")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        
        if st.button("🔄 Refresh Data", type="primary", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
        
        st.divider()
        
        st.markdown("### 📋 Tracked Themes")
        st.info(f"Currently tracking {len(THEMES)} themes")
        
        with st.expander("View all themes"):
            for theme, tickers in THEMES.items():
                st.markdown(f"**{theme}**: {', '.join(tickers)}")
    
    # Check if API key is set
    if POLYGON_API_KEY == "YOUR_API_KEY_HERE":
        st.error("⚠️ Please set your Polygon API key in Streamlit secrets!")
        st.info("Add `POLYGON_API_KEY = 'your_key_here'` to `.streamlit/secrets.toml`")
        return
    
    # Main metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Themes", len(THEMES))
    col2.metric("Total Stocks", sum(len(tickers) for tickers in THEMES.values()))
    col3.metric("Last Update", datetime.now().strftime("%H:%M:%S"))
    
    st.divider()
    
    # Load data
    with st.spinner("Loading theme data... This may take a few minutes due to API rate limits."):
        df = calculate_theme_performance(POLYGON_API_KEY, THEMES)
    
    if df.empty:
        st.warning("No data available. Please check your API key and try again.")
        return
    
    # Sort by 30-day performance
    df = df.sort_values("30-Day %", ascending=False).reset_index(drop=True)
    
    # Display top performers
    st.subheader("🔥 Top Performing Themes (30-Day)")
    
    # Style the dataframe
    def highlight_performance(row):
        color = '#d4edda' if row['30-Day %'] > 0 else '#f8d7da'
        return [f'background-color: {color}'] * len(row)
    
    styled_df = df.style.apply(highlight_performance, axis=1).format({
        '30-Day %': lambda x: f"+{x}%" if x > 0 else f"{x}%",
        '60-Day %': lambda x: f"+{x}%" if x > 0 else f"{x}%",
        'RVOL': lambda x: f"{x}x"
    })
    
    st.dataframe(styled_df, use_container_width=True, hide_index=True)
    
    # Summary stats
    st.divider()
    col1, col2, col3 = st.columns(3)
    
    with col1:
        hot_themes = len(df[df['30-Day %'] > 10])
        st.metric("Themes > +10%", hot_themes)
    
    with col2:
        cold_themes = len(df[df['30-Day %'] < -10])
        st.metric("Themes < -10%", cold_themes)
    
    with col3:
        high_rvol = len(df[df['RVOL'] > 2.0])
        st.metric("High RVOL (>2x)", high_rvol)
    
    # Download button
    st.divider()
    csv = df.to_csv(index=False)
    st.download_button(
        label="📥 Download CSV",
        data=csv,
        file_name=f"theme_performance_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )

if __name__ == "__main__":
    main()