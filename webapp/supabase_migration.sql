-- Supabase SQL to create the stock_data table
-- Run this in the Supabase SQL Editor

CREATE TABLE IF NOT EXISTS stock_data (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    symbol TEXT NOT NULL,
    date DATE NOT NULL,
    open NUMERIC NOT NULL,
    high NUMERIC NOT NULL,
    low NUMERIC NOT NULL,
    close NUMERIC NOT NULL,
    volume BIGINT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(symbol, date)
);

-- Create an index for faster lookups
CREATE INDEX IF NOT EXISTS idx_stock_data_symbol ON stock_data(symbol);
CREATE INDEX IF NOT EXISTS idx_stock_data_symbol_date ON stock_data(symbol, date);

-- Enable Row Level Security (optional, for production)
-- ALTER TABLE stock_data ENABLE ROW LEVEL SECURITY;
-- CREATE POLICY "Allow all" ON stock_data FOR ALL USING (true);
