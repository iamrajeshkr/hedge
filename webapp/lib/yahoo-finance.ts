import YahooFinance from 'yahoo-finance2';

// Create Yahoo Finance instance
const yahooFinance = new YahooFinance();

export interface YahooQuote {
    date: Date;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
    adjClose?: number;
}

interface ChartQuote {
    date: Date;
    open: number | null;
    high: number | null;
    low: number | null;
    close: number | null;
    volume: number | null;
    adjClose?: number | null;
}

// Fetch historical data from Yahoo Finance
export async function fetchYahooFinanceData(
    symbol: string,
    startDate?: string
): Promise<YahooQuote[]> {
    try {
        // Use period1 for start date, default to 10 years ago
        const period1 = startDate || new Date(Date.now() - 10 * 365 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];

        const queryOptions = {
            period1,
            period2: new Date().toISOString().split('T')[0],
            interval: '1d' as const,
        };

        const result = await yahooFinance.chart(symbol, queryOptions);

        if (!result || !result.quotes || result.quotes.length === 0) {
            console.error(`No data returned for ${symbol}`);
            return [];
        }

        // Filter out any null/undefined values and map to our interface
        const validQuotes: YahooQuote[] = [];
        for (const quote of result.quotes) {
            if (
                quote.open !== null &&
                quote.open !== undefined &&
                quote.high !== null &&
                quote.high !== undefined &&
                quote.low !== null &&
                quote.low !== undefined &&
                quote.close !== null &&
                quote.close !== undefined &&
                quote.volume !== null &&
                quote.volume !== undefined
            ) {
                validQuotes.push({
                    date: quote.date,
                    open: quote.open,
                    high: quote.high,
                    low: quote.low,
                    close: quote.close,
                    volume: quote.volume,
                    adjClose: typeof quote.adjClose === 'number' ? quote.adjClose : undefined
                });
            }
        }
        return validQuotes;
    } catch (error) {
        console.error(`Error fetching Yahoo Finance data for ${symbol}:`, error);
        return [];
    }
}

// Format Yahoo symbol for Indian stocks (add .NS suffix)
export function formatIndianSymbol(ticker: string): string {
    // If it already has a suffix, return as-is
    if (ticker.includes('.')) {
        return ticker;
    }
    // Add NSE suffix for Indian stocks
    return `${ticker}.NS`;
}
