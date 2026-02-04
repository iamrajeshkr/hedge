"""
Enhanced MA Crossover Strategy Backtester
Strategy: MA(5) x MA(55) with trend and momentum filters
Holding Period: 25-50 days
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import timedelta
import warnings
warnings.filterwarnings('ignore')

class MAStrategy:
    def __init__(self, data_path, initial_capital=100000):
        """
        Initialize the strategy with data
        
        Parameters:
        -----------
        data_path : str
            Path to CSV file with columns: Date, Close, High, Low, Open, Volume
        initial_capital : float
            Starting capital for backtesting
        """
        self.data = pd.read_csv(data_path)
        self.data['Date'] = pd.to_datetime(self.data['Date'])
        self.data = self.data.sort_values('Date').reset_index(drop=True)
        self.initial_capital = initial_capital
        self.trades = []
        
    def calculate_indicators(self):
        """Calculate all moving averages and helper indicators"""
        df = self.data.copy()
        
        # Moving Averages
        df['MA5'] = df['Close'].rolling(window=5).mean()
        df['MA20'] = df['Close'].rolling(window=20).mean()
        df['MA55'] = df['Close'].rolling(window=55).mean()
        
        # MA55 slope (trend direction)
        df['MA55_10d_ago'] = df['MA55'].shift(10)
        df['MA55_slope'] = df['MA55'] - df['MA55_10d_ago']
        
        # Previous MA values for crossover detection
        df['MA5_prev'] = df['MA5'].shift(1)
        df['MA55_prev'] = df['MA55'].shift(1)
        
        # Crossover detection
        df['crossover'] = ((df['MA5'] > df['MA55']) & 
                          (df['MA5_prev'] <= df['MA55_prev']))
        
        # MA separation percentage
        df['MA_separation'] = ((df['MA5'] - df['MA55']) / df['MA55']) * 100
        
        # Volume metrics
        df['Volume_MA20'] = df['Volume'].rolling(window=20).mean()
        df['Volume_ratio'] = df['Volume'] / df['Volume_MA20']
        
        # Days since last crossover (to check if MA5 was below MA55 for sufficient time)
        df['days_below'] = 0
        days_count = 0
        for i in range(1, len(df)):
            if df.loc[i-1, 'MA5'] < df.loc[i-1, 'MA55']:
                days_count += 1
            else:
                days_count = 0
            df.loc[i, 'days_below'] = days_count
        
        self.data = df
        return df
    
    def check_entry_conditions(self, idx):
        """
        Check if all entry conditions are met at given index
        
        Entry Conditions:
        1. Primary crossover: MA5 crosses above MA55
        2. Trend context: MA55 slope is positive (rising)
        3. Momentum confirmation: MA5 was below MA55 for at least 5 days
        4. Price position: Current price above MA5
        5. MA separation: At least 0.5% separation
        6. Volume confirmation: Volume > 20-day average (optional)
        7. MA stacking: MA5 > MA20 > MA55 (optional, for quality)
        """
        df = self.data
        
        if idx < 55:  # Need enough data for MA55
            return False
        
        row = df.iloc[idx]
        
        # Condition 1: Crossover
        if not row['crossover']:
            return False
        
        # Condition 2: MA55 slope positive (rising trend)
        if pd.isna(row['MA55_slope']) or row['MA55_slope'] <= 0:
            return False
        
        # Condition 3: MA5 was below MA55 for at least 5 days
        if row['days_below'] < 5:
            return False
        
        # Condition 4: Price above MA5
        if row['Close'] < row['MA5']:
            return False
        
        # Condition 5: MA separation at least 0.5%
        if pd.isna(row['MA_separation']) or row['MA_separation'] < 0.5:
            return False
        
        # Condition 6: Volume confirmation (relaxed to 0.8x average to avoid missing good trades)
        if not pd.isna(row['Volume_ratio']) and row['Volume_ratio'] < 0.8:
            return False
        
        # Condition 7 (Quality filter): Check MA stacking
        # This is optional but increases quality
        if not pd.isna(row['MA20']):
            if not (row['MA5'] > row['MA20'] > row['MA55']):
                # Relax this - allow if at least MA5 > MA20
                if not (row['MA5'] > row['MA20']):
                    return False
        
        return True
    
    def check_exit_conditions(self, entry_idx, current_idx, entry_price):
        """
        Check exit conditions
        
        Exit Conditions:
        1. Stop loss: Price drops 8% below entry
        2. Target 1: 15% profit (exit 50%)
        3. Target 2: 25% profit (exit 25%)
        4. Technical exit: MA5 crosses below MA20
        5. Time-based: Maximum 50 days
        6. Trailing stop: After 20% profit, trail at MA20
        """
        df = self.data
        row = df.iloc[current_idx]
        days_held = current_idx - entry_idx
        
        current_price = row['Close']
        profit_pct = ((current_price - entry_price) / entry_price) * 100
        
        # Stop loss: -8%
        if profit_pct <= -8:
            return 'stop_loss', 1.0, current_price
        
        # Target exits
        if profit_pct >= 25:
            return 'target_2', 0.25, current_price  # Exit remaining 25%
        elif profit_pct >= 15:
            return 'target_1', 0.50, current_price  # Exit 50%
        
        # Technical exit: MA5 crosses below MA20
        if not pd.isna(row['MA20']) and row['MA5'] < row['MA20']:
            prev_row = df.iloc[current_idx - 1]
            if prev_row['MA5'] >= prev_row['MA20']:  # Just crossed
                return 'ma5_below_ma20', 0.50, current_price
        
        # Technical exit: MA5 crosses below MA55 (full exit)
        if row['MA5'] < row['MA55']:
            prev_row = df.iloc[current_idx - 1]
            if prev_row['MA5'] >= prev_row['MA55']:  # Just crossed
                return 'ma5_below_ma55', 1.0, current_price
        
        # Trailing stop: If profit > 20%, check MA20 trail
        if profit_pct >= 20 and not pd.isna(row['MA20']):
            if current_price < row['MA20']:
                return 'trailing_stop', 1.0, current_price
        
        # Time-based exit: 50 days maximum
        if days_held >= 50:
            return 'max_hold', 1.0, current_price
        
        # If no profit after 15 days and profit < 5%, exit
        if days_held >= 15 and profit_pct < 5:
            return 'time_underperform', 1.0, current_price
        
        return None, 0, current_price
    
    def run_backtest(self, max_positions=3, risk_per_trade=0.02):
        """
        Run the backtest simulation
        
        Parameters:
        -----------
        max_positions : int
            Maximum number of simultaneous positions
        risk_per_trade : float
            Risk percentage per trade (for position sizing)
        """
        print("Calculating indicators...")
        self.calculate_indicators()
        
        print("Running backtest...")
        df = self.data
        
        # Track portfolio state
        cash = self.initial_capital
        positions = []  # List of active positions
        equity_curve = []
        
        for i in range(55, len(df)):  # Start after MA55 is available
            current_date = df.iloc[i]['Date']
            current_price = df.iloc[i]['Close']
            
            # Check exits for existing positions
            positions_to_remove = []
            for pos in positions:
                exit_signal, exit_fraction, exit_price = self.check_exit_conditions(
                    pos['entry_idx'], i, pos['entry_price']
                )
                
                if exit_signal:
                    # Calculate profit/loss
                    shares_to_sell = pos['shares'] * exit_fraction
                    proceeds = shares_to_sell * exit_price
                    cost_basis = shares_to_sell * pos['entry_price']
                    profit = proceeds - cost_basis
                    profit_pct = ((exit_price - pos['entry_price']) / pos['entry_price']) * 100
                    
                    cash += proceeds
                    
                    # Record trade
                    trade = {
                        'entry_date': pos['entry_date'],
                        'exit_date': current_date,
                        'entry_price': pos['entry_price'],
                        'exit_price': exit_price,
                        'shares': shares_to_sell,
                        'profit': profit,
                        'profit_pct': profit_pct,
                        'days_held': i - pos['entry_idx'],
                        'exit_reason': exit_signal
                    }
                    self.trades.append(trade)
                    
                    # Update position
                    pos['shares'] -= shares_to_sell
                    
                    if pos['shares'] < 1 or exit_fraction >= 0.99:  # Close position
                        positions_to_remove.append(pos)
            
            # Remove closed positions
            for pos in positions_to_remove:
                positions.remove(pos)
            
            # Check for new entry signals
            if len(positions) < max_positions and self.check_entry_conditions(i):
                # Position sizing: Risk 2% of capital
                risk_amount = cash * risk_per_trade
                stop_loss_pct = 0.08  # 8% stop loss
                position_size = risk_amount / stop_loss_pct
                
                # Don't use more than 30% of capital per trade
                max_position_size = cash * 0.30
                position_size = min(position_size, max_position_size)
                
                shares = int(position_size / current_price)
                
                if shares > 0 and (shares * current_price) <= cash:
                    cost = shares * current_price
                    cash -= cost
                    
                    position = {
                        'entry_date': current_date,
                        'entry_idx': i,
                        'entry_price': current_price,
                        'shares': shares,
                        'cost': cost
                    }
                    positions.append(position)
            
            # Calculate portfolio value
            position_value = sum(pos['shares'] * current_price for pos in positions)
            total_value = cash + position_value
            equity_curve.append({
                'date': current_date,
                'equity': total_value,
                'cash': cash,
                'position_value': position_value,
                'num_positions': len(positions)
            })
        
        # Close any remaining positions at the end
        if positions:
            final_price = df.iloc[-1]['Close']
            final_date = df.iloc[-1]['Date']
            
            for pos in positions:
                proceeds = pos['shares'] * final_price
                profit = proceeds - (pos['shares'] * pos['entry_price'])
                profit_pct = ((final_price - pos['entry_price']) / pos['entry_price']) * 100
                
                trade = {
                    'entry_date': pos['entry_date'],
                    'exit_date': final_date,
                    'entry_price': pos['entry_price'],
                    'exit_price': final_price,
                    'shares': pos['shares'],
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'days_held': len(df) - 1 - pos['entry_idx'],
                    'exit_reason': 'end_of_data'
                }
                self.trades.append(trade)
                cash += proceeds
        
        self.equity_curve = pd.DataFrame(equity_curve)
        self.final_capital = cash
        
        print(f"\nBacktest completed!")
        print(f"Total trades: {len(self.trades)}")
        
    def calculate_metrics(self):
        """Calculate performance metrics"""
        if not self.trades:
            print("No trades executed!")
            return {}
        
        trades_df = pd.DataFrame(self.trades)
        
        # Basic metrics
        total_trades = len(trades_df)
        winning_trades = len(trades_df[trades_df['profit'] > 0])
        losing_trades = len(trades_df[trades_df['profit'] <= 0])
        win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
        
        # Profit metrics
        total_profit = trades_df['profit'].sum()
        avg_profit = trades_df['profit'].mean()
        avg_profit_pct = trades_df['profit_pct'].mean()
        
        avg_win = trades_df[trades_df['profit'] > 0]['profit_pct'].mean() if winning_trades > 0 else 0
        avg_loss = trades_df[trades_df['profit'] <= 0]['profit_pct'].mean() if losing_trades > 0 else 0
        
        # Return metrics
        total_return = ((self.final_capital - self.initial_capital) / self.initial_capital) * 100
        
        # Buy and hold comparison
        first_price = self.data.iloc[55]['Close']  # Start when strategy can start
        last_price = self.data.iloc[-1]['Close']
        buy_hold_return = ((last_price - first_price) / first_price) * 100
        
        # Drawdown
        if not self.equity_curve.empty:
            equity = self.equity_curve['equity']
            running_max = equity.expanding().max()
            drawdown = (equity - running_max) / running_max * 100
            max_drawdown = drawdown.min()
        else:
            max_drawdown = 0
        
        # Time metrics
        avg_hold_days = trades_df['days_held'].mean()
        
        # Exit reason breakdown
        exit_reasons = trades_df['exit_reason'].value_counts()
        
        metrics = {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_profit': total_profit,
            'avg_profit_pct': avg_profit_pct,
            'avg_win_pct': avg_win,
            'avg_loss_pct': avg_loss,
            'total_return': total_return,
            'buy_hold_return': buy_hold_return,
            'max_drawdown': max_drawdown,
            'avg_hold_days': avg_hold_days,
            'exit_reasons': exit_reasons,
            'final_capital': self.final_capital,
            'profit_factor': abs(avg_win / avg_loss) if avg_loss != 0 else 0
        }
        
        return metrics
    
    def print_report(self):
        """Print comprehensive backtest report"""
        metrics = self.calculate_metrics()
        
        if not metrics:
            return
        
        print("\n" + "="*60)
        print("BACKTEST PERFORMANCE REPORT")
        print("="*60)
        
        print(f"\n{'CAPITAL METRICS':-^60}")
        print(f"Initial Capital:        ₹{self.initial_capital:,.2f}")
        print(f"Final Capital:          ₹{metrics['final_capital']:,.2f}")
        print(f"Total Profit/Loss:      ₹{metrics['total_profit']:,.2f}")
        print(f"Total Return:           {metrics['total_return']:.2f}%")
        print(f"Buy & Hold Return:      {metrics['buy_hold_return']:.2f}%")
        print(f"Outperformance:         {metrics['total_return'] - metrics['buy_hold_return']:.2f}%")
        
        print(f"\n{'TRADE STATISTICS':-^60}")
        print(f"Total Trades:           {metrics['total_trades']}")
        print(f"Winning Trades:         {metrics['winning_trades']}")
        print(f"Losing Trades:          {metrics['losing_trades']}")
        print(f"Win Rate:               {metrics['win_rate']:.2f}%")
        print(f"Average Hold Period:    {metrics['avg_hold_days']:.1f} days")
        
        print(f"\n{'PROFIT METRICS':-^60}")
        print(f"Average Profit %:       {metrics['avg_profit_pct']:.2f}%")
        print(f"Average Win %:          {metrics['avg_win_pct']:.2f}%")
        print(f"Average Loss %:         {metrics['avg_loss_pct']:.2f}%")
        print(f"Profit Factor:          {metrics['profit_factor']:.2f}")
        print(f"Max Drawdown:           {metrics['max_drawdown']:.2f}%")
        
        print(f"\n{'EXIT REASON BREAKDOWN':-^60}")
        for reason, count in metrics['exit_reasons'].items():
            print(f"{reason:.<40} {count}")
        
        print("\n" + "="*60)
        
        # Additional trade analysis
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            
            print(f"\n{'TOP 5 BEST TRADES':-^60}")
            best_trades = trades_df.nlargest(5, 'profit_pct')
            for idx, trade in best_trades.iterrows():
                print(f"{trade['entry_date'].strftime('%Y-%m-%d')} → {trade['exit_date'].strftime('%Y-%m-%d')}: "
                      f"+{trade['profit_pct']:.2f}% ({trade['days_held']} days)")
            
            print(f"\n{'TOP 5 WORST TRADES':-^60}")
            worst_trades = trades_df.nsmallest(5, 'profit_pct')
            for idx, trade in worst_trades.iterrows():
                print(f"{trade['entry_date'].strftime('%Y-%m-%d')} → {trade['exit_date'].strftime('%Y-%m-%d')}: "
                      f"{trade['profit_pct']:.2f}% ({trade['days_held']} days)")
    
    def plot_results(self, save_path='backtest_results.png'):
        """Create visualization of backtest results"""
        fig, axes = plt.subplots(3, 1, figsize=(14, 12))
        
        # Plot 1: Price chart with MAs and trade signals
        ax1 = axes[0]
        ax1.plot(self.data['Date'], self.data['Close'], label='Close Price', color='black', linewidth=1)
        ax1.plot(self.data['Date'], self.data['MA5'], label='MA5', color='blue', linewidth=1, alpha=0.7)
        ax1.plot(self.data['Date'], self.data['MA20'], label='MA20', color='orange', linewidth=1, alpha=0.7)
        ax1.plot(self.data['Date'], self.data['MA55'], label='MA55', color='red', linewidth=1.5, alpha=0.7)
        
        # Mark entry and exit points
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            
            # Entry points
            ax1.scatter(trades_df['entry_date'], trades_df['entry_price'], 
                       color='green', marker='^', s=100, label='Entry', zorder=5)
            
            # Exit points - color by profit/loss
            winning_trades = trades_df[trades_df['profit'] > 0]
            losing_trades = trades_df[trades_df['profit'] <= 0]
            
            ax1.scatter(winning_trades['exit_date'], winning_trades['exit_price'], 
                       color='lime', marker='v', s=100, label='Profitable Exit', zorder=5)
            ax1.scatter(losing_trades['exit_date'], losing_trades['exit_price'], 
                       color='red', marker='v', s=100, label='Loss Exit', zorder=5)
        
        ax1.set_title('Price Chart with Moving Averages and Trade Signals', fontsize=14, fontweight='bold')
        ax1.set_xlabel('Date')
        ax1.set_ylabel('Price (₹)')
        ax1.legend(loc='best')
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Equity curve
        ax2 = axes[1]
        if not self.equity_curve.empty:
            ax2.plot(self.equity_curve['date'], self.equity_curve['equity'], 
                    label='Strategy Equity', color='blue', linewidth=2)
            
            # Buy and hold line
            first_date = self.equity_curve['date'].iloc[0]
            first_price = self.data[self.data['Date'] >= first_date]['Close'].iloc[0]
            
            buy_hold_equity = (self.data[self.data['Date'] >= first_date]['Close'] / first_price) * self.initial_capital
            buy_hold_dates = self.data[self.data['Date'] >= first_date]['Date']
            
            ax2.plot(buy_hold_dates, buy_hold_equity, 
                    label='Buy & Hold', color='gray', linewidth=2, linestyle='--', alpha=0.7)
            
            ax2.axhline(y=self.initial_capital, color='black', linestyle=':', alpha=0.5, label='Initial Capital')
        
        ax2.set_title('Equity Curve Comparison', fontsize=14, fontweight='bold')
        ax2.set_xlabel('Date')
        ax2.set_ylabel('Portfolio Value (₹)')
        ax2.legend(loc='best')
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Drawdown
        ax3 = axes[2]
        if not self.equity_curve.empty:
            equity = self.equity_curve['equity']
            running_max = equity.expanding().max()
            drawdown = (equity - running_max) / running_max * 100
            
            ax3.fill_between(self.equity_curve['date'], drawdown, 0, 
                            color='red', alpha=0.3, label='Drawdown')
            ax3.plot(self.equity_curve['date'], drawdown, color='darkred', linewidth=1)
        
        ax3.set_title('Strategy Drawdown', fontsize=14, fontweight='bold')
        ax3.set_xlabel('Date')
        ax3.set_ylabel('Drawdown (%)')
        ax3.legend(loc='best')
        ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"\nChart saved to: {save_path}")
        plt.show()
    
    def export_trades(self, save_path='trades.csv'):
        """Export all trades to CSV"""
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            trades_df.to_csv(save_path, index=False)
            print(f"Trades exported to: {save_path}")
        else:
            print("No trades to export!")


def main():
    """Main execution function"""
    
    # Initialize strategy
    print("Initializing MA Crossover Strategy Backtester...")
    strategy = MAStrategy(
        data_path='signals/nifty_50_data/SBILIFE.csv',  # Update this path
        initial_capital=100000  # 1 Lakh starting capital
    )
    
    # Run backtest
    strategy.run_backtest(
        max_positions=3,      # Maximum 3 simultaneous positions
        risk_per_trade=0.02   # Risk 2% per trade
    )
    
    # Print detailed report
    strategy.print_report()
    
    # Create visualizations
    strategy.plot_results(save_path='backtest_results.png')
    
    # Export trades
    strategy.export_trades(save_path='trades_log.csv')
    
    print("\n✅ Backtesting complete!")


if __name__ == "__main__":
    main()