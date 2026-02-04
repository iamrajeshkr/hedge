# MA Crossover Strategy for Short-Term Upward Trends

## 1. Overview

This strategy aims to identify optimal entry points for capturing **short-term upward trends (30-60 days)** using Moving Average crossovers with contextual filters.

---

## 2. Core Signal: MA Crossover

### Basic Definition
A **bullish crossover** occurs when a faster moving average crosses above a slower moving average.

```
Signal Trigger: MA_fast(today) >= MA_slow(today) 
           AND  MA_fast(yesterday) < MA_slow(yesterday)
```

### Default Parameters
| MA | Window | Purpose |
|----|--------|---------|
| Fast MA | 5 days | Captures recent price momentum |
| Slow MA | 55 days | Represents medium-term trend |

---

## 3. The Problem: Raw Crossovers Lack Context

**Current Results (MA5/MA55 on COALINDIA):**
- 70 crossover signals detected (2011-2025)
- 30-Day positive return rate: **48.6%** (basically random)
- 50-Day positive return rate: **50.7%** (barely better)

### Why raw crossovers fail:
1. No consideration of **trend direction** before crossover
2. No distinction between **strong momentum** vs **choppy consolidation**
3. No filter for **overall market context**

---

## 4. Contextual Filters to Improve Signal Quality

### Filter 1: Fast MA Slope (Momentum Confirmation)
**Logic:** A rising fast MA indicates building momentum, not just a random touch.

```python
ma_fast_slope = (MA5[today] - MA5[5 days ago]) / MA5[5 days ago] * 100
# Filter: Only take signals where ma_fast_slope > 0 (rising)
```

| Condition | Interpretation |
|-----------|----------------|
| Slope > 2% | Strong momentum |
| Slope 0-2% | Moderate momentum |
| Slope < 0% | Weak/choppy (REJECT) |

---

### Filter 2: Slow MA Slope (Trend Direction)
**Logic:** Crossovers in an uptrend/flat trend are more reliable than in a downtrend.

```python
ma_slow_slope = (MA55[today] - MA55[20 days ago]) / MA55[20 days ago] * 100
```

| Condition | Interpretation |
|-----------|----------------|
| Slope > 0% | Uptrend (BEST) |
| Slope ≈ 0% | Flat/consolidation (OK) |
| Slope < -2% | Downtrend (REJECT) |

---

### Filter 3: MA Separation Before Crossover
**Logic:** Crossovers are more meaningful when MAs were clearly separated, not oscillating around each other.

```python
# Check separation 10 days before crossover
separation = abs(MA5[-10] - MA55[-10]) / MA55[-10] * 100
# Filter: separation > 3% (meaningful gap)
```

| Condition | Interpretation |
|-----------|----------------|
| Separation > 5% | Clear trend reversal signal |
| Separation 3-5% | Moderate signal |
| Separation < 3% | Noise/choppy, likely false signal |

---

### Filter 4: Price Position Confirmation
**Logic:** Price should be positioned to confirm the bullish signal.

```python
# Price should be at or above the crossover point
price_above_ma5 = Close >= MA5
price_above_ma55 = Close >= MA55
```

| Condition | Interpretation |
|-----------|----------------|
| Price > MA5 & MA55 | Strong bullish position |
| Price between MAs | Uncertain |
| Price < both MAs | Weak signal (REJECT) |

---

### Filter 5: Long-Term Trend Alignment (Optional)
**Logic:** Short-term signals are more reliable when aligned with long-term trend.

```python
ma_200 = df['Close'].rolling(window=200).mean()
long_term_bullish = Close > ma_200
```

---

## 5. Proposed Refined Strategy

### Entry Conditions (ALL must be true):
1. ✅ MA5 crosses above MA55 (basic signal)
2. ✅ MA5 slope > 0% over last 5 days (momentum rising)
3. ✅ MA55 slope >= -1% over last 20 days (not in strong downtrend)
4. ✅ MA separation was > 3% ten days before crossover
5. ✅ Current price >= MA5 (price confirms signal)

### Exit Conditions (any one triggers):
- Target reached: +10% gain (take profit)
- Stop loss: -5% loss (cut losses)
- Time exit: 30 days elapsed (time-based)
- Reversal: MA5 crosses below MA55

---

## 6. Metrics to Track

| Metric | Description |
|--------|-------------|
| **Win Rate** | % of signals with positive return |
| **Avg Return** | Mean return across all signals |
| **Max Drawdown** | Worst peak-to-trough decline |
| **Profit Factor** | Gross profit / Gross loss |
| **Sharpe Ratio** | Risk-adjusted return |

---

## 7. Next Steps

1. [ ] Implement all filters in Python
2. [ ] Backtest filtered signals on COALINDIA
3. [ ] Compare win rate: Raw vs Filtered
4. [ ] Optimize filter parameters
5. [ ] Test on other NIFTY 50 stocks
6. [ ] Generate refined charts with filter indicators

---

## 8. Alternative MA Combinations to Test

| Fast | Slow | Style | Best For |
|------|------|-------|----------|
| 5 | 20 | Aggressive | Very short trades |
| 8 | 21 | Fast | Swing trades |
| 9 | 21 | Standard | Short-term |
| 12 | 26 | MACD-style | Medium-term |
| 10 | 50 | Balance | 1-2 month holds |

---

> **Key Insight:** The goal is not to catch every crossover, but to identify **high-probability** crossovers where multiple factors align.
