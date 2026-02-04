import { NextRequest, NextResponse } from 'next/server';
import { getCachedStockData, getLastCachedDate, cacheStockData, StockDataRow } from '@/lib/supabase';
import { fetchYahooFinanceData, formatIndianSymbol } from '@/lib/yahoo-finance';

export async function GET(
    request: NextRequest,
    { params }: { params: Promise<{ symbol: string }> }
) {
    const { symbol } = await params;

    if (!symbol) {
        return NextResponse.json({ error: 'Symbol is required' }, { status: 400 });
    }

    try {
        const yahooSymbol = formatIndianSymbol(symbol);

        // Check if we have cached data
        let cachedData = await getCachedStockData(yahooSymbol);
        const lastCachedDate = await getLastCachedDate(yahooSymbol);

        // Determine if we need to fetch new data
        const today = new Date().toISOString().split('T')[0];
        const needsFetch = !lastCachedDate || lastCachedDate < today;

        if (needsFetch) {
            // Fetch from Yahoo Finance (start from last cached date or 10 years ago)
            const startDate = lastCachedDate
                ? new Date(new Date(lastCachedDate).getTime() + 24 * 60 * 60 * 1000).toISOString().split('T')[0]
                : undefined;

            const newData = await fetchYahooFinanceData(yahooSymbol, startDate);

            if (newData.length > 0) {
                // Convert to StockDataRow format
                const rows: StockDataRow[] = newData.map(quote => ({
                    symbol: yahooSymbol,
                    date: quote.date.toISOString().split('T')[0],
                    open: quote.open,
                    high: quote.high,
                    low: quote.low,
                    close: quote.close,
                    volume: quote.volume,
                }));

                // Cache the new data
                await cacheStockData(rows);

                // If we had cached data, merge with new data
                if (cachedData) {
                    // Filter out duplicates and merge
                    const existingDates = new Set(cachedData.map(d => d.date));
                    const uniqueNewRows = rows.filter(r => !existingDates.has(r.date));
                    cachedData = [...cachedData, ...uniqueNewRows].sort(
                        (a, b) => new Date(a.date).getTime() - new Date(b.date).getTime()
                    );
                } else {
                    cachedData = rows;
                }
            }
        }

        if (!cachedData || cachedData.length === 0) {
            return NextResponse.json({ error: 'No data available' }, { status: 404 });
        }

        // Transform to chart-friendly format
        const chartData = cachedData.map(row => ({
            time: row.date,
            open: row.open,
            high: row.high,
            low: row.low,
            close: row.close,
            volume: row.volume,
        }));

        return NextResponse.json({
            symbol: yahooSymbol,
            data: chartData,
            lastUpdated: new Date().toISOString()
        });

    } catch (error) {
        console.error('Error fetching stock data:', error);
        return NextResponse.json(
            { error: 'Failed to fetch stock data' },
            { status: 500 }
        );
    }
}
