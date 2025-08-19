import yfinance as yf
import pandas as pd
# import pandas_ta as ta # Removed pandas_ta
import talib # Import ta-lib
from datetime import datetime
from finvizfinance.screener.overview import Overview

# Fixed filter names and values based on finviz API requirements
filters_dict = {
    'Market Cap.': '+Large (over $10bln)',  # Use exact finviz option
    'Price': 'Over $20',
    'Average Volume': 'Over 500K',
    '50-Day Simple Moving Average': 'Price above SMA50',
    '200-Day Simple Moving Average': 'SMA200 below SMA50',  # SMA50 above SMA200 (bullish)
    'Country': 'USA',
}

foverview = Overview()

try:
    foverview.set_filter(filters_dict=filters_dict)
    df = foverview.screener_view()

    if df is not None and not df.empty:
        tickers = df['Ticker'].tolist()
        # Removed: print(f"✅ Found {len(tickers)} tickers:")
        # Removed: print(tickers[:10])  # Show first 10 tickers

        # Use the screened tickers instead of hardcoded ones
        SP500_TICKERS = tickers[:]  # Limit to first 20 for faster processing
    else:
        print("⚠️ No tickers found from screener, using fallback list")
        SP500_TICKERS = ["AAPL", "MSFT", "GOOGL"]  # Fallback tickers

except Exception as e:
    print(f"⚠️ Error with screener: {e}")
    print("Using fallback ticker list...")
    SP500_TICKERS = ["AAPL", "MSFT", "GOOGL"]  # Fallback tickers

# Download all tickers in one API call
print(f"📥 Downloading data for {len(SP500_TICKERS)} tickers...")
try:
    data = yf.download(
        tickers=SP500_TICKERS,
        period="3mo",
        interval="1d",
        auto_adjust=True,
        progress=False
    )

    # Removed: print("\n🧪 DEBUG: data.columns:")
    # Removed: print(data.columns)  # Check the MultiIndex structure (should be OHLC)

except Exception as e:
    print(f"❌ Error downloading data: {e}")
    exit(1)

def is_holy_grail_candidate(ticker, df):
    try:
        if df.empty or len(df) < 21:
            # Removed: print(f"❌ {ticker}: Not enough data")
            return False

        # Calculate EMA20 and ADX using ta-lib
        df.loc[:, 'EMA20'] = talib.EMA(df['Close'], timeperiod=20) # Use talib.EMA
        adx_data = talib.ADX(df['High'], df['Low'], df['Close'], timeperiod=14) # Use talib.ADX

        if adx_data is not None:
            df.loc[:, 'ADX'] = adx_data # talib.ADX returns a Series directly
        else:
            # Removed: print(f"❌ {ticker}: Could not calculate ADX")
            return False

        df.dropna(inplace=True)

        if len(df) < 1:
            # Removed: print(f"❌ {ticker}: Not enough data after indicators")
            return False

        last = df.iloc[-1]

        # Holy Grail logic: touches or dips below EMA20, but some of the body is above it
        touches_or_dips_below_ema = last['Low'] <= last['EMA20']
        partial_body_above_ema = max(last['Close'], last['Open']) > last['EMA20']
        ema_touch_valid = touches_or_dips_below_ema and partial_body_above_ema

        # Trend filter: ADX strength
        adx_strong = last['ADX'] > 30

        # Removed: print(f"🔎 {ticker} | EMA Touch: {ema_touch_valid}, ADX > 30: {adx_strong}")

        if ema_touch_valid and adx_strong:
            # Removed: print(f"✅ {ticker} is a Holy Grail candidate!")
            return True
        else:
            # Removed: print(f"⛔ {ticker} does NOT meet Holy Grail criteria.")
            return False

    except Exception as e:
        print(f"⚠️ Error for {ticker}: {e}")
        return False

# Removed: print(f"\n[📈 {datetime.now().strftime('%Y-%m-%d')} Holy Grail Candidates]")
candidates = []
all_results = []

# Handle both single ticker and multiple ticker data structures
if len(SP500_TICKERS) == 1:
    # Single ticker - no MultiIndex
    ticker = SP500_TICKERS[0]
    df_flat = data.copy()

    # Calculate indicators for output using ta-lib
    df_flat['EMA20'] = talib.EMA(df_flat['Close'], timeperiod=20) # Use talib.EMA
    adx_data = talib.ADX(df_flat['High'], df_flat['Low'], df_flat['Close'], timeperiod=14) # Use talib.ADX
    if adx_data is not None:
        df_flat['ADX'] = adx_data
    else:
        df_flat['ADX'] = None

    df_flat.dropna(inplace=True)

    if not df_flat.empty:
        last = df_flat.iloc[-1]
        is_candidate = is_holy_grail_candidate(ticker, data.copy())

        all_results.append({
            'Ticker': ticker,
            'Date': last.name.strftime('%Y-%m-%d'),
            'Close': round(last['Close'], 2),
            'Open': round(last['Open'], 2),
            'EMA20': round(last['EMA20'], 2),
            'ADX': round(last['ADX'], 2) if pd.notna(last['ADX']) else 'N/A',
            'EMA_Touch': last['Low'] <= last['EMA20'] and max(last['Close'], last['Open']) > last['EMA20'],
            'ADX_Strong': last['ADX'] > 30 if pd.notna(last['ADX']) else False,
            'Holy_Grail_Candidate': is_candidate
        })

        if is_candidate:
            candidates.append(ticker)
else:
    # Multiple tickers - MultiIndex structure
    for ticker in SP500_TICKERS:
        try:
            if ticker not in data.columns.get_level_values(1):
                print(f"⚠️ Skipping {ticker}: No data found.")
                continue

            # Flatten MultiIndex data
            df_flat = data.xs(ticker, axis=1, level=1).copy()

            if df_flat.empty or len(df_flat) < 21:
                continue

            # Calculate indicators for output using ta-lib
            df_flat['EMA20'] = talib.EMA(df_flat['Close'], timeperiod=20) # Use talib.EMA
            adx_data = talib.ADX(df_flat['High'], df_flat['Low'], df_flat['Close'], timeperiod=14) # Use talib.ADX
            if adx_data is not None:
                df_flat['ADX'] = adx_data
            else:
                df_flat['ADX'] = None

            df_flat.dropna(inplace=True)

            if df_flat.empty:
                continue

            last = df_flat.iloc[-1]
            is_candidate = is_holy_grail_candidate(ticker, data.xs(ticker, axis=1, level=1).copy())

            # Store results
            all_results.append({
                'Ticker': ticker,
                'Date': last.name.strftime('%Y-%m-%d'),
                'Close': round(last['Close'], 2),
                'Open': round(last['Open'], 2),
                'EMA20': round(last['EMA20'], 2),
                'ADX': round(last['ADX'], 2) if pd.notna(last['ADX']) else 'N/A',
                'EMA_Touch': last['Low'] <= last['EMA20'] and max(last['Close'], last['Open']) > last['EMA20'],
                'ADX_Strong': last['ADX'] > 30 if pd.notna(last['ADX']) else False,
                'Holy_Grail_Candidate': is_candidate
            })

            if is_candidate:
                candidates.append(ticker)

        except Exception as e:
            print(f"⚠️ Error processing {ticker}: {e}")
            continue

# Process results
if all_results:
    results_df = pd.DataFrame(all_results)

    # Display only Holy Grail candidates
    holy_grail_df = results_df[results_df['Holy_Grail_Candidate'] == True]
    if not holy_grail_df.empty:
        print(f"\n🎯 {len(holy_grail_df)} Holy Grail Candidates:")
        display(holy_grail_df[['Ticker', 'Date', 'Open', 'Close', 'EMA20', 'ADX']])

        # Filter Holy Grail candidates for green candle days
        holy_grail_green_candle_df = holy_grail_df[holy_grail_df['Open'] < holy_grail_df['Close']]
        if not holy_grail_green_candle_df.empty:
            print(f"\n✅ {len(holy_grail_green_candle_df)} Holy Grail candidates also had a green candle (Open < Close) on the last day:")
            display(holy_grail_green_candle_df[['Ticker', 'Date', 'Open', 'Close', 'EMA20', 'ADX']])
        else:
            print("\n🚫 No Holy Grail candidates had a green candle on the last day.")

    else:
        print("🚫 No Holy Grail Candidates found today.")

    # Removed: Display stocks that meet EMA touch criteria (even without strong ADX)
    # Removed: ema_touch_df = results_df[results_df['EMA_Touch'] == True]
    # Removed: if not ema_touch_df.empty:
    # Removed: print(f"\n📈 {len(ema_touch_df)} EMA touch candidates:")
    # Removed: display(ema_touch_df[['Ticker', 'Date', 'Open', 'Close', 'EMA20', 'ADX']])

else:
    print("❌ No results to process.")
