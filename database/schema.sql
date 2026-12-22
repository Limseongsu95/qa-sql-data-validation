-- E-Commerce Data Quality (DQ) Validation Schema
-- Normalized 5-table relational structure for SQLite

DROP TABLE IF EXISTS dq_audit_results;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    user_id       INTEGER PRIMARY KEY,
    email         TEXT,
    username      TEXT NOT NULL,
    tier          TEXT NOT NULL DEFAULT 'STANDARD', -- STANDARD, SILVER, GOLD, VIP
    created_at    TEXT NOT NULL
);

CREATE TABLE products (
    product_id    INTEGER PRIMARY KEY,
    sku           TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    category      TEXT NOT NULL,
    unit_price    INTEGER NOT NULL,
    stock_qty     INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE orders (
    order_id      INTEGER PRIMARY KEY,
    user_id       INTEGER NOT NULL,
    status        TEXT NOT NULL, -- PAID, PENDING, CANCELLED, REFUNDED
    total_amount  INTEGER NOT NULL,
    ordered_at    TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);

CREATE TABLE order_items (
    item_id       INTEGER PRIMARY KEY,
    order_id      INTEGER NOT NULL,
    product_id    INTEGER NOT NULL,
    quantity      INTEGER NOT NULL,
    unit_price    INTEGER NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders (order_id),
    FOREIGN KEY (product_id) REFERENCES products (product_id)
);

CREATE TABLE payments (
    payment_id      INTEGER PRIMARY KEY,
    order_id        INTEGER NOT NULL,
    payment_method  TEXT NOT NULL, -- CARD, BANK_TRANSFER, KAKAOPAY, NAVERPAY
    paid_amount     INTEGER NOT NULL,
    status          TEXT NOT NULL, -- SUCCESS, FAILED, CANCELLED
    paid_at         TEXT NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders (order_id)
);

CREATE TABLE dq_audit_results (
    audit_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_timestamp   TEXT NOT NULL,
    rule_id         TEXT NOT NULL,
    rule_name       TEXT NOT NULL,
    severity        TEXT NOT NULL,
    violation_count INTEGER NOT NULL,
    impact_amount   INTEGER NOT NULL
);

-- Indexes for analytical query performance
CREATE INDEX idx_orders_user_id ON orders(user_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
CREATE INDEX idx_payments_order_id ON payments(order_id);
CREATE INDEX idx_payments_status ON payments(status);
