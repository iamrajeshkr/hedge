
import os
import yfinance as yf
import pandas as pd
from nifty_50_stocks import NIFTY_50_DICT

DATA_DIR = "nifty_50_data"

def fetch_and_save_data():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        print(f"Created directory: {DATA_DIR}")

    total_stocks = len(NIFTY_50_DICT)
    print(f"Starting download for {total_stocks} stocks...")

    for i, (ticker, name) in enumerate(NIFTY_50_DICT.items(), 1):
        try:
            # NSE stocks on Yahoo Finance need .NS suffix
            yf_ticker = f"{ticker}.NS"
            print(f"[{i}/{total_stocks}] Fetching data for {name} ({ticker})...")
            
            # Download max historical data (or 10 years as planned)
            # Using period="max" to get all available history, or "10y" if specifically requested.
            # Choosing "10y" to be consistent with common backtesting needs, but "max" is also fine.
            # Let's stick to "10y" for now as it's a good balance.
            data = yf.download(yf_ticker, period="max", progress=False)
            
            if not data.empty:
                # Flatten MultiIndex columns if present (e.g. ('Close', 'ADANIENT.NS') -> 'Close')
                if isinstance(data.columns, pd.MultiIndex):
                    data.columns = data.columns.get_level_values(0)
                
                file_path = os.path.join(DATA_DIR, f"{ticker}.csv")
                data.to_csv(file_path)
                print(f"  -> Saved to {file_path}")
            else:
                print(f"  -> No data found for {ticker}")
                
        except Exception as e:
            print(f"  -> Error fetching {ticker}: {e}")

    print("\nDownload complete.")

if __name__ == "__main__":
    fetch_and_save_data()
