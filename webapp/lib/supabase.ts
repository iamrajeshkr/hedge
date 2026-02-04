import { createClient } from '@supabase/supabase-js';

const supabaseUrl = process.env.SUPABASE_URL!;
const supabaseKey = process.env.SUPABASE_SECRET_KEY!;

export const supabase = createClient(supabaseUrl, supabaseKey);

// Types for stock data
export interface StockDataRow {
    id?: string;
    symbol: string;
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
    created_at?: string;
}

// Check if we have recent data for a symbol
export async function getCachedStockData(symbol: string): Promise<StockDataRow[] | null> {
    const { data, error } = await supabase
        .from('stock_data')
        .select('*')
        .eq('symbol', symbol)
        .order('date', { ascending: true });

    if (error || !data || data.length === 0) {
        return null;
    }

    return data;
}

// Get the last cached date for a symbol
export async function getLastCachedDate(symbol: string): Promise<string | null> {
    const { data, error } = await supabase
        .from('stock_data')
        .select('date')
        .eq('symbol', symbol)
        .order('date', { ascending: false })
        .limit(1);

    if (error || !data || data.length === 0) {
        return null;
    }

    return data[0].date;
}

// Cache stock data in Supabase
export async function cacheStockData(rows: StockDataRow[]): Promise<void> {
    if (rows.length === 0) return;

    // Upsert to handle duplicates
    const { error } = await supabase
        .from('stock_data')
        .upsert(rows, { onConflict: 'symbol,date' });

    if (error) {
        console.error('Error caching stock data:', error);
    }
}
