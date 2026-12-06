CREATE DATABASE IF NOT EXISTS agriyield;
USE agriyield;

CREATE TABLE IF NOT EXISTS assessments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    state VARCHAR(120) NOT NULL,
    district VARCHAR(120) NOT NULL,
    soil VARCHAR(120) NOT NULL,
    crop VARCHAR(120) NOT NULL,
    yield_per_hectare DOUBLE NOT NULL,
    area DOUBLE NOT NULL,
    price_per_kg DOUBLE NOT NULL,
    total_production DOUBLE NOT NULL,
    gross_revenue DOUBLE NOT NULL,
    financing_estimate DOUBLE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
