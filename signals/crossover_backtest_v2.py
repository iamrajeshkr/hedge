"""
IMPROVED MA Crossover Strategy - More Practical Entry Conditions
Addresses the issue of too few trades while maintaining quality
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import timedelta
import warnings
warnings.filterwarnings('ignore')

class ImprovedMAStrategy:
    def __init__(self, data_path, initial_capital=100000):
        """
        Initialize the improved strategy with relaxed but quality filters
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
        
        # Additional indicators
        df['MA10'] = df['Close'].rolling(window=10).mean()
        df['MA100'] = df['Close'].rolling(window=100).mean()
        
        # MA55 slope (trend direction) - relaxed to 5 days lookback
        df['MA55_5d_ago'] = df['MA55'].shift(5)
        df['MA55_slope'] = df['MA55'] - df['MA55_5d_ago']
        
        # Previous MA values for crossover detection
        df['MA5_prev'] = df['MA5'].shift(1)
        df['MA55_prev'] = df['MA55'].shift(1)
        df['MA10_prev'] = df['MA10'].shift(1)
        df['MA20_prev'] = df['MA20'].shift(1)
        
        # Multiple crossover types
        df['cross_5_55'] = ((df['MA5'] > df['MA55']) & (df['MA5_prev'] <= df['MA55_prev']))
        df['cross_10_55'] = ((df['MA10'] > df['MA55']) & (df['MA10_prev'] <= df['MA55_prev']))
        df['cross_5_20'] = ((df['MA5'] > df['MA20']) & (df['MA5_prev'] <= df['MA20_prev']))
        
        # MA separation percentage
        df['MA5_55_sep'] = ((df['MA5'] - df['MA55']) / df['MA55']) * 100
        df['MA10_55_sep'] = ((df['MA10'] - df['MA55']) / df['MA55']) * 100
        
        # Volume metrics
        df['Volume_MA20'] = df['Volume'].rolling(window=20).mean()
        df['Volume_ratio'] = df['Volume'] / df['Volume_MA20']
        
        # Price momentum
        df['ROC_10'] = ((df['Close'] - df['Close'].shift(10)) / df['Close'].shift(10)) * 100
        df['ROC_5'] = ((df['Close'] - df['Close'].shift(5)) / df['Close'].shift(5)) * 100
        
        # Distance from MA55
        df['price_above_ma55_pct'] = ((df['Close'] - df['MA55']) / df['MA55']) * 100
        
        # Days since last crossover
        df['days_below_55'] = 0
        days_count = 0
        for i in range(1, len(df)):
            if df.loc[i-1, 'MA5'] < df.loc[i-1, 'MA55']:
                days_count += 1
            else:
                days_count = 0
            df.loc[i, 'days_below_55'] = days_count
        
        self.data = df
        return df
    
    def check_entry_conditions_relaxed(self, idx):
        """
        RELAXED entry conditions - generates more trades
        
        Entry when:
        1. MA5 crosses above MA55 OR MA10 crosses above MA55
        2. MA55 slope neutral or positive (not falling hard)
        3. Price reasonably close to MAs (not extended)
        4. Basic volume check (relaxed)
        """
        df = self.data
        
        if idx < 100:  # Need enough data
            return False, "standard"
        
        row = df.iloc[idx]
        
        # Primary signal: MA crossover
        has_crossover = row['cross_5_55'] or row['cross_10_55']
        
        if not has_crossover:
            return False, "standard"
        
        # Relaxed trend filter: MA55 not falling hard (allow flat or rising)
        if not pd.isna(row['MA55_slope']) and row['MA55_slope'] < -0.5:
            return False, "standard"
        
        # Price not too extended above MA55 (avoid buying tops)
        if not pd.isna(row['price_above_ma55_pct']) and row['price_above_ma55_pct'] > 15:
            return False, "standard"
        
        # Relaxed volume check
        if not pd.isna(row['Volume_ratio']) and row['Volume_ratio'] < 0.5:
            return False, "standard"
        
        return True, "standard"
    
    def check_entry_conditions_aggressive(self, idx):
        """
        AGGRESSIVE entry conditions - even more trades
        Enters on pullbacks to MA20 in uptrends
        """
        df = self.data
        
        if idx < 100:
            return False, "pullback"
        
        row = df.iloc[idx]
        prev_row = df.iloc[idx-1]
        
        # Looking for pullback setup
        # MA55 rising (in uptrend)
        if pd.isna(row['MA55_slope']) or row['MA55_slope'] <= 0:
            return False, "pullback"
        
        # Price pulled back to MA20
        price_near_ma20 = abs(row['Close'] - row['MA20']) / row['MA20'] < 0.02  # Within 2%
        
        # Price bouncing off MA20 (today close > yesterday close)
        bouncing = row['Close'] > prev_row['Close']
        
        # Still above MA55
        above_ma55 = row['Close'] > row['MA55']
        
        if price_near_ma20 and bouncing and above_ma55:
            return True, "pullback"
        
        return False, "pullback"
    
    def check_exit_conditions(self, entry_idx, current_idx, entry_price, position_type="standard"):
        """
        IMPROVED exit conditions with better profit taking
        """
        df = self.data
        row = df.iloc[current_idx]
        days_held = current_idx - entry_idx
        
        current_price = row['Close']
        profit_pct = ((current_price - entry_price) / entry_price) * 100
        
        # TIGHTER stop loss for better risk management
        if profit_pct <= -6:  # 6% instead of 8%
            return 'stop_loss', 1.0, current_price
        
        # BETTER profit targets
        if profit_pct >= 30:  # Big winner
            return 'target_big', 1.0, current_price
        elif profit_pct >= 20:
            return 'target_2', 0.50, current_price  # Exit 50% at 20%
        elif profit_pct >= 12:  # Lower first target
            return 'target_1', 0.40, current_price  # Exit 40% at 12%
        
        # Breakeven stop after small profit
        if profit_pct >= 5 and days_held >= 5:
            if current_price < entry_price * 1.02:  # Trailing 2% above entry
                return 'breakeven_trail', 1.0, current_price
        
        # Technical exit: MA5 crosses below MA55
        if not pd.isna(row['MA5']) and not pd.isna(row['MA55']):
            if row['MA5'] < row['MA55']:
                prev_row = df.iloc[current_idx - 1]
                if prev_row['MA5'] >= prev_row['MA55']:
                    return 'ma5_below_ma55', 1.0, current_price
        
        # Trailing stop after good profit
        if profit_pct >= 15:
            # Use MA20 as trailing stop
            if not pd.isna(row['MA20']) and current_price < row['MA20']:
                return 'trailing_ma20', 1.0, current_price
        
        # Time-based: longer hold period
        if days_held >= 60:  # 60 days instead of 50
            return 'max_hold', 1.0, current_price
        
        # Relaxed underperformance exit
        if days_held >= 20 and profit_pct < 2:  # 20 days, 2% instead of 15/5
            return 'time_underperform', 1.0, current_price
        
        return None, 0, current_price
    
    def run_backtest(self, max_positions=5, risk_per_trade=0.02, use_aggressive_entries=True):
        """
        Run the backtest with improved settings
        """
        print("Calculating indicators...")
        self.calculate_indicators()
        
        print("Running improved backtest...")
        df = self.data
        
        cash = self.initial_capital
        positions = []
        equity_curve = []
        
        for i in range(100, len(df)):
            current_date = df.iloc[i]['Date']
            current_price = df.iloc[i]['Close']
            
            # Check exits for existing positions
            positions_to_remove = []
            for pos in positions:
                exit_signal, exit_fraction, exit_price = self.check_exit_conditions(
                    pos['entry_idx'], i, pos['entry_price'], pos.get('type', 'standard')
                )
                
                if exit_signal:
                    shares_to_sell = pos['shares'] * exit_fraction
                    proceeds = shares_to_sell * exit_price
                    cost_basis = shares_to_sell * pos['entry_price']
                    profit = proceeds - cost_basis
                    profit_pct = ((exit_price - pos['entry_price']) / pos['entry_price']) * 100
                    
                    cash += proceeds
                    
                    trade = {
                        'entry_date': pos['entry_date'],
                        'exit_date': current_date,
                        'entry_price': pos['entry_price'],
                        'exit_price': exit_price,
                        'shares': shares_to_sell,
                        'profit': profit,
                        'profit_pct': profit_pct,
                        'days_held': i - pos['entry_idx'],
                        'exit_reason': exit_signal,
                        'type': pos.get('type', 'standard')
                    }
                    self.trades.append(trade)
                    
                    pos['shares'] -= shares_to_sell
                    
                    if pos['shares'] < 1 or exit_fraction >= 0.99:
                        positions_to_remove.append(pos)
            
            for pos in positions_to_remove:
                positions.remove(pos)
            
            # Check for new entries
            if len(positions) < max_positions:
                # Try standard entry first
                can_enter, entry_type = self.check_entry_conditions_relaxed(i)
                
                # Try aggressive entry if standard fails
                if not can_enter and use_aggressive_entries:
                    can_enter, entry_type = self.check_entry_conditions_aggressive(i)
                
                if can_enter:
                    # Position sizing
                    risk_amount = cash * risk_per_trade
                    stop_loss_pct = 0.06
                    position_size = risk_amount / stop_loss_pct
                    
                    max_position_size = cash * 0.25  # 25% per position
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
                            'cost': cost,
                            'type': entry_type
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
        
        # Close remaining positions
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
                    'exit_reason': 'end_of_data',
                    'type': pos.get('type', 'standard')
                }
                self.trades.append(trade)
                cash += proceeds
        
        self.equity_curve = pd.DataFrame(equity_curve)
        self.final_capital = cash
        
        print(f"\n✅ Backtest completed!")
        print(f"Total trades: {len(self.trades)}")
        
    def calculate_metrics(self):
        """Calculate performance metrics"""
        if not self.trades:
            print("No trades executed!")
            return {}
        
        trades_df = pd.DataFrame(self.trades)
        
        total_trades = len(trades_df)
        winning_trades = len(trades_df[trades_df['profit'] > 0])
        losing_trades = len(trades_df[trades_df['profit'] <= 0])
        win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
        
        total_profit = trades_df['profit'].sum()
        avg_profit_pct = trades_df['profit_pct'].mean()
        
        avg_win = trades_df[trades_df['profit'] > 0]['profit_pct'].mean() if winning_trades > 0 else 0
        avg_loss = trades_df[trades_df['profit'] <= 0]['profit_pct'].mean() if losing_trades > 0 else 0
        
        total_return = ((self.final_capital - self.initial_capital) / self.initial_capital) * 100
        
        first_price = self.data.iloc[100]['Close']
        last_price = self.data.iloc[-1]['Close']
        buy_hold_return = ((last_price - first_price) / first_price) * 100
        
        if not self.equity_curve.empty:
            equity = self.equity_curve['equity']
            running_max = equity.expanding().max()
            drawdown = (equity - running_max) / running_max * 100
            max_drawdown = drawdown.min()
        else:
            max_drawdown = 0
        
        avg_hold_days = trades_df['days_held'].mean()
        exit_reasons = trades_df['exit_reason'].value_counts()
        
        # Calculate by entry type
        entry_types = trades_df['type'].value_counts() if 'type' in trades_df.columns else None
        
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
            'entry_types': entry_types,
            'final_capital': self.final_capital,
            'profit_factor': abs(avg_win / avg_loss) if avg_loss != 0 else 0
        }
        
        return metrics
    
    def print_report(self):
        """Print comprehensive report"""
        metrics = self.calculate_metrics()
        
        if not metrics:
            return
        
        print("\n" + "="*70)
        print("IMPROVED STRATEGY BACKTEST REPORT")
        print("="*70)
        
        print(f"\n{'CAPITAL METRICS':-^70}")
        print(f"Initial Capital:        ₹{self.initial_capital:,.2f}")
        print(f"Final Capital:          ₹{metrics['final_capital']:,.2f}")
        print(f"Total Profit/Loss:      ₹{metrics['total_profit']:,.2f}")
        print(f"Total Return:           {metrics['total_return']:.2f}%")
        print(f"Buy & Hold Return:      {metrics['buy_hold_return']:.2f}%")
        print(f"Outperformance:         {metrics['total_return'] - metrics['buy_hold_return']:.2f}%")
        
        print(f"\n{'TRADE STATISTICS':-^70}")
        print(f"Total Trades:           {metrics['total_trades']}")
        print(f"Winning Trades:         {metrics['winning_trades']}")
        print(f"Losing Trades:          {metrics['losing_trades']}")
        print(f"Win Rate:               {metrics['win_rate']:.2f}%")
        print(f"Average Hold Period:    {metrics['avg_hold_days']:.1f} days")
        
        print(f"\n{'PROFIT METRICS':-^70}")
        print(f"Average Profit %:       {metrics['avg_profit_pct']:.2f}%")
        print(f"Average Win %:          {metrics['avg_win_pct']:.2f}%")
        print(f"Average Loss %:         {metrics['avg_loss_pct']:.2f}%")
        print(f"Profit Factor:          {metrics['profit_factor']:.2f}")
        print(f"Max Drawdown:           {metrics['max_drawdown']:.2f}%")
        
        if metrics['entry_types'] is not None:
            print(f"\n{'ENTRY TYPE BREAKDOWN':-^70}")
            for entry_type, count in metrics['entry_types'].items():
                print(f"{entry_type:.<50} {count}")
        
        print(f"\n{'EXIT REASON BREAKDOWN':-^70}")
        for reason, count in metrics['exit_reasons'].items():
            print(f"{reason:.<50} {count}")
        
        print("\n" + "="*70)
        
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            
            print(f"\n{'TOP 5 BEST TRADES':-^70}")
            best_trades = trades_df.nlargest(5, 'profit_pct')
            for idx, trade in best_trades.iterrows():
                print(f"{trade['entry_date'].strftime('%Y-%m-%d')} → {trade['exit_date'].strftime('%Y-%m-%d')}: "
                      f"+{trade['profit_pct']:.2f}% ({trade['days_held']} days) [{trade.get('type', 'standard')}]")
            
            print(f"\n{'TOP 5 WORST TRADES':-^70}")
            worst_trades = trades_df.nsmallest(5, 'profit_pct')
            for idx, trade in worst_trades.iterrows():
                print(f"{trade['entry_date'].strftime('%Y-%m-%d')} → {trade['exit_date'].strftime('%Y-%m-%d')}: "
                      f"{trade['profit_pct']:.2f}% ({trade['days_held']} days) [{trade.get('type', 'standard')}]")
    
    def plot_results(self, save_path='improved_backtest_results.png'):
        """Create visualization"""
        fig, axes = plt.subplots(3, 1, figsize=(16, 12))
        
        # Plot 1: Price and signals
        ax1 = axes[0]
        ax1.plot(self.data['Date'], self.data['Close'], label='Close', color='black', linewidth=1.5, alpha=0.8)
        ax1.plot(self.data['Date'], self.data['MA5'], label='MA5', color='blue', linewidth=1, alpha=0.6)
        ax1.plot(self.data['Date'], self.data['MA20'], label='MA20', color='orange', linewidth=1, alpha=0.6)
        ax1.plot(self.data['Date'], self.data['MA55'], label='MA55', color='red', linewidth=1.5, alpha=0.7)
        
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            
            # Separate by entry type
            standard_entries = trades_df[trades_df.get('type', 'standard') == 'standard']
            pullback_entries = trades_df[trades_df.get('type', 'standard') == 'pullback']
            
            if not standard_entries.empty:
                ax1.scatter(standard_entries['entry_date'], standard_entries['entry_price'], 
                           color='green', marker='^', s=120, label='Standard Entry', zorder=5, edgecolors='darkgreen', linewidth=1.5)
            
            if not pullback_entries.empty:
                ax1.scatter(pullback_entries['entry_date'], pullback_entries['entry_price'], 
                           color='cyan', marker='^', s=120, label='Pullback Entry', zorder=5, edgecolors='blue', linewidth=1.5)
            
            winners = trades_df[trades_df['profit'] > 0]
            losers = trades_df[trades_df['profit'] <= 0]
            
            if not winners.empty:
                ax1.scatter(winners['exit_date'], winners['exit_price'], 
                           color='lime', marker='v', s=120, label='Profitable Exit', zorder=5, edgecolors='darkgreen', linewidth=1.5)
            if not losers.empty:
                ax1.scatter(losers['exit_date'], losers['exit_price'], 
                           color='red', marker='v', s=120, label='Loss Exit', zorder=5, edgecolors='darkred', linewidth=1.5)
        
        ax1.set_title('Price Chart with Moving Averages and Trade Signals', fontsize=16, fontweight='bold')
        ax1.set_xlabel('Date', fontsize=12)
        ax1.set_ylabel('Price (₹)', fontsize=12)
        ax1.legend(loc='best', fontsize=10)
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Equity curve
        ax2 = axes[1]
        if not self.equity_curve.empty:
            ax2.plot(self.equity_curve['date'], self.equity_curve['equity'], 
                    label='Improved Strategy', color='blue', linewidth=2.5)
            
            first_date = self.equity_curve['date'].iloc[0]
            first_price = self.data[self.data['Date'] >= first_date]['Close'].iloc[0]
            
            buy_hold_equity = (self.data[self.data['Date'] >= first_date]['Close'] / first_price) * self.initial_capital
            buy_hold_dates = self.data[self.data['Date'] >= first_date]['Date']
            
            ax2.plot(buy_hold_dates, buy_hold_equity, 
                    label='Buy & Hold', color='gray', linewidth=2.5, linestyle='--', alpha=0.7)
            
            ax2.axhline(y=self.initial_capital, color='black', linestyle=':', alpha=0.5, linewidth=1.5, label='Initial Capital')
            
            ax2.fill_between(self.equity_curve['date'], self.initial_capital, self.equity_curve['equity'], 
                            where=(self.equity_curve['equity'] >= self.initial_capital), 
                            color='green', alpha=0.1, label='Profit Zone')
            ax2.fill_between(self.equity_curve['date'], self.initial_capital, self.equity_curve['equity'], 
                            where=(self.equity_curve['equity'] < self.initial_capital), 
                            color='red', alpha=0.1, label='Loss Zone')
        
        ax2.set_title('Equity Curve - Strategy vs Buy & Hold', fontsize=16, fontweight='bold')
        ax2.set_xlabel('Date', fontsize=12)
        ax2.set_ylabel('Portfolio Value (₹)', fontsize=12)
        ax2.legend(loc='best', fontsize=10)
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Drawdown
        ax3 = axes[2]
        if not self.equity_curve.empty:
            equity = self.equity_curve['equity']
            running_max = equity.expanding().max()
            drawdown = (equity - running_max) / running_max * 100
            
            ax3.fill_between(self.equity_curve['date'], drawdown, 0, 
                            color='red', alpha=0.3, label='Drawdown')
            ax3.plot(self.equity_curve['date'], drawdown, color='darkred', linewidth=2)
            
            # Mark max drawdown
            max_dd_idx = drawdown.idxmin()
            max_dd_date = self.equity_curve.loc[max_dd_idx, 'date']
            max_dd_val = drawdown.min()
            ax3.scatter([max_dd_date], [max_dd_val], color='red', s=200, zorder=5, 
                       edgecolors='darkred', linewidth=2, label=f'Max DD: {max_dd_val:.2f}%')
        
        ax3.set_title('Strategy Drawdown', fontsize=16, fontweight='bold')
        ax3.set_xlabel('Date', fontsize=12)
        ax3.set_ylabel('Drawdown (%)', fontsize=12)
        ax3.legend(loc='best', fontsize=10)
        ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"\n📊 Chart saved to: {save_path}")
        plt.show()
    
    def export_trades(self, save_path='improved_trades.csv'):
        """Export trades to CSV"""
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            trades_df.to_csv(save_path, index=False)
            print(f"📄 Trades exported to: {save_path}")


def main():
    print("="*70)
    print("IMPROVED MA CROSSOVER STRATEGY BACKTESTER")
    print("="*70)
    
    strategy = ImprovedMAStrategy(
        data_path='signals/coalindia_processed.csv',
        initial_capital=100000
    )
    
    strategy.run_backtest(
        max_positions=1,           # More positions allowed
        risk_per_trade=0.02,       # 2% risk per trade
        use_aggressive_entries=True  # Enable pullback entries
    )
    
    strategy.print_report()
    strategy.plot_results()
    strategy.export_trades()


if __name__ == "__main__":
    main()
