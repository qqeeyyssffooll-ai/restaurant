-- Координаты точки доставки. Выполнить один раз (можно повторно).
ALTER TABLE orders ADD COLUMN IF NOT EXISTS delivery_lat double precision;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS delivery_lon double precision;
