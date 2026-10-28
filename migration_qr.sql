-- Выполнить один раз в pgAdmin (Query Tool) на базе Render (и на локальной)
ALTER TABLE orders ADD COLUMN IF NOT EXISTS pickup_token varchar(64) UNIQUE;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS payment_method varchar(20);
