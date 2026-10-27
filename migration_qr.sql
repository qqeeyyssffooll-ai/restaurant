-- Выполнить один раз в pgAdmin (Query Tool) на базе Render
ALTER TABLE orders ADD COLUMN IF NOT EXISTS pickup_token varchar(64) UNIQUE;
