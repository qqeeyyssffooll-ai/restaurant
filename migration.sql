-- Выполнить один раз в pgAdmin (Query Tool) на базе Render (и на локальной).
-- Можно запускать повторно: ничего не сломается.
ALTER TABLE orders ADD COLUMN IF NOT EXISTS pickup_token varchar(64) UNIQUE;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS payment_method varchar(20);
ALTER TABLE orders ADD COLUMN IF NOT EXISTS branch_id int;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS ready_at timestamp;

ALTER TABLE menu ADD COLUMN IF NOT EXISTS cook_minutes int NOT NULL DEFAULT 10;
UPDATE menu SET cook_minutes = CASE category
    WHEN 'Fast Food' THEN 10
    WHEN 'Soups & Rice' THEN 15
    WHEN 'Pasta & Pizza' THEN 20
    WHEN 'Salads & Desserts' THEN 7
    WHEN 'Drinks' THEN 2
    ELSE 10 END;

CREATE TABLE IF NOT EXISTS reviews (
    review_id  serial PRIMARY KEY,
    branch_id  int NOT NULL,
    author     varchar(50) NOT NULL,
    rating     int NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment    text,
    created_at timestamp NOT NULL DEFAULT now()
);
