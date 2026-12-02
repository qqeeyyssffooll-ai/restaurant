-- Аккаунты, бонусы, промокоды, доставка. Выполнить один раз (можно повторно).
CREATE TABLE IF NOT EXISTS users (
    user_id       serial PRIMARY KEY,
    name          varchar(100) NOT NULL,
    phone         varchar(20) UNIQUE NOT NULL,
    password_hash text NOT NULL,
    bonus         int NOT NULL DEFAULT 0,
    created_at    timestamp NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS promo_codes (
    code    varchar(30) PRIMARY KEY,
    percent int NOT NULL CHECK (percent BETWEEN 1 AND 100),
    active  boolean NOT NULL DEFAULT true
);
INSERT INTO promo_codes (code, percent) VALUES ('WELCOME10', 10), ('FOOD15', 15)
ON CONFLICT DO NOTHING;

ALTER TABLE orders ADD COLUMN IF NOT EXISTS user_id int;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS discount numeric(10,2) NOT NULL DEFAULT 0;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS bonus_used int NOT NULL DEFAULT 0;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS delivery_address text;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS delivery_fee numeric(10,2) NOT NULL DEFAULT 0;
