#!/usr/bin/env python3
"""
MA5/MA55 Crossover Detection with Candlestick Visualization
Run this script directly: python ma_crossover_cell.py
Charts will be saved as HTML files in the 'charts' folder.
"""

import pandas as pd
import plotly.graph_objects as go
import os

# Configuration
CSV_FILE = 'coalindia_processed.csv'
OUTPUT_DIR = 'charts'

def main():
    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Load data
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, CSV_FILE)
    
    print(f"Loading data from: {csv_path}")
    df = pd.read_csv(csv_path)
    df['Date'] = pd.to_datetime(df['Date'])
    
    # Step 1: Calculate Moving Averages
    df['MA5'] = df['Close'].rolling(window=5).mean()
    df['MA25'] = df['Close'].rolling(window=25).mean()
    df['MA55'] = df['Close'].rolling(window=55).mean()
    
    # Step 2: Detect upward crossovers (MA5 crosses above MA55)
    df['CrossUp'] = (df['MA5'].shift(1) < df['MA55'].shift(1)) & (df['MA5'] >= df['MA55'])
    
    # Step 3: Get crossover dates and indices
    crossover_indices = df[df['CrossUp']].index.tolist()
    crossover_dates = df[df['CrossUp']]['Date'].tolist()
    
    print(f"\nFound {len(crossover_dates)} upward crossover events (MA5 crossing above MA55)")
    for i, date in enumerate(crossover_dates):
        print(f"  {i+1}. {date.strftime('%Y-%m-%d')}")
    
    # Statistics tracking
    positive_25d = 0
    positive_50d = 0
    total_25d = 0
    total_50d = 0
    returns_25d_list = []
    returns_50d_list = []
    
    # Step 4: For each crossover, create candlestick chart
    print(f"\nGenerating charts in '{OUTPUT_DIR}' folder...")
    
    for idx, (crossover_idx, crossover_date) in enumerate(zip(crossover_indices, crossover_dates)):
        # Calculate date range: 30 days before to 60 days after
        start_date = crossover_date - pd.Timedelta(days=30)
        end_date = crossover_date + pd.Timedelta(days=60)
        
        # Filter data for the period
        mask = (df['Date'] >= start_date) & (df['Date'] <= end_date)
        subset = df[mask].copy()
        
        if len(subset) < 5:
            print(f"Skipping crossover on {crossover_date} - insufficient data")
            continue
        
        # Create the candlestick chart with Plotly
        fig = go.Figure()
        
        # Add candlestick trace
        fig.add_trace(go.Candlestick(
            x=subset['Date'],
            open=subset['Open'],
            high=subset['High'],
            low=subset['Low'],
            close=subset['Close'],
            name='OHLC',
            increasing_line_color='green',
            decreasing_line_color='red'
        ))
        
        # Add MA5 line
        fig.add_trace(go.Scatter(
            x=subset['Date'],
            y=subset['MA5'],
            mode='lines',
            name='MA5',
            line=dict(color='blue', width=1.5)
        ))
        
        # Add MA25 line
        fig.add_trace(go.Scatter(
            x=subset['Date'],
            y=subset['MA25'],
            mode='lines',
            name='MA25',
            line=dict(color='orange', width=1.5)
        ))
        
        # Add MA55 line
        fig.add_trace(go.Scatter(
            x=subset['Date'],
            y=subset['MA55'],
            mode='lines',
            name='MA55',
            line=dict(color='purple', width=2)
        ))
        
        # Add crossover marker
        crossover_row = subset[subset['Date'] == crossover_date]
        crossover_close = None
        if len(crossover_row) > 0:
            crossover_close = crossover_row['Close'].values[0]
            fig.add_trace(go.Scatter(
                x=[crossover_date],
                y=[crossover_close],
                mode='markers',
                name='Crossover',
                marker=dict(
                    size=15,
                    color='lime',
                    symbol='star',
                    line=dict(width=2, color='darkgreen')
                )
            ))
        
        date_str = crossover_date.strftime('%Y-%m-%d')
        
        # Calculate 25-day return
        target_date_25 = crossover_date + pd.Timedelta(days=25)
        future_data_25 = df[(df['Date'] >= target_date_25)].head(1)
        
        return_25d = None
        return_25d_color = 'white'
        return_25d_text = "25-Day: N/A"
        
        if crossover_close is not None and len(future_data_25) > 0:
            future_close_25 = future_data_25['Close'].values[0]
            return_25d = ((future_close_25 - crossover_close) / crossover_close) * 100
            total_25d += 1
            returns_25d_list.append(return_25d)
            if return_25d >= 0:
                positive_25d += 1
                return_25d_color = 'lime'
                return_25d_text = f"25-Day: +{return_25d:.2f}%"
            else:
                return_25d_color = 'red'
                return_25d_text = f"25-Day: {return_25d:.2f}%"
        
        # Calculate 50-day return
        target_date_50 = crossover_date + pd.Timedelta(days=50)
        future_data_50 = df[(df['Date'] >= target_date_50)].head(1)
        
        return_50d = None
        return_50d_color = 'white'
        return_50d_text = "50-Day: N/A"
        
        if crossover_close is not None and len(future_data_50) > 0:
            future_close_50 = future_data_50['Close'].values[0]
            return_50d = ((future_close_50 - crossover_close) / crossover_close) * 100
            total_50d += 1
            returns_50d_list.append(return_50d)
            if return_50d >= 0:
                positive_50d += 1
                return_50d_color = 'lime'
                return_50d_text = f"50-Day: +{return_50d:.2f}%"
            else:
                return_50d_color = 'red'
                return_50d_text = f"50-Day: {return_50d:.2f}%"
        
        # Update layout with return annotations
        fig.update_layout(
            title=f'COALINDIA - MA5/MA55 Crossover on {date_str}',
            xaxis_title='Date',
            yaxis_title='Price',
            template='plotly_dark',
            xaxis_rangeslider_visible=False,
            height=600,
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01
            ),
            hovermode='x unified',
            annotations=[
                dict(
                    x=0.99, y=0.99,
                    xref='paper', yref='paper',
                    text=return_25d_text,
                    showarrow=False,
                    font=dict(size=14, color=return_25d_color, family='Arial Black'),
                    bgcolor='rgba(0,0,0,0.7)',
                    bordercolor=return_25d_color,
                    borderwidth=2, borderpad=6,
                    xanchor='right', yanchor='top'
                ),
                dict(
                    x=0.99, y=0.90,
                    xref='paper', yref='paper',
                    text=return_50d_text,
                    showarrow=False,
                    font=dict(size=14, color=return_50d_color, family='Arial Black'),
                    bgcolor='rgba(0,0,0,0.7)',
                    bordercolor=return_50d_color,
                    borderwidth=2, borderpad=6,
                    xanchor='right', yanchor='top'
                )
            ]
        )
        
        # Save as HTML file
        output_path = os.path.join(script_dir, OUTPUT_DIR, f'crossover_{idx+1:02d}_{date_str}.html')
        fig.write_html(output_path)
        print(f"  Saved: crossover_{idx+1:02d}_{date_str}.html")
    
    # Print summary statistics
    print(f"\n" + "="*60)
    print("RETURN STATISTICS SUMMARY")
    print("="*60)
    
    if total_25d > 0:
        pct_25d = (positive_25d / total_25d) * 100
        avg_25d = sum(returns_25d_list) / len(returns_25d_list)
        print(f"\n25-Day Returns:")
        print(f"  Positive: {positive_25d} / {total_25d} ({pct_25d:.1f}%)")
        print(f"  Negative: {total_25d - positive_25d} / {total_25d} ({100-pct_25d:.1f}%)")
        print(f"  Average Return: {avg_25d:+.2f}%")
    
    if total_50d > 0:
        pct_50d = (positive_50d / total_50d) * 100
        avg_50d = sum(returns_50d_list) / len(returns_50d_list)
        print(f"\n50-Day Returns:")
        print(f"  Positive: {positive_50d} / {total_50d} ({pct_50d:.1f}%)")
        print(f"  Negative: {total_50d - positive_50d} / {total_50d} ({100-pct_50d:.1f}%)")
        print(f"  Average Return: {avg_50d:+.2f}%")
    
    print(f"\n" + "="*60)
    print(f"Done! Open the HTML files in '{OUTPUT_DIR}' folder with your browser.")

if __name__ == '__main__':
    main()
