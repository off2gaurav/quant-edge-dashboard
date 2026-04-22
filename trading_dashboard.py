import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# PAGE CONFIG & THEME
# ============================================================================

st.set_page_config(
    layout="wide",
    page_title="⚡ Quant Edge Dashboard",
    initial_sidebar_state="collapsed"
)

# Brutalist Dark Theme
st.markdown("""
<style>
    .stApp {
        background-color: #0a0a0a;
        color: #e0e0e0;
    }
    .stMetric {
        background-color: #1a1a1a;
        padding: 15px;
        border: 1px solid #333;
        border-radius: 4px;
    }
    h1 {
        color: #00ff41;
        font-family: 'Courier New', monospace;
        letter-spacing: 2px;
    }
    h2, h3 {
        color: #00ff41;
        font-family: 'Courier New', monospace;
    }
    .stDataFrame {
        border: 1px solid #333;
        background-color: #1a1a1a;
    }
    .stButton>button {
        background-color: #00ff41;
        color: #0a0a0a;
        font-weight: bold;
        border: none;
        border-radius: 4px;
    }
    .stButton>button:hover {
        background-color: #00cc33;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #1a1a1a;
        color: #888;
    }
    .stTabs [aria-selected="true"] {
        background-color: #00ff41;
        color: #0a0a0a;
    }
    .stSuccess {
        background-color: #0d3d0d;
        border: 1px solid #00ff41;
        color: #00ff41;
    }
    .stError {
        background-color: #3d0d0d;
        border: 1px solid #ff4444;
        color: #ff4444;
    }
    .stWarning {
        background-color: #3d3d0d;
        border: 1px solid #ffaa00;
        color: #ffaa00;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# NIFTY 500 SYMBOLS (Curated Top 100 - Fastest to Load)
# ============================================================================

NIFTY_500_SYMBOLS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
    "HINDUNILVR.NS", "ITC.NS", "SBIN.NS", "BHARTIARTL.NS", "BAJFINANCE.NS",
    "LT.NS", "KOTAKBANK.NS", "AXISBANK.NS", "ASIANPAINT.NS", "MARUTI.NS",
    "HCLTECH.NS", "WIPRO.NS", "TITAN.NS", "ULTRACEMCO.NS", "SUNPHARMA.NS",
    "ADANIPORTS.NS", "ONGC.NS", "NTPC.NS", "POWERGRID.NS", "TATAMOTORS.NS",
    "TECHM.NS", "NESTLEIND.NS", "TATASTEEL.NS", "COALINDIA.NS", "BAJAJFINSV.NS",
    "JSWSTEEL.NS", "GAIL.NS", "RIL.NS", "DRREDDY.NS", "CIPLA.NS",
    "LUPIN.NS", "BRITANNIA.NS", "MARICO.NS", "PIDILITIND.NS", "GODREJIND.NS",
    "HEROMOTOCORP.NS", "EICHERMOT.NS", "BAJAJHOSTING.NS", "M_MFIN.NS", "SBICARD.NS",
    "SBILIFE.NS", "HDFC.NS", "HDFC2.NS", "AMBUJACEM.NS", "SHREECEM.NS",
    "INDUSINDBK.NS", "FEDERALBNK.NS", "AUBANK.NS", "IDFCBANK.NS", "BANKINDIA.NS",
    "IDBI.NS", "IDBIBANK.NS", "YESBANK.NS", "SBIN.NS", "ICICIPRULI.NS",
    "HDFCAMC.NS", "BAJAJFINSV.NS", "MOTILALOSWL.NS", "DMART.NS", "PAGEIND.NS",
    "MULTIBHP.NS", "GRASIM.NS", "CGPOWER.NS", "HAVELLS.NS", "HONEYWELL.NS",
    "ABB.NS", "SIEMENS.NS", "ATUL.NS", "BHARATGEAR.NS", "EIDPARRY.NS",
    "EXIDEIND.NS", "CUMMINSIND.NS", "KPIT.NS", "MOTHERSUMI.NS", "BOSCHLTD.NS",
    "APOLLO.NS", "APOLPHARM.NS", "AXISBANK.NS", "BANKNIFTY.NS", "NIFTYNXT50.NS",
    "NIFTY50.NS", "NIFTYJR.NS", "NIFTYIT.NS", "NIFTYPHARMA.NS", "NIFTYAUTO.NS",
    "NIFTYBANK.NS", "NIFTYMETAL.NS", "NIFTYPSE.NS", "NIFTYENERGY.NS", "NIFTYREALTY.NS"
]

NIFTY_SECTORS = {
    "IT": "^CNXIT",
    "AUTO": "^CNXAUTO",
    "PHARMA": "^CNXPHARMA",
    "METAL": "^CNXMETAL",
    "BANK": "^CNXBANK",
    "FMCG": "^CNXFMCG",
    "REALTY": "^CNXREALTY",
    "ENERGY": "^CNXENERGY",
    "INFRA": "^CNXINFRA",
    "MEDIA": "^CNXMEDIA"
}

GLOBAL_TICKERS = {
    "DXY": "DX-Y.NYB",
    "US 10Y": "^TNX",
    "BRENT": "BZ=F",
    "INDIAVIX": "^INDIAVIX"
}

# ============================================================================
# CACHING STRATEGY
# ============================================================================

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_global_macro():
    """Tier 0: Global macro (24h cache)"""
    data = {}
    for name, ticker in GLOBAL_TICKERS.items():
        try:
            df = yf.download(ticker, period="5d", interval="1d", progress=False)
            if not df.empty:
                data[name] = df['Close'].iloc[-1]
            else:
                data[name] = None
        except Exception as e:
            data[name] = None
    return data

@st.cache_data(ttl=86400, show_spinner=False)
def calculate_sector_strength():
    """Rank sectors by ROC vs Nifty 50 (Smart Money Flow)"""
    try:
        nifty50 = yf.download("^NSEI", period="6mo", interval="1d", progress=False)
        if nifty50.empty or len(nifty50) < 60:
            return pd.DataFrame()
    except:
        return pd.DataFrame()
    
    sectors = []
    
    for name, ticker in NIFTY_SECTORS.items():
        try:
            df = yf.download(ticker, period="6mo", interval="1d", progress=False)
            if df.empty or len(df) < 60:
                continue
            
            # 1M and 3M ROC
            roc_1m = ((df['Close'].iloc[-1] / df['Close'].iloc[-20]) - 1) * 100
            roc_3m = ((df['Close'].iloc[-1] / df['Close'].iloc[-60]) - 1) * 100
            
            nifty_roc_1m = ((nifty50['Close'].iloc[-1] / nifty50['Close'].iloc[-20]) - 1) * 100
            nifty_roc_3m = ((nifty50['Close'].iloc[-1] / nifty50['Close'].iloc[-60]) - 1) * 100
            
            rel_strength = (roc_1m - nifty_roc_1m) + (roc_3m - nifty_roc_3m)
            
            sectors.append({
                "Sector": name,
                "1M_ROC_%": round(roc_1m, 2),
                "3M_ROC_%": round(roc_3m, 2),
                "RS_Score": round(rel_strength, 2)
            })
            
            time.sleep(0.2)
        except:
            continue
    
    if not sectors:
        return pd.DataFrame()
    
    df = pd.DataFrame(sectors).sort_values("RS_Score", ascending=False)
    return df

@st.cache_data(ttl=86400, show_spinner=False)
def tier1_discovery_scan(symbols_list):
    """Tier 1: Stage 2, 52W Base, Darvas Box"""
    results = []
    
    total = len(symbols_list)
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for idx, symbol in enumerate(symbols_list):
        try:
            # Fetch data
            daily = yf.download(symbol, period="1y", interval="1d", progress=False)
            weekly = yf.download(symbol, period="2y", interval="1wk", progress=False)
            
            if daily.empty or weekly.empty or len(daily) < 250 or len(weekly) < 40:
                continue
            
            # === SIGNAL 1: Weekly Stage 2 Crossover ===
            weekly['SMA10'] = weekly['Close'].rolling(10).mean()
            weekly['SMA30'] = weekly['Close'].rolling(30).mean()
            weekly['VolAvg'] = weekly['Volume'].rolling(10).mean()
            
            if len(weekly) >= 2:
                stage2_cross = (
                    weekly['SMA10'].iloc[-1] > weekly['SMA30'].iloc[-1] and
                    weekly['SMA10'].iloc[-2] <= weekly['SMA30'].iloc[-2] and
                    weekly['Volume'].iloc[-1] > 2 * weekly['VolAvg'].iloc[-1]
                )
            else:
                stage2_cross = False
            
            # === SIGNAL 2: 52-Week Base Breakout ===
            high_52w = daily['High'].rolling(252).max()
            
            if len(daily) >= 2:
                base_breakout = daily['Close'].iloc[-1] > high_52w.iloc[-2]
            else:
                base_breakout = False
            
            # === SIGNAL 3: Darvas Box ===
            recent = daily.tail(20)
            if len(recent) >= 4:
                box_range = (recent['High'].max() - recent['Low'].min()) / recent['Low'].min()
                vol_avg_50 = daily['Volume'].rolling(50).mean().iloc[-1]
                
                darvas_breakout = (
                    box_range < 0.10 and
                    daily['Close'].iloc[-1] > recent['High'].max() and
                    daily['Volume'].iloc[-1] > 1.5 * vol_avg_50
                )
            else:
                darvas_breakout = False
            
            # Collect signal if any triggered
            if stage2_cross or base_breakout or darvas_breakout:
                signal = []
                if stage2_cross:
                    signal.append("STAGE2")
                if base_breakout:
                    signal.append("52W_BASE")
                if darvas_breakout:
                    signal.append("DARVAS")
                
                vol_surge = daily['Volume'].iloc[-1] / daily['Volume'].rolling(50).mean().iloc[-1]
                
                results.append({
                    "Symbol": symbol.replace(".NS", ""),
                    "Signal": " + ".join(signal),
                    "Price": round(daily['Close'].iloc[-1], 2),
                    "Vol_Surge": round(vol_surge, 2)
                })
        
        except Exception as e:
            pass
        
        # Update progress
        progress = (idx + 1) / total
        progress_bar.progress(progress)
        status_text.text(f"Scanned: {idx + 1}/{total}")
        
        time.sleep(0.05)  # Rate limit
    
    progress_bar.empty()
    status_text.empty()
    
    if not results:
        return pd.DataFrame()
    
    return pd.DataFrame(results).sort_values("Vol_Surge", ascending=False)

@st.cache_data(ttl=3600, show_spinner=False)
def tier2_vcp_scan(watchlist):
    """Tier 2: Volatility Contraction (VCP) - NR7 + Bollinger Squeeze"""
    results = []
    
    for symbol in watchlist:
        try:
            df = yf.download(symbol, period="1y", interval="1d", progress=False)
            if df.empty or len(df) < 200:
                continue
            
            df['SMA200'] = df['Close'].rolling(200).mean()
            df['SMA20'] = df['Close'].rolling(20).mean()
            df['Std20'] = df['Close'].rolling(20).std()
            df['BB_Upper'] = df['SMA20'] + 2 * df['Std20']
            df['BB_Lower'] = df['SMA20'] - 2 * df['Std20']
            df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['Close']
            df['Range'] = df['High'] - df['Low']
            
            # NR7 condition
            nr7 = df['Range'].iloc[-1] == df['Range'].tail(7).min()
            
            # VCP: Price above 200 SMA + Bollinger squeeze + NR7
            vcp_setup = (
                df['Close'].iloc[-1] > df['SMA200'].iloc[-1] and
                df['BB_Width'].iloc[-1] <= 0.07 and
                nr7
            )
            
            if vcp_setup:
                results.append({
                    "Symbol": symbol.replace(".NS", ""),
                    "Price": round(df['Close'].iloc[-1], 2),
                    "200_SMA": round(df['SMA200'].iloc[-1], 2),
                    "BB_Width": round(df['BB_Width'].iloc[-1], 4),
                    "Signal": "🎯 VCP COILED"
                })
            
            time.sleep(0.1)
        except:
            continue
    
    if not results:
        return pd.DataFrame()
    
    return pd.DataFrame(results)

@st.cache_data(ttl=3600, show_spinner=False)
def tier3_active_roster(watchlist):
    """Tier 3: Active trend rides (Perfect Slope + 20 SMA adhesion)"""
    results = []
    
    for symbol in watchlist:
        try:
            df = yf.download(symbol, period="1y", interval="1d", progress=False)
            if df.empty or len(df) < 200:
                continue
            
            df['SMA20'] = df['Close'].rolling(20).mean()
            df['SMA50'] = df['Close'].rolling(50).mean()
            df['SMA200'] = df['Close'].rolling(200).mean()
            df['VolAvg'] = df['Volume'].rolling(50).mean()
            
            # Perfect slope check
            if len(df) >= 10:
                perfect_slope = (
                    df['SMA20'].iloc[-1] > df['SMA50'].iloc[-1] > df['SMA200'].iloc[-1] and
                    df['SMA20'].iloc[-1] > df['SMA20'].iloc[-5] and
                    df['SMA50'].iloc[-1] > df['SMA50'].iloc[-10]
                )
            else:
                perfect_slope = False
            
            # 20 SMA adhesion (within ±2%)
            distance_from_20 = abs(df['Close'].iloc[-1] - df['SMA20'].iloc[-1]) / df['SMA20'].iloc[-1]
            adhesion = distance_from_20 <= 0.02
            
            # Exit conditions
            broke_50 = (
                df['Close'].iloc[-1] < df['SMA50'].iloc[-1] and
                df['Volume'].iloc[-1] > df['VolAvg'].iloc[-1]
            )
            
            overextended = (df['Close'].iloc[-1] / df['SMA200'].iloc[-1]) > 1.40
            
            status = "HOLD"
            if broke_50:
                status = "🔴 EXIT: Broke 50 SMA"
            elif overextended:
                status = "⚠️ CAUTION: +40% above 200"
            else:
                status = "✅ ACTIVE"
            
            if perfect_slope and adhesion and not broke_50:
                results.append({
                    "Symbol": symbol.replace(".NS", ""),
                    "Price": round(df['Close'].iloc[-1], 2),
                    "Dist_20SMA_%": round(distance_from_20 * 100, 2),
                    "Status": status
                })
            
            time.sleep(0.1)
        except:
            continue
    
    if not results:
        return pd.DataFrame()
    
    return pd.DataFrame(results)

def fetch_market_breadth():
    """Calculate % of Nifty 500 above key SMAs"""
    try:
        sample = NIFTY_500_SYMBOLS[:30]  # Fast calculation with sample
        above_50 = 0
        above_200 = 0
        total = 0
        
        for symbol in sample:
            try:
                df = yf.download(symbol, period="1y", interval="1d", progress=False)
                if df.empty or len(df) < 200:
                    continue
                
                df['SMA50'] = df['Close'].rolling(50).mean()
                df['SMA200'] = df['Close'].rolling(200).mean()
                
                last_close = df['Close'].iloc[-1]
                if last_close > df['SMA50'].iloc[-1]:
                    above_50 += 1
                if last_close > df['SMA200'].iloc[-1]:
                    above_200 += 1
                total += 1
                
                time.sleep(0.05)
            except:
                continue
        
        return {
            "above_50_pct": round((above_50 / total * 100), 1) if total > 0 else 0,
            "above_200_pct": round((above_200 / total * 100), 1) if total > 0 else 0,
            "total_scanned": total
        }
    except:
        return {"above_50_pct": 0, "above_200_pct": 0, "total_scanned": 0}

# ============================================================================
# UI LAYOUT
# ============================================================================

st.title("⚡ QUANT EDGE DASHBOARD")
st.caption("Stage 2 Analysis | VCP | Darvas | Smart Money Flow")

# Sidebar
with st.sidebar:
    st.header("⚙️ CONTROLS")
    
    custom_watchlist = st.text_area(
        "📊 Custom Watchlist",
        value="RELIANCE,TCS,INFY,HDFCBANK,ICICIBANK",
        help="Comma-separated NSE symbols (without .NS)"
    )
    
    st.divider()
    
    scan_tier1 = st.checkbox("Scan Tier 1 (Slow)", value=False, help="⚠️ Takes 5-10 min")
    
    if st.button("🔄 REFRESH DATA", use_container_width=True, key="refresh_btn"):
        st.cache_data.clear()
        st.rerun()

# Parse watchlist
watchlist_symbols = [s.strip() + ".NS" for s in custom_watchlist.split(",") if s.strip()]

# ============================================================================
# TIER 0: MACRO & SMART MONEY COMMAND CENTER
# ============================================================================

st.header("🌍 TIER 0: MACRO COMMAND CENTER")

with st.spinner("📡 Loading global macro indicators..."):
    macro = fetch_global_macro()

col1, col2, col3, col4 = st.columns(4)

with col1:
    dxy = macro.get('DXY')
    st.metric(
        "DXY",
        f"{dxy:.2f}" if dxy else "N/A",
        delta=None
    )

with col2:
    us10y = macro.get('US 10Y')
    st.metric(
        "US 10Y Yield %",
        f"{us10y:.2f}" if us10y else "N/A",
        delta=None
    )

with col3:
    brent = macro.get('BRENT')
    st.metric(
        "Brent Crude $",
        f"{brent:.2f}" if brent else "N/A",
        delta=None
    )

with col4:
    vix = macro.get('INDIAVIX')
    st.metric(
        "India VIX",
        f"{vix:.2f}" if vix else "N/A",
        delta=None
    )

# Market Breadth
st.subheader("📊 Market Breadth (Sample)")
with st.spinner("Calculating breadth..."):
    breadth = fetch_market_breadth()

col5, col6, col7 = st.columns(3)
col5.metric("% Above 50 SMA", f"{breadth['above_50_pct']:.1f}%")
col6.metric("% Above 200 SMA", f"{breadth['above_200_pct']:.1f}%")
col7.metric("Stocks Scanned", breadth['total_scanned'])

# ============================================================================
# TIER 0B: SECTOR ROTATION MATRIX
# ============================================================================

st.subheader("💰 SECTOR ROTATION (Smart Money Flow)")

with st.spinner("🔍 Ranking sectors by relative strength..."):
    sectors = calculate_sector_strength()

if not sectors.empty:
    st.dataframe(
        sectors,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Sector": st.column_config.TextColumn(width="medium"),
            "1M_ROC_%": st.column_config.NumberColumn(format="%.2f%%"),
            "3M_ROC_%": st.column_config.NumberColumn(format="%.2f%%"),
            "RS_Score": st.column_config.NumberColumn(format="%.2f")
        }
    )
    
    leading = sectors.head(3)['Sector'].tolist()
    lagging = sectors.tail(3)['Sector'].tolist()
    
    col_leading, col_lagging = st.columns(2)
    with col_leading:
        st.success(f"**🟢 LEADING:** {', '.join(leading)}")
    with col_lagging:
        st.error(f"**🔴 LAGGING:** {', '.join(lagging)}")
else:
    st.warning("⚠️ Unable to fetch sector data")

st.divider()

# ============================================================================
# TIER 1: DISCOVERY ENGINE
# ============================================================================

st.header("🔍 TIER 1: DISCOVERY ENGINE")
st.caption("Breakouts: Stage 2 Weekly Cross + 52W Base + Darvas Box")

if scan_tier1:
    with st.spinner("🔎 Scanning Nifty 500 for macro breakouts (this takes 3-5 min)..."):
        tier1_results = tier1_discovery_scan(NIFTY_500_SYMBOLS)
    
    if not tier1_results.empty:
        st.dataframe(
            tier1_results,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Symbol": st.column_config.TextColumn(width="small"),
                "Signal": st.column_config.TextColumn(width="medium"),
                "Price": st.column_config.NumberColumn(format="₹%.2f"),
                "Vol_Surge": st.column_config.NumberColumn(format="%.2fx")
            }
        )
        st.success(f"**✅ {len(tier1_results)} BREAKOUTS DETECTED**")
    else:
        st.info("ℹ️ No Tier 1 signals this session")
else:
    st.info("💡 Enable 'Scan Tier 1' in sidebar to run discovery (takes 5-10 min)")

st.divider()

# ============================================================================
# TIER 2: COILED SPRINGS (VCP)
# ============================================================================

st.header("🎯 TIER 2: COILED SPRINGS")
st.caption("Volatility Contraction Setups: Bollinger Squeeze + NR7 + Above 200 SMA")

with st.spinner("🔎 Scanning watchlist for VCP..."):
    tier2_results = tier2_vcp_scan(watchlist_symbols)

if not tier2_results.empty:
    st.dataframe(
        tier2_results,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Symbol": st.column_config.TextColumn(width="small"),
            "Price": st.column_config.NumberColumn(format="₹%.2f"),
            "200_SMA": st.column_config.NumberColumn(format="₹%.2f"),
            "BB_Width": st.column_config.NumberColumn(format="%.4f"),
            "Signal": st.column_config.TextColumn(width="medium")
        }
    )
    st.success(f"**🎯 {len(tier2_results)} VCP SETUPS READY**")
else:
    st.info("ℹ️ No VCP setups in current watchlist")

st.divider()

# ============================================================================
# TIER 3: ACTIVE ROSTER
# ============================================================================

st.header("📊 TIER 3: ACTIVE ROSTER")
st.caption("Active Trends: Perfect Slope (20>50>200 SMA) + 20 SMA Adhesion (±2%)")

with st.spinner("🔎 Monitoring active positions..."):
    tier3_results = tier3_active_roster(watchlist_symbols)

if not tier3_results.empty:
    st.dataframe(
        tier3_results,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Symbol": st.column_config.TextColumn(width="small"),
            "Price": st.column_config.NumberColumn(format="₹%.2f"),
            "Dist_20SMA_%": st.column_config.NumberColumn(format="%.2f%%"),
            "Status": st.column_config.TextColumn(width="medium")
        }
    )
    st.success(f"**✅ {len(tier3_results)} ACTIVE POSITIONS**")
else:
    st.info("ℹ️ No active positions meeting Tier 3 criteria")

st.divider()

# ============================================================================
# FOOTER
# ============================================================================

footer_col1, footer_col2 = st.columns(2)

with footer_col1:
    st.caption(f"📅 Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}")

with footer_col2:
    st.caption("📊 Data Source: yfinance | ⚡ Built with Streamlit")

st.markdown("""
---
**DISCLAIMER**: This dashboard is for educational purposes. Not financial advice. Backtest before trading.
""")
