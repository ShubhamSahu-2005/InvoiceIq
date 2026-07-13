CREATE TABLE IF NOT EXISTS invoices (
    id SERIAL PRIMARY KEY,
    vendor_name TEXT,
    invoice_number TEXT,
    invoice_date TEXT,
    tax_amount NUMERIC,
    total_amount NUMERIC,
    confidence_notes TEXT,
    source_file_path TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS line_items (
    id SERIAL PRIMARY KEY,
    invoice_id INTEGER REFERENCES invoices(id) ON DELETE CASCADE,
    description TEXT,
    quantity NUMERIC,
    unit_price NUMERIC,
    amount NUMERIC
);