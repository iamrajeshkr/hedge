"""
TREND FOLLOWING STRATEGY - Optimized for Big Moves
Designed to capture trends like Coal India's 2022-2026 bull run (275% gain)

Key Differences from Swing Trading:
- Much wider stops (15-20%)
- NO profit targets - let winners run
- Exit only on trend reversal
- Add to winners (pyramiding)
- Max hold: 200+ days
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import timedelta
import warnings
warnings.filterwarnings('ignore')


class TrendFollowingStrategy:
    def __init__(self, data_path, initial_capital=100000):
        self.data = pd.read_csv(data_path)
        self.data['Date'] = pd.to_datetime(self.data['Date'])
        self.data = self.data.sort_values('Date').reset_index(drop=True)
        self.initial_capital = initial_capital
        self.trades = []
        
    def calculate_indicators(self):
        """Calculate indicators for trend following"""
        df = self.data.copy()
        
        # Moving Averages
        df['MA10'] = df['Close'].rolling(window=10).mean()
        df['MA20'] = df['Close'].rolling(window=20).mean()
        df['MA50'] = df['Close'].rolling(window=50).mean()
        df['MA100'] = df['Close'].rolling(window=100).mean()
        df['MA200'] = df['Close'].rolling(window=200).mean()
        
        # Trend strength
        df['price_vs_ma50'] = ((df['Close'] - df['MA50']) / df['MA50']) * 100
        df['price_vs_ma200'] = ((df['Close'] - df['MA200']) / df['MA200']) * 100
        
        # MA slopes (trend direction)
        df['MA50_slope'] = df['MA50'] - df['MA50'].shift(10)
        df['MA200_slope'] = df['MA200'] - df['MA200'].shift(20)
        
        # Crossovers
        df['MA10_prev'] = df['MA10'].shift(1)
        df['MA50_prev'] = df['MA50'].shift(1)
        df['MA20_prev'] = df['MA20'].shift(1)
        df['MA200_prev'] = df['MA200'].shift(1)
        
        # Entry signals
        df['cross_10_50'] = ((df['MA10'] > df['MA50']) & (df['MA10_prev'] <= df['MA50_prev']))
        df['cross_20_50'] = ((df['MA20'] > df['MA50']) & (df['MA20_prev'] <= df['MA50_prev']))
        df['cross_50_200'] = ((df['MA50'] > df['MA200']) & (df['MA50_prev'] <= df['MA200_prev']))  # Golden cross
        
        # Regime detection
        df['regime'] = 'Unknown'
        for i in range(len(df)):
            if pd.isna(df.loc[i, 'price_vs_ma200']):
                continue
            elif df.loc[i, 'price_vs_ma200'] > 15 and df.loc[i, 'MA200_slope'] > 0:
                df.loc[i, 'regime'] = 'Strong Bull'
            elif df.loc[i, 'price_vs_ma200'] > 0 and df.loc[i, 'MA200_slope'] > 0:
                df.loc[i, 'regime'] = 'Mild Bull'
            elif df.loc[i, 'price_vs_ma200'] < -15 and df.loc[i, 'MA200_slope'] < 0:
                df.loc[i, 'regime'] = 'Strong Bear'
            elif df.loc[i, 'price_vs_ma200'] < 0:
                df.loc[i, 'regime'] = 'Mild Bear'
            else:
                df.loc[i, 'regime'] = 'Sideways'
        
        # ATR for dynamic stops (simplified)
        df['H-L'] = df['High'] - df['Low']
        df['H-PC'] = abs(df['High'] - df['Close'].shift(1))
        df['L-PC'] = abs(df['Low'] - df['Close'].shift(1))
        df['TR'] = df[['H-L', 'H-PC', 'L-PC']].max(axis=1)
        df['ATR'] = df['TR'].rolling(window=14).mean()
        df = df.drop(['H-L', 'H-PC', 'L-PC'], axis=1)
        
        # Volume
        df['Volume_MA20'] = df['Volume'].rolling(window=20).mean()
        df['Volume_ratio'] = df['Volume'] / df['Volume_MA20']
        
        self.data = df
        return df
    
    def check_entry_trend_following(self, idx):
        """
        Trend following entry conditions
        
        Enter when:
        1. Price crosses above MA50 AND MA50 > MA200 (golden cross setup)
        2. OR MA10 crosses MA50 in strong uptrend (price > MA200)
        3. Strong trend: price >10% above MA200
        4. MA200 rising
        """
        df = self.data
        
        if idx < 200:
            return False, None
        
        row = df.iloc[idx]
        
        # Must be above MA200 (long-term uptrend)
        if row['Close'] < row['MA200']:
            return False, None
        
        # MA200 must be rising (not falling)
        if pd.isna(row['MA200_slope']) or row['MA200_slope'] < 0:
            return False, None
        
        # Entry Type 1: Golden Cross or near golden cross
        if row['MA50'] > row['MA200']:
            # Price crosses MA50 from below
            if row['Close'] > row['MA50'] and df.iloc[idx-1]['Close'] <= df.iloc[idx-1]['MA50']:
                if row['price_vs_ma200'] > 5:  # At least 5% above MA200
                    return True, 'golden_cross_setup'
            
            # MA10 crosses MA50
            if row['cross_10_50']:
                if row['price_vs_ma200'] > 10:  # Strong uptrend
                    return True, 'ma10_cross_in_uptrend'
        
        # Entry Type 2: Pullback to MA50 in strong uptrend
        if row['regime'] == 'Strong Bull':
            # Price near MA50 (within 3%)
            if abs(row['Close'] - row['MA50']) / row['MA50'] < 0.03:
                # Bouncing (today close > yesterday close)
                if row['Close'] > df.iloc[idx-1]['Close']:
                    # Strong volume
                    if not pd.isna(row['Volume_ratio']) and row['Volume_ratio'] > 1.0:
                        return True, 'pullback_in_strong_bull'
        
        return False, None
    
    def check_pyramid_opportunity(self, idx, entry_price):
        """
        Check if we should add to position (pyramid)
        
        Add when:
        - Position is profitable >15%
        - Price pulls back to MA20
        - Still in strong uptrend
        """
        df = self.data
        row = df.iloc[idx]
        
        current_price = row['Close']
        profit_pct = ((current_price - entry_price) / entry_price) * 100
        
        # Must be profitable
        if profit_pct < 15:
            return False
        
        # Must still be in uptrend
        if row['regime'] not in ['Strong Bull', 'Mild Bull']:
            return False
        
        # Price near MA20 (pullback)
        if not pd.isna(row['MA20']):
            price_vs_ma20 = abs(current_price - row['MA20']) / row['MA20']
            if price_vs_ma20 < 0.02:  # Within 2% of MA20
                # Bouncing
                if current_price > df.iloc[idx-1]['Close']:
                    return True
        
        return False
    
    def check_exit_trend_following(self, entry_idx, current_idx, entry_price, entry_type):
        """
        Trend following exits - let winners run!
        
        Exit ONLY when:
        1. Trend reversal: MA10 crosses below MA50
        2. Major breakdown: Price crosses below MA50
        3. Catastrophic stop: -20% loss
        4. Time-based: 300 days max (very long)
        """
        df = self.data
        row = df.iloc[current_idx]
        days_held = current_idx - entry_idx
        
        current_price = row['Close']
        profit_pct = ((current_price - entry_price) / entry_price) * 100
        
        # Catastrophic stop: -20% (wide to avoid shakeouts)
        if profit_pct <= -20:
            return 'catastrophic_stop', 1.0, current_price
        
        # Trend reversal: MA10 crosses below MA50
        if not pd.isna(row['MA10']) and not pd.isna(row['MA50']):
            if row['MA10'] < row['MA50']:
                prev_row = df.iloc[current_idx - 1]
                if prev_row['MA10'] >= prev_row['MA50']:
                    return 'trend_reversal_ma10_50', 1.0, current_price
        
        # Major breakdown: Price crosses below MA50
        if not pd.isna(row['MA50']):
            if row['Close'] < row['MA50']:
                prev_row = df.iloc[current_idx - 1]
                if prev_row['Close'] >= prev_row['MA50']:
                    # Only exit if clearly broken (not just a wick)
                    if row['Close'] < row['MA50'] * 0.97:  # 3% below MA50
                        return 'price_below_ma50', 1.0, current_price
        
        # Regime change to bear market
        if row['regime'] in ['Strong Bear', 'Mild Bear']:
            # Only exit if we've given back significant profit
            if profit_pct < 10:  # Was profitable, now giving it back
                return 'regime_change_to_bear', 1.0, current_price
        
        # Maximum hold period (very long for trend following)
        if days_held >= 300:
            return 'max_hold_300d', 1.0, current_price
        
        # Trailing stop ONLY after massive profit
        if profit_pct >= 50:  # Only after 50%+ profit
            # Use MA20 as trailing stop
            if not pd.isna(row['MA20']):
                if current_price < row['MA20']:
                    return 'trailing_stop_after_50pct', 1.0, current_price
        
        return None, 0, current_price
    
    def run_backtest(self, max_positions=3, risk_per_trade=0.02, enable_pyramiding=True):
        """Run trend following backtest"""
        print("Calculating indicators...")
        self.calculate_indicators()
        
        print("Running TREND FOLLOWING backtest...")
        df = self.data
        
        cash = self.initial_capital
        positions = []
        equity_curve = []
        
        for i in range(200, len(df)):
            current_date = df.iloc[i]['Date']
            current_price = df.iloc[i]['Close']
            
            # Check exits first
            positions_to_remove = []
            for pos in positions:
                exit_signal, exit_fraction, exit_price = self.check_exit_trend_following(
                    pos['entry_idx'], i, pos['entry_price'], pos.get('type', 'unknown')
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
                        'type': pos.get('type', 'unknown'),
                        'pyramided': pos.get('pyramided', False)
                    }
                    self.trades.append(trade)
                    
                    pos['shares'] -= shares_to_sell
                    
                    if pos['shares'] < 1 or exit_fraction >= 0.99:
                        positions_to_remove.append(pos)
            
            for pos in positions_to_remove:
                positions.remove(pos)
            
            # Check for pyramiding (add to existing position)
            if enable_pyramiding and positions:
                for pos in positions:
                    if not pos.get('pyramided', False):  # Only pyramid once
                        if self.check_pyramid_opportunity(i, pos['entry_price']):
                            # Add 50% of original position size
                            pyramid_size = int(pos['shares'] * 0.5)
                            cost = pyramid_size * current_price
                            
                            if cost <= cash:
                                cash -= cost
                                pos['shares'] += pyramid_size
                                pos['pyramided'] = True
                                print(f"  📈 Pyramiding: Added {pyramid_size} shares at ₹{current_price:.2f} on {current_date.date()}")
            
            # Check for new entries
            if len(positions) < max_positions:
                can_enter, entry_type = self.check_entry_trend_following(i)
                
                if can_enter:
                    # Position sizing: risk 2% on 20% stop
                    risk_amount = cash * risk_per_trade
                    stop_loss_pct = 0.20
                    position_size = risk_amount / stop_loss_pct
                    
                    # Don't use more than 30% per position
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
                            'cost': cost,
                            'type': entry_type,
                            'pyramided': False
                        }
                        positions.append(position)
                        print(f"  ✅ Entry: {shares} shares at ₹{current_price:.2f} on {current_date.date()} [{entry_type}]")
            
            # Calculate equity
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
                    'type': pos.get('type', 'unknown'),
                    'pyramided': pos.get('pyramided', False)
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
        
        first_price = self.data.iloc[200]['Close']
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
        max_hold_days = trades_df['days_held'].max()
        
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
            'max_hold_days': max_hold_days,
            'final_capital': self.final_capital,
            'profit_factor': abs(avg_win / avg_loss) if avg_loss != 0 else 0,
            'exit_reasons': trades_df['exit_reason'].value_counts(),
            'entry_types': trades_df['type'].value_counts()
        }
        
        return metrics
    
    def print_report(self):
        """Print report"""
        metrics = self.calculate_metrics()
        if not metrics:
            return
        
        print("\n" + "="*80)
        print("TREND FOLLOWING STRATEGY BACKTEST REPORT")
        print("="*80)
        
        print(f"\n{'CAPITAL METRICS':-^80}")
        print(f"Initial Capital:           ₹{self.initial_capital:,.2f}")
        print(f"Final Capital:             ₹{metrics['final_capital']:,.2f}")
        print(f"Total Profit/Loss:         ₹{metrics['total_profit']:,.2f}")
        print(f"Total Return:              {metrics['total_return']:.2f}%")
        print(f"Buy & Hold Return:         {metrics['buy_hold_return']:.2f}%")
        print(f"Outperformance:            {metrics['total_return'] - metrics['buy_hold_return']:.2f}%")
        print(f"% of B&H Captured:         {(metrics['total_return'] / metrics['buy_hold_return'] * 100):.1f}%")
        
        print(f"\n{'TRADE STATISTICS':-^80}")
        print(f"Total Trades:              {metrics['total_trades']}")
        print(f"Winning Trades:            {metrics['winning_trades']}")
        print(f"Losing Trades:             {metrics['losing_trades']}")
        print(f"Win Rate:                  {metrics['win_rate']:.2f}%")
        print(f"Average Hold Period:       {metrics['avg_hold_days']:.1f} days")
        print(f"Maximum Hold Period:       {metrics['max_hold_days']:.0f} days")
        
        print(f"\n{'PROFIT METRICS':-^80}")
        print(f"Average Profit %:          {metrics['avg_profit_pct']:.2f}%")
        print(f"Average Win %:             {metrics['avg_win_pct']:.2f}%")
        print(f"Average Loss %:            {metrics['avg_loss_pct']:.2f}%")
        print(f"Profit Factor:             {metrics['profit_factor']:.2f}")
        print(f"Max Drawdown:              {metrics['max_drawdown']:.2f}%")
        
        print(f"\n{'ENTRY TYPE BREAKDOWN':-^80}")
        for entry_type, count in metrics['entry_types'].items():
            print(f"{entry_type:.<60} {count}")
        
        print(f"\n{'EXIT REASON BREAKDOWN':-^80}")
        for reason, count in metrics['exit_reasons'].items():
            print(f"{reason:.<60} {count}")
        
        print("\n" + "="*80)
        
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            
            print(f"\n{'TOP 5 BEST TRADES':-^80}")
            best = trades_df.nlargest(5, 'profit_pct')
            for _, t in best.iterrows():
                print(f"{t['entry_date'].strftime('%Y-%m-%d')} → {t['exit_date'].strftime('%Y-%m-%d')}: "
                      f"+{t['profit_pct']:.2f}% ({t['days_held']} days) [{t['type']}]")
            
            print(f"\n{'TOP 5 WORST TRADES':-^80}")
            worst = trades_df.nsmallest(5, 'profit_pct')
            for _, t in worst.iterrows():
                print(f"{t['entry_date'].strftime('%Y-%m-%d')} → {t['exit_date'].strftime('%Y-%m-%d')}: "
                      f"{t['profit_pct']:.2f}% ({t['days_held']} days) [{t['type']}]")
    
    def plot_results(self, save_path='trend_following_results.png'):
        """Plot results"""
        fig, axes = plt.subplots(2, 1, figsize=(16, 10))
        
        ax1 = axes[0]
        ax1.plot(self.data['Date'], self.data['Close'], 'k-', linewidth=1.5, label='Close')
        ax1.plot(self.data['Date'], self.data['MA50'], 'b-', linewidth=1, alpha=0.7, label='MA50')
        ax1.plot(self.data['Date'], self.data['MA200'], 'r-', linewidth=1.5, alpha=0.7, label='MA200')
        
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            
            ax1.scatter(trades_df['entry_date'], trades_df['entry_price'], 
                       color='green', marker='^', s=150, label='Entry', zorder=5, edgecolors='darkgreen', linewidth=2)
            
            winners = trades_df[trades_df['profit'] > 0]
            losers = trades_df[trades_df['profit'] <= 0]
            
            if not winners.empty:
                ax1.scatter(winners['exit_date'], winners['exit_price'], 
                           color='lime', marker='v', s=150, label='Win Exit', zorder=5, edgecolors='darkgreen', linewidth=2)
            if not losers.empty:
                ax1.scatter(losers['exit_date'], losers['exit_price'], 
                           color='red', marker='v', s=150, label='Loss Exit', zorder=5, edgecolors='darkred', linewidth=2)
        
        ax1.set_title('Trend Following Strategy - Trade Signals', fontsize=16, fontweight='bold')
        ax1.set_ylabel('Price (₹)', fontsize=12)
        ax1.legend(loc='best')
        ax1.grid(True, alpha=0.3)
        
        ax2 = axes[1]
        if not self.equity_curve.empty:
            ax2.plot(self.equity_curve['date'], self.equity_curve['equity'], 
                    label='Trend Following', color='blue', linewidth=2.5)
            
            first_date = self.equity_curve['date'].iloc[0]
            first_price = self.data[self.data['Date'] >= first_date]['Close'].iloc[0]
            
            buy_hold_equity = (self.data[self.data['Date'] >= first_date]['Close'] / first_price) * self.initial_capital
            buy_hold_dates = self.data[self.data['Date'] >= first_date]['Date']
            
            ax2.plot(buy_hold_dates, buy_hold_equity, 
                    label='Buy & Hold', color='gray', linewidth=2.5, linestyle='--', alpha=0.7)
            
            ax2.axhline(y=self.initial_capital, color='black', linestyle=':', linewidth=2, alpha=0.5)
        
        ax2.set_title('Equity Curve Comparison', fontsize=16, fontweight='bold')
        ax2.set_xlabel('Date', fontsize=12)
        ax2.set_ylabel('Portfolio Value (₹)', fontsize=12)
        ax2.legend(loc='best')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"\n📊 Chart saved to: {save_path}")
    
    def export_trades(self, save_path='trend_following_trades.csv'):
        """Export trades"""
        if self.trades:
            pd.DataFrame(self.trades).to_csv(save_path, index=False)
            print(f"📄 Trades exported to: {save_path}")


def main():
    print("="*80)
    print("TREND FOLLOWING STRATEGY BACKTESTER")
    print("="*80)
    
    strategy = TrendFollowingStrategy(
        data_path='/mnt/user-data/uploads/coalindia_processed.csv',
        initial_capital=100000
    )
    
    strategy.run_backtest(
        max_positions=3,
        risk_per_trade=0.01,
        enable_pyramiding=True
    )
    
    strategy.print_report()
    strategy.plot_results('/mnt/user-data/outputs/trend_following_results.png')
    strategy.export_trades('/mnt/user-data/outputs/trend_following_trades.csv')


if __name__ == "__main__":
    main()