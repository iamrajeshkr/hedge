'use client';

import { useEffect, useRef, useState, useCallback } from 'react';
import { createChart, IChartApi, ISeriesApi, CandlestickData, LineData, CrosshairMode, LineStyle, ColorType } from 'lightweight-charts';

// Stock list
const NIFTY_50_STOCKS: Record<string, string> = {
    "ADANIENT": "Adani Enterprises",
    "ADANIPORTS": "Adani Ports & SEZ",
    "APOLLOHOSP": "Apollo Hospitals",
    "ASIANPAINT": "Asian Paints",
    "AXISBANK": "Axis Bank",
    "BAJAJ-AUTO": "Bajaj Auto",
    "BAJFINANCE": "Bajaj Finance",
    "BAJAJFINSV": "Bajaj Finserv",
    "BEL": "Bharat Electronics",
    "BHARTIARTL": "Bharti Airtel",
    "CIPLA": "Cipla",
    "COALINDIA": "Coal India",
    "DRREDDY": "Dr. Reddy's Laboratories",
    "EICHERMOT": "Eicher Motors",
    "ETERNAL": "Eternal Limited",
    "GRASIM": "Grasim Industries",
    "HCLTECH": "HCLTech",
    "HDFCBANK": "HDFC Bank",
    "HDFCLIFE": "HDFC Life",
    "HINDALCO": "Hindalco Industries",
    "HINDUNILVR": "Hindustan Unilever",
    "ICICIBANK": "ICICI Bank",
    "INDIGO": "InterGlobe Aviation (IndiGo)",
    "INFY": "Infosys",
    "ITC": "ITC",
    "JIOFIN": "Jio Financial Services",
    "JSWSTEEL": "JSW Steel",
    "KOTAKBANK": "Kotak Mahindra Bank",
    "LT": "Larsen & Toubro",
    "M&M": "Mahindra & Mahindra",
    "MARUTI": "Maruti Suzuki",
    "MAXHEALTH": "Max Healthcare Institute",
    "NESTLEIND": "Nestlé India",
    "NTPC": "NTPC",
    "ONGC": "Oil and Natural Gas Corporation",
    "POWERGRID": "Power Grid",
    "RELIANCE": "Reliance Industries",
    "SBILIFE": "SBI Life Insurance Company",
    "SHRIRAMFIN": "Shriram Finance",
    "SBIN": "State Bank of India",
    "SUNPHARMA": "Sun Pharma",
    "TCS": "Tata Consultancy Services",
    "TATACONSUM": "Tata Consumer Products",
    "TATAMOTORS": "Tata Motors",
    "TATASTEEL": "Tata Steel",
    "TECHM": "Tech Mahindra",
    "TITAN": "Titan Company",
    "TRENT": "Trent",
    "ULTRACEMCO": "UltraTech Cement",
    "WIPRO": "Wipro"
};

const DEFAULT_MAS = [
    { period: 5, color: '#2962FF' },
    { period: 25, color: '#FF9800' },
    { period: 50, color: '#22AB94' },
    { period: 75, color: '#F44336' },
    { period: 150, color: '#E91E63' },
    { period: 300, color: '#9C27B0' }
];

interface ChartData {
    time: string;
    open: number;
    high: number;
    low: number;
    close: number;
}

interface MASeries {
    series: ISeriesApi<'Line'>;
    period: number;
    color: string;
    visible: boolean;
}

interface LegendData {
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
    maValues: { period: number; value: number; color: string }[];
    rsi: number | null;
}

export default function Chart() {
    const chartContainerRef = useRef<HTMLDivElement>(null);
    const rsiContainerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef<IChartApi | null>(null);
    const rsiChartRef = useRef<IChartApi | null>(null);
    const candlestickSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
    const rsiSeriesRef = useRef<ISeriesApi<'Line'> | null>(null);
    const maSeriesRef = useRef<MASeries[]>([]);

    const [currentSymbol, setCurrentSymbol] = useState('RELIANCE');
    const [currentData, setCurrentData] = useState<ChartData[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const [queryResults, setQueryResults] = useState<{ date: string; close: number }[]>([]);
    const [legendData, setLegendData] = useState<LegendData | null>(null);

    // Calculate SMA
    const calculateSMA = useCallback((data: ChartData[], period: number): LineData[] => {
        const result: LineData[] = [];
        for (let i = period - 1; i < data.length; i++) {
            let sum = 0;
            for (let j = 0; j < period; j++) {
                sum += data[i - j].close;
            }
            result.push({
                time: data[i].time,
                value: sum / period
            });
        }
        return result;
    }, []);

    // Calculate RSI
    const calculateRSI = useCallback((data: ChartData[], period: number = 14): LineData[] => {
        if (data.length < period + 1) return [];

        const result: LineData[] = [];
        const gains: number[] = [];
        const losses: number[] = [];

        for (let i = 1; i < data.length; i++) {
            const change = data[i].close - data[i - 1].close;
            gains.push(change > 0 ? change : 0);
            losses.push(change < 0 ? Math.abs(change) : 0);
        }

        let avgGain = gains.slice(0, period).reduce((a, b) => a + b, 0) / period;
        let avgLoss = losses.slice(0, period).reduce((a, b) => a + b, 0) / period;

        // Pad first 'period' points
        for (let i = 0; i < period; i++) {
            result.push({ time: data[i].time, value: NaN });
        }

        let rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
        let rsi = 100 - (100 / (1 + rs));
        result.push({ time: data[period].time, value: rsi });

        for (let i = period; i < gains.length; i++) {
            avgGain = ((avgGain * (period - 1)) + gains[i]) / period;
            avgLoss = ((avgLoss * (period - 1)) + losses[i]) / period;
            rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
            rsi = 100 - (100 / (1 + rs));
            result.push({ time: data[i + 1].time, value: rsi });
        }

        return result;
    }, []);

    // Initialize charts
    useEffect(() => {
        if (!chartContainerRef.current || !rsiContainerRef.current) return;

        // Main chart
        const chart = createChart(chartContainerRef.current, {
            layout: {
                background: { type: ColorType.Solid, color: '#131722' },
                textColor: '#d1d4dc',
            },
            grid: {
                vertLines: { color: '#363c4e' },
                horzLines: { color: '#363c4e' },
            },
            crosshair: {
                mode: CrosshairMode.Normal,
                vertLine: { color: '#758696', width: 1, style: LineStyle.Dashed },
                horzLine: { color: '#758696', width: 1, style: LineStyle.Dashed },
            },
            rightPriceScale: { borderColor: '#363c4e', minimumWidth: 80 },
            timeScale: { borderColor: '#363c4e', timeVisible: true, secondsVisible: false, rightOffset: 5 },
        });

        chartRef.current = chart;

        const candlestickSeries = chart.addCandlestickSeries({
            upColor: '#26a69a',
            downColor: '#ef5350',
            borderDownColor: '#ef5350',
            borderUpColor: '#26a69a',
            wickDownColor: '#ef5350',
            wickUpColor: '#26a69a',
        });
        candlestickSeriesRef.current = candlestickSeries;

        // Add default MAs
        DEFAULT_MAS.forEach(ma => {
            const lineSeries = chart.addLineSeries({
                color: ma.color,
                lineWidth: 1,
                crosshairMarkerVisible: false,
                priceLineVisible: false,
                lastValueVisible: false,
            });
            maSeriesRef.current.push({
                series: lineSeries,
                period: ma.period,
                color: ma.color,
                visible: true
            });
        });

        // RSI chart
        const rsiChart = createChart(rsiContainerRef.current, {
            layout: {
                background: { type: ColorType.Solid, color: '#131722' },
                textColor: '#d1d4dc',
            },
            grid: {
                vertLines: { color: '#363c4e' },
                horzLines: { color: '#363c4e' },
            },
            crosshair: {
                mode: CrosshairMode.Normal,
                vertLine: { color: '#758696', width: 1, style: LineStyle.Dashed },
                horzLine: { color: '#758696', width: 1, style: LineStyle.Dashed },
            },
            rightPriceScale: { borderColor: '#363c4e', scaleMargins: { top: 0.1, bottom: 0.1 }, minimumWidth: 80 },
            timeScale: { borderColor: '#363c4e', visible: false, rightOffset: 5 },
        });
        rsiChartRef.current = rsiChart;

        const rsiSeries = rsiChart.addLineSeries({
            color: '#7E57C2',
            lineWidth: 2,
            priceLineVisible: false,
            lastValueVisible: true,
        });
        rsiSeriesRef.current = rsiSeries;

        // Add RSI levels
        rsiSeries.createPriceLine({ price: 70, color: 'rgba(120, 123, 134, 0.5)', lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '' });
        rsiSeries.createPriceLine({ price: 30, color: 'rgba(120, 123, 134, 0.5)', lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '' });
        rsiSeries.createPriceLine({ price: 50, color: 'rgba(120, 123, 134, 0.3)', lineWidth: 1, lineStyle: 3, axisLabelVisible: false, title: '' });

        // Sync time scales
        chart.timeScale().subscribeVisibleLogicalRangeChange(range => {
            if (range && rsiChart) {
                rsiChart.timeScale().setVisibleLogicalRange(range);
            }
        });

        rsiChart.timeScale().subscribeVisibleLogicalRangeChange(range => {
            if (range && chart) {
                chart.timeScale().setVisibleLogicalRange(range);
            }
        });

        // Sync crosshairs - Main chart to RSI
        chart.subscribeCrosshairMove(param => {
            if (param.time && rsiChart && rsiSeries) {
                const rsiData = param.seriesData.get(rsiSeries);
                const rsiValue = rsiData && 'value' in rsiData ? rsiData.value : 50;
                rsiChart.setCrosshairPosition(
                    rsiValue,
                    param.time,
                    rsiSeries
                );
            } else if (rsiChart) {
                rsiChart.clearCrosshairPosition();
            }

            // Update legend
            if (param.time && candlestickSeries) {
                const candleData = param.seriesData.get(candlestickSeries) as CandlestickData | undefined;
                if (candleData) {
                    const maValues: { period: number; value: number; color: string }[] = [];
                    maSeriesRef.current.forEach(ma => {
                        const maData = param.seriesData.get(ma.series);
                        if (maData && 'value' in maData && maData.value !== undefined) {
                            maValues.push({ period: ma.period, value: maData.value, color: ma.color });
                        }
                    });

                    const rsiData = param.seriesData.get(rsiSeries);
                    const rsiValue = rsiData && 'value' in rsiData ? rsiData.value : null;

                    setLegendData({
                        date: String(param.time),
                        open: candleData.open,
                        high: candleData.high,
                        low: candleData.low,
                        close: candleData.close,
                        maValues,
                        rsi: rsiValue
                    });
                }
            }
        });

        // Sync crosshairs - RSI to Main
        rsiChart.subscribeCrosshairMove(param => {
            if (param.time && chart && candlestickSeries) {
                const candleData = param.seriesData.get(candlestickSeries);
                const closeValue = candleData && 'close' in candleData ? candleData.close : 0;
                chart.setCrosshairPosition(
                    closeValue,
                    param.time,
                    candlestickSeries
                );
            } else if (chart) {
                chart.clearCrosshairPosition();
            }
        });

        // Handle resize
        const handleResize = () => {
            if (chartContainerRef.current && chart) {
                chart.applyOptions({
                    width: chartContainerRef.current.clientWidth,
                    height: chartContainerRef.current.clientHeight,
                });
            }
            if (rsiContainerRef.current && rsiChart) {
                rsiChart.applyOptions({
                    width: rsiContainerRef.current.clientWidth,
                    height: rsiContainerRef.current.clientHeight,
                });
            }
        };

        window.addEventListener('resize', handleResize);

        return () => {
            window.removeEventListener('resize', handleResize);
            chart.remove();
            rsiChart.remove();
        };
    }, []);

    // Fetch and update chart data
    useEffect(() => {
        const fetchData = async () => {
            setLoading(true);
            setError(null);

            try {
                const response = await fetch(`/api/stock/${currentSymbol}`);
                if (!response.ok) {
                    throw new Error('Failed to fetch stock data');
                }

                const result = await response.json();
                const data: ChartData[] = result.data;

                setCurrentData(data);

                if (candlestickSeriesRef.current) {
                    candlestickSeriesRef.current.setData(data as CandlestickData[]);
                }

                // Update MAs
                maSeriesRef.current.forEach(ma => {
                    const maData = calculateSMA(data, ma.period);
                    ma.series.setData(maData);
                });

                // Update RSI
                if (rsiSeriesRef.current) {
                    const rsiData = calculateRSI(data);
                    rsiSeriesRef.current.setData(rsiData);
                }

                // Fit content
                if (chartRef.current) {
                    chartRef.current.timeScale().fitContent();

                    // Sync RSI chart
                    setTimeout(() => {
                        const range = chartRef.current?.timeScale().getVisibleLogicalRange();
                        if (range && rsiChartRef.current) {
                            rsiChartRef.current.timeScale().setVisibleLogicalRange(range);
                        }
                    }, 50);
                }

            } catch (err) {
                setError(err instanceof Error ? err.message : 'Unknown error');
            } finally {
                setLoading(false);
            }
        };

        fetchData();
    }, [currentSymbol, calculateSMA, calculateRSI]);

    // Go to date function
    const goToDate = (targetDate: string) => {
        if (!chartRef.current || currentData.length === 0) return;

        let targetIndex = currentData.findIndex(d => d.time >= targetDate);
        if (targetIndex === -1) targetIndex = currentData.length - 1;

        const currentRange = chartRef.current.timeScale().getVisibleLogicalRange();
        let rangeBreadth = 50;
        if (currentRange) {
            rangeBreadth = currentRange.to - currentRange.from;
        }

        const halfBreadth = rangeBreadth / 2;
        chartRef.current.timeScale().setVisibleLogicalRange({
            from: targetIndex - halfBreadth,
            to: targetIndex + halfBreadth
        });
    };

    // Query execution
    const runQuery = (queryString: string) => {
        if (!queryString.trim() || currentData.length === 0) return;

        const matches: { date: string; close: number }[] = [];

        // Parse needed MAs
        const maRegex = /MA(\d+)/g;
        const neededMAs = new Set<number>();
        let match;
        while ((match = maRegex.exec(queryString)) !== null) {
            neededMAs.add(parseInt(match[1]));
        }

        // Pre-calculate MAs
        const maCache: Record<string, LineData[]> = {};
        neededMAs.forEach(period => {
            maCache[`MA${period}`] = calculateSMA(currentData, period);
        });

        // Calculate RSI
        const rsiValues = calculateRSI(currentData);

        // Evaluate for each data point
        currentData.forEach((candle, index) => {
            const ctx: Record<string, number | null> = {
                OPEN: candle.open,
                HIGH: candle.high,
                LOW: candle.low,
                CLOSE: candle.close,
                RSI: index < 14 ? null : (rsiValues[index]?.value ?? null),
            };

            neededMAs.forEach(period => {
                const maArr = maCache[`MA${period}`];
                const maIndex = index - (period - 1);
                if (maIndex >= 0 && maIndex < maArr.length) {
                    ctx[`MA${period}`] = maArr[maIndex].value;
                } else {
                    ctx[`MA${period}`] = null;
                }
            });

            // Check if context is valid
            let valid = true;
            neededMAs.forEach(period => {
                if (ctx[`MA${period}`] === null) valid = false;
            });
            if (!valid) return;

            // Evaluate condition
            let evalString = queryString;
            evalString = evalString.replace(/\bAND\b/gi, '&&');
            evalString = evalString.replace(/\bOR\b/gi, '||');
            evalString = evalString.replace(/([^=><!])=([^=])/g, '$1===$2');

            const keys = Object.keys(ctx).sort((a, b) => b.length - a.length);
            for (const key of keys) {
                const val = ctx[key];
                const regex = new RegExp(`\\b${key}\\b`, 'g');
                evalString = evalString.replace(regex, String(val));
            }

            try {
                const result = new Function(`return ${evalString}`)();
                if (result) {
                    matches.push({ date: candle.time, close: candle.close });
                }
            } catch {
                // Invalid condition
            }
        });

        setQueryResults(matches.reverse());
    };

    return (
        <div className="app-container">
            {/* Header */}
            <header className="header">
                <div className="header-left">
                    <div className="logo">
                        <span className="logo-icon">📈</span>
                        <span className="logo-text">Nifty 50 Charts</span>
                    </div>
                    <div className="stock-selector">
                        <label htmlFor="stockSelect">Stock:</label>
                        <select
                            id="stockSelect"
                            value={currentSymbol}
                            onChange={(e) => setCurrentSymbol(e.target.value)}
                        >
                            {Object.keys(NIFTY_50_STOCKS).sort().map(ticker => (
                                <option key={ticker} value={ticker}>
                                    {ticker} - {NIFTY_50_STOCKS[ticker]}
                                </option>
                            ))}
                        </select>
                    </div>
                    <div className="time-machine">
                        <input
                            type="date"
                            id="timeMachineDate"
                            className="date-input"
                        />
                        <button
                            className="panel-toggle"
                            onClick={() => {
                                const input = document.getElementById('timeMachineDate') as HTMLInputElement;
                                if (input.value) goToDate(input.value);
                            }}
                        >
                            Go to Date
                        </button>
                    </div>
                </div>
                <div className="header-right">
                    <button className="panel-toggle" onClick={() => setSidebarOpen(true)}>
                        🔍 Query
                    </button>
                </div>
            </header>

            {/* Legend */}
            <div className="legend">
                {legendData ? (
                    <>
                        <span className="legend-item ohlc">
                            <span>{legendData.date}</span> |
                            O: <span>{legendData.open.toFixed(2)}</span>
                            H: <span>{legendData.high.toFixed(2)}</span>
                            L: <span>{legendData.low.toFixed(2)}</span>
                            C: <span>{legendData.close.toFixed(2)}</span>
                        </span>
                        {legendData.maValues.map(ma => (
                            <span key={ma.period} className="legend-item" style={{ color: ma.color }}>
                                MA{ma.period}: {ma.value.toFixed(2)}
                            </span>
                        ))}
                        {legendData.rsi !== null && (
                            <span className="legend-item" style={{ color: '#7E57C2' }}>
                                RSI: {legendData.rsi.toFixed(2)}
                            </span>
                        )}
                    </>
                ) : (
                    <span className="legend-item ohlc">Hover over chart to see values</span>
                )}
            </div>

            {/* Loading/Error states */}
            {loading && <div className="loading-overlay">Loading...</div>}
            {error && <div className="error-message">{error}</div>}

            {/* Charts */}
            <div id="chart-container" ref={chartContainerRef} />
            <div id="rsi-container" ref={rsiContainerRef} />

            {/* Query Sidebar */}
            <div className={`sidebar ${sidebarOpen ? 'active' : ''}`}>
                <div className="sidebar-header">
                    <h3>Conditional Search</h3>
                    <button className="close-sidebar" onClick={() => setSidebarOpen(false)}>×</button>
                </div>
                <div className="sidebar-content">
                    <div className="query-section">
                        <label htmlFor="queryInput">Condition:</label>
                        <textarea
                            id="queryInput"
                            placeholder="e.g. MA5 > MA25 AND RSI < 30"
                        />
                        <button
                            className="primary-btn"
                            onClick={() => {
                                const textarea = document.getElementById('queryInput') as HTMLTextAreaElement;
                                runQuery(textarea.value);
                            }}
                        >
                            Run Search
                        </button>
                    </div>
                    <div className="results-section">
                        <h4>Results ({queryResults.length})</h4>
                        <div className="results-list">
                            {queryResults.length === 0 ? (
                                <div style={{ padding: '10px', color: '#787b86' }}>No matching dates found.</div>
                            ) : (
                                queryResults.map((result, i) => (
                                    <div
                                        key={i}
                                        className="result-item"
                                        onClick={() => goToDate(result.date)}
                                    >
                                        <span className="result-date">{result.date}</span>
                                        <span className="result-details">Close: {result.close.toFixed(2)}</span>
                                    </div>
                                ))
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
