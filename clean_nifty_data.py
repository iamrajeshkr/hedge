
import os
import pandas as pd

DATA_DIR = "nifty_50_data"

def clean_data():
    if not os.path.exists(DATA_DIR):
        print(f"Directory {DATA_DIR} does not exist.")
        return

    csv_files = [f for f in os.listdir(DATA_DIR) if f.endswith(".csv")]
    
    print(f"Checking {len(csv_files)} files for invalid rows...")
    print(f"{'Ticker':<15} | {'Removed Rows':<15} | {'Remaining Rows':<15}")
    print("-" * 50)

    total_removed = 0

    for file_name in sorted(csv_files):
        file_path = os.path.join(DATA_DIR, file_name)
        ticker = file_name.replace(".csv", "")
        
        try:
            df = pd.read_csv(file_path)
            
            # Ensure required columns exist
            required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
            if not all(col in df.columns for col in required_cols):
                print(f"{ticker:<15} | {'Skipped (Cols)':<15} | {'-':<15}")
                continue

            initial_rows = len(df)
            
            # Condition: Open == High == Low == Close AND Volume == 0
            # Note: We use floating point comparison, but usually exact match is what we look for here.
            # safe to assume close enough or exact match for these data issues.
            condition = (
                (df['Open'] == df['High']) & 
                (df['High'] == df['Low']) & 
                (df['Low'] == df['Close']) & 
                (df['Volume'] == 0)
            )
            
            rows_to_remove = df[condition]
            num_removed = len(rows_to_remove)
            
            if num_removed > 0:
                df_cleaned = df[~condition]
                df_cleaned.to_csv(file_path, index=False)
                remaining_rows = len(df_cleaned)
                print(f"{ticker:<15} | {num_removed:<15} | {remaining_rows:<15}")
                total_removed += num_removed
            else:
                 print(f"{ticker:<15} | {0:<15} | {initial_rows:<15}")

        except Exception as e:
             print(f"{ticker:<15} | Error: {str(e)}")

    print("-" * 50)
    print(f"Total rows removed across all files: {total_removed}")

if __name__ == "__main__":
    clean_data()
