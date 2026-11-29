-- Таблиця 1: для даних із CSV-файлів (наприклад, реєстр організацій / витрат)
CREATE TABLE IF NOT EXISTS csv_data_records (
    id SERIAL PRIMARY KEY,
    external_id VARCHAR(50) NOT NULL,
    organization_name VARCHAR(255) NOT NULL,
    region VARCHAR(100),
    amount NUMERIC(12, 2),
    record_date DATE,
    source_file VARCHAR(255),
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблиця 2: для даних із JSON-файлів (наприклад, звіти або конфігурації)
CREATE TABLE IF NOT EXISTS json_reports (
    id SERIAL PRIMARY KEY,
    report_code VARCHAR(100) NOT NULL,
    category VARCHAR(100),
    status VARCHAR(50),
    payload JSONB,
    source_file VARCHAR(255),
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);