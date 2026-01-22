// Stock list with tickers and names
const NIFTY_50_STOCKS = {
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
    "TMPV": "Tata Motors Passenger Vehicles",
    "TATASTEEL": "Tata Steel",
    "TECHM": "Tech Mahindra",
    "TITAN": "Titan Company",
    "TRENT": "Trent",
    "ULTRACEMCO": "UltraTech Cement",
    "WIPRO": "Wipro"
};

// Default MA colors for new MAs
const MA_COLORS = [
    '#2962FF', '#FF9800', '#22AB94', '#F44336', '#E91E63', '#9C27B0',
    '#00BCD4', '#4CAF50', '#FFEB3B', '#795548', '#607D8B', '#FF5722'
];

// Global variables
let chart = null;
let rsiChart = null;
let candlestickSeries = null;
let maSeries = []; // Array of { series, period, color, id, visible }
let rsiSeries = null;
let rsiVisible = true;
let currentData = [];
let maIdCounter = 0;

// Initialize chart
function initChart() {
    const container = document.getElementById('chart-container');

    chart = LightweightCharts.createChart(container, {
        layout: {
            background: { type: 'solid', color: '#131722' },
            textColor: '#d1d4dc',
        },
        grid: {
            vertLines: { color: '#363c4e' },
            horzLines: { color: '#363c4e' },
        },
        crosshair: {
            mode: LightweightCharts.CrosshairMode.Normal,
            vertLine: {
                color: '#758696',
                width: 1,
                style: LightweightCharts.LineStyle.Dashed,
            },
            horzLine: {
                color: '#758696',
                width: 1,
                style: LightweightCharts.LineStyle.Dashed,
            },
        },
        rightPriceScale: {
            borderColor: '#363c4e',
            minimumWidth: 80,
        },
        timeScale: {
            borderColor: '#363c4e',
            timeVisible: true,
            secondsVisible: false,
            rightOffset: 5,
        },
    });

    // Create candlestick series
    candlestickSeries = chart.addCandlestickSeries({
        upColor: '#26a69a',
        downColor: '#ef5350',
        borderDownColor: '#ef5350',
        borderUpColor: '#26a69a',
        wickDownColor: '#ef5350',
        wickUpColor: '#26a69a',
    });

    // Add default MAs
    const defaultMAs = [
        { period: 5, color: '#2962FF' },
        { period: 25, color: '#FF9800' },
        { period: 50, color: '#22AB94' },
        { period: 75, color: '#F44336' },
        { period: 150, color: '#E91E63' },
        { period: 300, color: '#9C27B0' }
    ];

    defaultMAs.forEach(ma => addMA(ma.period, ma.color));

    // Handle crosshair move for legend updates
    chart.subscribeCrosshairMove(updateLegend);

    // Handle resize
    window.addEventListener('resize', () => {
        chart.applyOptions({
            width: container.clientWidth,
            height: container.clientHeight,
        });
        if (rsiChart) {
            const rsiContainer = document.getElementById('rsi-container');
            rsiChart.applyOptions({
                width: rsiContainer.clientWidth,
                height: rsiContainer.clientHeight,
            });
        }
    });

    // Initialize RSI chart
    initRSIChart();
}

// Add a new MA
function addMA(period, color) {
    const id = `MA${period}_${maIdCounter++}`;

    const lineSeries = chart.addLineSeries({
        color: color,
        lineWidth: 1,
        crosshairMarkerVisible: false,
        priceLineVisible: false,
        lastValueVisible: false,
    });

    const maObj = {
        series: lineSeries,
        period: period,
        color: color,
        id: id,
        visible: true
    };

    maSeries.push(maObj);

    // Calculate and set data if we have current data
    if (currentData.length > 0) {
        const maData = calculateSMA(currentData, period);
        lineSeries.setData(maData);
    }

    // Update UI
    renderMAToggles();
    renderMALegend();

    return maObj;
}

// Remove an MA
function removeMA(id) {
    const index = maSeries.findIndex(ma => ma.id === id);
    if (index !== -1) {
        chart.removeSeries(maSeries[index].series);
        maSeries.splice(index, 1);
        renderMAToggles();
        renderMALegend();
    }
}

// Toggle MA visibility
function toggleMA(id, visible) {
    const ma = maSeries.find(m => m.id === id);
    if (ma) {
        ma.visible = visible;
        ma.series.applyOptions({
            visible: visible
        });
        renderMALegend();
    }
}

// Toggle candlestick visibility
function toggleCandlesticks(visible) {
    candlestickSeries.applyOptions({
        visible: visible
    });
}

// Render MA toggles in the dropdown
function renderMAToggles() {
    const container = document.getElementById('maToggles');
    container.innerHTML = '';

    maSeries.forEach(ma => {
        const label = document.createElement('label');
        label.className = 'toggle-item';
        label.innerHTML = `
            <input type="checkbox" ${ma.visible ? 'checked' : ''} data-ma-id="${ma.id}">
            <span class="color-dot" style="background-color: ${ma.color}"></span>
            <span class="toggle-label">MA${ma.period}</span>
            <button class="remove-btn" data-remove-id="${ma.id}">×</button>
        `;
        container.appendChild(label);
    });

    // Add event listeners
    container.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
        checkbox.addEventListener('change', (e) => {
            toggleMA(e.target.dataset.maId, e.target.checked);
        });
    });

    container.querySelectorAll('.remove-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            removeMA(e.target.dataset.removeId);
        });
    });
}

// Render MA legend items
function renderMALegend() {
    const container = document.getElementById('maLegend');
    container.innerHTML = '';

    maSeries.forEach(ma => {
        if (ma.visible) {
            const item = document.createElement('span');
            item.className = 'ma-legend-item';
            item.style.color = ma.color;
            item.innerHTML = `MA${ma.period}: <span id="legend_${ma.id}">-</span>`;
            container.appendChild(item);
        }
    });
}

// Update legend on crosshair move
function updateLegend(param) {
    if (param.time) {
        const candleData = param.seriesData.get(candlestickSeries);
        if (candleData) {
            document.getElementById('legendDate').textContent = param.time;
            document.getElementById('legendOpen').textContent = candleData.open?.toFixed(2) || '-';
            document.getElementById('legendHigh').textContent = candleData.high?.toFixed(2) || '-';
            document.getElementById('legendLow').textContent = candleData.low?.toFixed(2) || '-';
            document.getElementById('legendClose').textContent = candleData.close?.toFixed(2) || '-';
        }

        maSeries.forEach(ma => {
            const legendEl = document.getElementById(`legend_${ma.id}`);
            if (legendEl) {
                const maData = param.seriesData.get(ma.series);
                if (maData && maData.value) {
                    legendEl.textContent = maData.value.toFixed(2);
                } else {
                    legendEl.textContent = '-';
                }
            }
        });
    }
}

// Calculate Simple Moving Average
function calculateSMA(data, period) {
    const result = [];
    for (let i = 0; i < data.length; i++) {
        if (i < period - 1) {
            continue;
        }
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
}

// Calculate RSI using Wilder's Smoothing Method
function calculateRSI(data, period = 14) {
    if (data.length < period + 1) return [];

    const result = [];
    const gains = [];
    const losses = [];

    // Calculate price changes
    for (let i = 1; i < data.length; i++) {
        const change = data[i].close - data[i - 1].close;
        gains.push(change > 0 ? change : 0);
        losses.push(change < 0 ? Math.abs(change) : 0);
    }

    // First average (simple average for first 'period' values)
    let avgGain = gains.slice(0, period).reduce((a, b) => a + b, 0) / period;
    let avgLoss = losses.slice(0, period).reduce((a, b) => a + b, 0) / period;

    // Pad first 'period' points with empty data to align with main chart
    for (let i = 0; i < period; i++) {
        result.push({ time: data[i].time }); // value is undefined, creating a gap
    }

    // Calculate RSI for first point (at index 'period')
    let rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
    let rsi = 100 - (100 / (1 + rs));
    result.push({ time: data[period].time, value: rsi });

    // Wilder's smoothing for subsequent values
    for (let i = period; i < gains.length; i++) {
        avgGain = ((avgGain * (period - 1)) + gains[i]) / period;
        avgLoss = ((avgLoss * (period - 1)) + losses[i]) / period;

        rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
        rsi = 100 - (100 / (1 + rs));

        result.push({ time: data[i + 1].time, value: rsi });
    }

    console.log(`RSI calculated: ${result.length} points, Last time: ${result[result.length - 1].time}`);
    return result;
}



// Initialize RSI chart (separate chart with synced time scale)
function initRSIChart() {
    const rsiContainer = document.getElementById('rsi-container');

    rsiChart = LightweightCharts.createChart(rsiContainer, {
        layout: {
            background: { type: 'solid', color: '#131722' },
            textColor: '#d1d4dc',
        },
        grid: {
            vertLines: { color: '#363c4e' },
            horzLines: { color: '#363c4e' },
        },
        crosshair: {
            mode: LightweightCharts.CrosshairMode.Normal,
            vertLine: {
                color: '#758696',
                width: 1,
                style: LightweightCharts.LineStyle.Dashed,
            },
            horzLine: {
                color: '#758696',
                width: 1,
                style: LightweightCharts.LineStyle.Dashed,
            },
        },
        rightPriceScale: {
            borderColor: '#363c4e',
            scaleMargins: { top: 0.1, bottom: 0.1 },
            minimumWidth: 80,
        },
        timeScale: {
            borderColor: '#363c4e',
            visible: false, // Hide time scale on RSI (use main chart's)
            rightOffset: 5,
        },
    });

    // Create RSI line series
    rsiSeries = rsiChart.addLineSeries({
        color: '#7E57C2',
        lineWidth: 2,
        priceLineVisible: false,
        lastValueVisible: true,
    });

    // Add horizontal levels
    rsiSeries.createPriceLine({
        price: 70,
        color: 'rgba(120, 123, 134, 0.5)',
        lineWidth: 1,
        lineStyle: 2, // Dashed
        axisLabelVisible: true,
        title: '',
    });

    rsiSeries.createPriceLine({
        price: 30,
        color: 'rgba(120, 123, 134, 0.5)',
        lineWidth: 1,
        lineStyle: 2, // Dashed
        axisLabelVisible: true,
        title: '',
    });

    rsiSeries.createPriceLine({
        price: 50,
        color: 'rgba(120, 123, 134, 0.3)',
        lineWidth: 1,
        lineStyle: 3, // Dotted
        axisLabelVisible: false,
        title: '',
    });

    // Sync time scales between charts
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

    // Sync bar spacing between charts (for horizontal alignment)
    const syncBarSpacing = () => {
        const mainOptions = chart.timeScale().options();
        rsiChart.timeScale().applyOptions({
            barSpacing: mainOptions.barSpacing,
            rightOffset: mainOptions.rightOffset,
        });
    };

    // Apply initial bar spacing
    syncBarSpacing();

    // Subscribe to time scale options changes
    chart.timeScale().subscribeVisibleTimeRangeChange(() => {
        syncBarSpacing();
    });

    // Sync crosshairs between charts
    chart.subscribeCrosshairMove(param => {
        if (rsiChart && param.time) {
            rsiChart.setCrosshairPosition(
                param.seriesData.get(rsiSeries)?.value ?? 0,
                param.time,
                rsiSeries
            );
        } else if (rsiChart) {
            rsiChart.clearCrosshairPosition();
        }
    });

    rsiChart.subscribeCrosshairMove(param => {
        if (chart && param.time) {
            chart.setCrosshairPosition(
                param.seriesData.get(candlestickSeries)?.close ?? 0,
                param.time,
                candlestickSeries
            );
            // Update main chart legend when hovering on RSI
            updateLegend(param);
        } else if (chart) {
            chart.clearCrosshairPosition();
        }
    });
}

// Toggle RSI visibility
function toggleRSI(visible) {
    rsiVisible = visible;
    const rsiContainer = document.getElementById('rsi-container');
    const chartContainer = document.getElementById('chart-container');

    if (rsiContainer) {
        rsiContainer.style.display = visible ? 'block' : 'none';
    }

    // Adjust main chart height
    if (chartContainer) {
        chartContainer.style.height = visible
            ? 'calc((100vh - 90px) * 0.75)'
            : 'calc(100vh - 90px)';
        chart.applyOptions({
            width: chartContainer.clientWidth,
            height: chartContainer.clientHeight,
        });
    }

    const rsiLegend = document.getElementById('rsiLegend');
    if (rsiLegend) {
        rsiLegend.style.display = visible ? 'flex' : 'none';
    }
}

// Parse CSV data
async function loadStockData(ticker) {
    try {
        const response = await fetch(`../nifty_50_data/${ticker}.csv`);
        const text = await response.text();
        const lines = text.trim().split('\n');

        const header = lines[0].split(',');
        const dateIdx = header.indexOf('Date');
        const openIdx = header.indexOf('Open');
        const highIdx = header.indexOf('High');
        const lowIdx = header.indexOf('Low');
        const closeIdx = header.indexOf('Close');

        const data = [];
        for (let i = 1; i < lines.length; i++) {
            const values = lines[i].split(',');
            const open = parseFloat(values[openIdx]);
            const high = parseFloat(values[highIdx]);
            const low = parseFloat(values[lowIdx]);
            const close = parseFloat(values[closeIdx]);

            if (isNaN(open) || isNaN(high) || isNaN(low) || isNaN(close)) continue;
            if (open <= 0 || high <= 0 || low <= 0 || close <= 0) continue;

            data.push({
                time: values[dateIdx],
                open: open,
                high: high,
                low: low,
                close: close
            });
        }

        return data;
    } catch (error) {
        console.error('Error loading stock data:', error);
        return [];
    }
}

// Update chart with new stock data
async function updateChart(ticker) {
    const data = await loadStockData(ticker);
    if (data.length === 0) {
        console.error('No data loaded for', ticker);
        return;
    }

    currentData = data;

    // Update candlestick data
    candlestickSeries.setData(data);

    // Update MA data
    maSeries.forEach(ma => {
        const maData = calculateSMA(data, ma.period);
        ma.series.setData(maData);
    });

    // Update RSI data
    if (rsiSeries) {
        const rsiData = calculateRSI(data, 14);
        rsiSeries.setData(rsiData);
    }

    // Fit content on main chart first
    chart.timeScale().fitContent();

    // Sync RSI chart to main chart after a brief delay to ensure rendering is complete
    if (rsiChart) {
        setTimeout(() => {
            const range = chart.timeScale().getVisibleLogicalRange();
            if (range) {
                rsiChart.timeScale().setVisibleLogicalRange(range);
            }
            // Also sync bar spacing
            const mainOptions = chart.timeScale().options();
            rsiChart.timeScale().applyOptions({
                barSpacing: mainOptions.barSpacing,
                rightOffset: mainOptions.rightOffset,
            });
        }, 50);
    }

    // Update title
    document.title = `${ticker} - ${NIFTY_50_STOCKS[ticker]}`;
}

// Populate stock selector
function populateStockSelector() {
    const select = document.getElementById('stockSelect');
    Object.keys(NIFTY_50_STOCKS).sort().forEach(ticker => {
        const option = document.createElement('option');
        option.value = ticker;
        option.textContent = `${ticker} - ${NIFTY_50_STOCKS[ticker]}`;
        select.appendChild(option);
    });

    select.addEventListener('change', (e) => {
        updateChart(e.target.value);
    });
}

// Setup indicators panel
function setupIndicatorsPanel() {
    const toggle = document.getElementById('indicatorsToggle');
    const dropdown = document.getElementById('indicatorsDropdown');

    toggle.addEventListener('click', () => {
        dropdown.classList.toggle('active');
    });

    // Close dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (!toggle.contains(e.target) && !dropdown.contains(e.target)) {
            dropdown.classList.remove('active');
        }
    });

    // Candlestick toggle
    document.getElementById('toggleCandles').addEventListener('change', (e) => {
        toggleCandlesticks(e.target.checked);
    });

    // RSI toggle
    document.getElementById('toggleRSI').addEventListener('change', (e) => {
        toggleRSI(e.target.checked);
    });

    // Add custom MA
    document.getElementById('addMaBtn').addEventListener('click', () => {
        const periodInput = document.getElementById('customMaPeriod');
        const colorInput = document.getElementById('customMaColor');

        const period = parseInt(periodInput.value);
        const color = colorInput.value;

        if (period >= 2 && period <= 500) {
            addMA(period, color);
            periodInput.value = '';
        } else {
            alert('Please enter a period between 2 and 500');
        }
    });
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    initChart();
    populateStockSelector();
    setupIndicatorsPanel();
    renderMAToggles();
    renderMALegend();

    // Load first stock (RELIANCE as default)
    const defaultStock = 'RELIANCE';
    document.getElementById('stockSelect').value = defaultStock;
    updateChart(defaultStock);
});

// Time Machine: Go to specific date
function goToDate() {
    const input = document.getElementById('timeMachineDate');
    const targetDate = input.value;

    if (!targetDate) {
        alert('Please select a date first');
        return;
    }

    if (!currentData || currentData.length === 0) {
        alert('Chart data not loaded yet');
        return;
    }

    // Find the closest index for the target date
    let targetIndex = -1;

    for (let i = 0; i < currentData.length; i++) {
        if (currentData[i].time >= targetDate) {
            targetIndex = i;
            break;
        }
    }

    // If target date is beyond last data point, use last valid index but warn
    if (targetIndex === -1) {
        if (targetDate > currentData[currentData.length - 1].time) {
            targetIndex = currentData.length - 1;
        } else {
            alert('Date not found');
            return;
        }
    }

    // Calculate visible range breadth to preserve zoom
    const currentRange = chart.timeScale().getVisibleLogicalRange();
    let rangeBreadth = 50; // Default fallback

    if (currentRange) {
        rangeBreadth = currentRange.to - currentRange.from;
    }

    // Center the view on targetIndex
    const halfBreadth = rangeBreadth / 2;
    const newFrom = targetIndex - halfBreadth;
    const newTo = targetIndex + halfBreadth;

    // Apply new range
    chart.timeScale().setVisibleLogicalRange({
        from: newFrom,
        to: newTo
    });
}

// Allow Enter key in date input
// Allow Enter key in date input
const dateInput = document.getElementById('timeMachineDate');
if (dateInput) {
    dateInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            goToDate();
        }
    });
}

// === QUERY SIDEBAR LOGIC ===

// Toggle Sidebar
const queryToggle = document.getElementById('querySidebarToggle');
const querySidebar = document.getElementById('querySidebar');
const closeSidebar = document.getElementById('closeSidebar');
const runQueryBtn = document.getElementById('runQueryBtn');
const resultsList = document.getElementById('resultsList');
const resultCount = document.getElementById('resultCount');

if (queryToggle && querySidebar && closeSidebar) {
    queryToggle.addEventListener('click', () => {
        querySidebar.classList.add('active');
    });

    closeSidebar.addEventListener('click', () => {
        querySidebar.classList.remove('active');
    });
}

// Run Query
if (runQueryBtn) {
    runQueryBtn.addEventListener('click', runQuery);
}

function runQuery() {
    const query = document.getElementById('queryInput').value.trim();
    if (!query) {
        alert('Please enter a condition');
        return;
    }

    if (!currentData || currentData.length === 0) {
        alert('No data loaded');
        return;
    }

    resultsList.innerHTML = '<div style="color: #787b86; padding: 10px;">Evaluating...</div>';

    // 1. Identify needed indicators
    const neededMAs = parseNeededMAs(query);

    // 2. Ensure all needed MAs are calculated
    const contextData = prepareContextData(neededMAs);

    // 3. Evaluate condition for each day
    const matches = [];

    try {
        for (let i = 0; i < currentData.length; i++) {
            const ctx = contextData[i];
            // Skip days where indicators might be null (e.g. start of data)
            if (!isValidContext(ctx, neededMAs)) continue;

            if (evaluateCondition(query, ctx)) {
                matches.push({
                    date: currentData[i].time,
                    ctx: ctx
                });
            }
        }

        displayResults(matches);
    } catch (e) {
        resultsList.innerHTML = `<div style="color: #ef5350; padding: 10px;">Error: ${e.message}</div>`;
    }
}

function parseNeededMAs(query) {
    const regex = /MA(\d+)/g;
    const mas = new Set();
    let match;
    while ((match = regex.exec(query)) !== null) {
        mas.add(parseInt(match[1]));
    }
    return Array.from(mas);
}

function prepareContextData(neededMAs) {
    // Pre-calculate any missing MAs
    const maCache = {};
    neededMAs.forEach(period => {
        maCache[`MA${period}`] = calculateSMA(currentData, period);
    });

    // RSI calculation
    const rsiValues = calculateRSI(currentData, 14); // Note: this has padding logic

    // Build per-day context
    return currentData.map((candle, index) => {
        const ctx = {
            OPEN: candle.open,
            HIGH: candle.high,
            LOW: candle.low,
            CLOSE: candle.close,
            RSI: index < 14 ? null : (rsiValues[index]?.value || null), // rsiValues aligns with currentData now
        };

        neededMAs.forEach(period => {
            // MA data array is also aligned with padding? 
            // calculateSMA returns array same length but with first (period-1) items skipped/undefined?
            // Let's check calculateSMA: it pushes result only when i >= period - 1.
            // So result array is SHORTER than currentData by (period-1).
            // We need to map it correctly.
            // SMA result[0] corresponds to currentData[period-1].

            const maArr = maCache[`MA${period}`];
            // The existing calculateSMA returns a stripped array. 
            // We need to match by time or index. 
            // Since maArr[0].time === currentData[period-1].time

            // Find value for this specific candle time
            // Optimization: Map is faster, but for now simple find is safer or direct index math
            // Index map: index i in currentData corresponds to index (i - (period-1)) in maArr

            const maIndex = index - (period - 1);
            if (maIndex >= 0 && maIndex < maArr.length) {
                ctx[`MA${period}`] = maArr[maIndex].value;
            } else {
                ctx[`MA${period}`] = null;
            }
        });

        return ctx;
    });
}

function isValidContext(ctx, neededMAs) {
    if (ctx.RSI === null && ctx.RSI_NEEDED) return false; // Basic check
    for (const period of neededMAs) {
        if (ctx[`MA${period}`] === null) return false;
    }
    return true;
}

function evaluateCondition(query, ctx) {
    // Replace tokens with values
    // We need to be careful about substring replacement (e.g. MA5 vs MA50)
    // Use regex with boundaries or strict replacement

    let evalString = query;

    // Replace operators (AND -> &&, OR -> ||)
    // Also support single = for equality by converting to ===, assuming it's not part of >=, <=, etc.
    // Simple robust approach: Replace strictly bounded AND/OR
    evalString = evalString.replace(/\bAND\b/gi, '&&');
    evalString = evalString.replace(/\bOR\b/gi, '||');

    // Replace single '=' with '===' 
    // We use a regex that looks for '=' not preceded/followed by operators
    // Note: JS regex lookbehind support can be varied, so we'll use a safer capture group approach
    // Match anything that is NOT <, >, !, = followed by = followed by NOT =
    evalString = evalString.replace(/([^=><!])=([^=])/g, '$1===$2');

    // Replace indicators with values
    // Sort keys by length desc to avoid replacing MA50 with (Value of MA5)0
    const keys = Object.keys(ctx).sort((a, b) => b.length - a.length);

    for (const key of keys) {
        const val = ctx[key];
        const regex = new RegExp(`\\b${key}\\b`, 'g');
        evalString = evalString.replace(regex, val);
    }

    // Security: sanitize eval string to only allow numbers, math ops, and boolean ops
    // Allowed: 0-9 . > < = & | ( ) true false - + * /
    // This is a rough sandbox. In prod, use a parser.
    // For this context, we'll try to execute it.

    try {
        // eslint-disable-next-line no-new-func
        return new Function(`return ${evalString}`)();
    } catch (e) {
        return false;
    }
}

function displayResults(matches) {
    resultCount.textContent = matches.length;
    resultsList.innerHTML = '';

    if (matches.length === 0) {
        resultsList.innerHTML = '<div style="padding:10px; color:#787b86;">No matching dates found.</div>';
        return;
    }

    // Sort by date desc (newest first)
    matches.reverse();

    matches.forEach(match => {
        const div = document.createElement('div');
        div.className = 'result-item';
        // Show some details? maybe just price or the first MA used
        div.innerHTML = `
            <span class="result-date">${match.date}</span>
            <span class="result-details">Close: ${match.ctx.CLOSE.toFixed(2)}</span>
        `;
        div.addEventListener('click', () => {
            // Use Time Machine logic
            const dateInput = document.getElementById('timeMachineDate');
            dateInput.value = match.date;
            goToDate(); // Jump!
        });
        resultsList.appendChild(div);
    });
}
