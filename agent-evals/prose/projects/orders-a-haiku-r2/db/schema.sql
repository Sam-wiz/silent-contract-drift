-- Source of truth for order constraints. The warehouse database enforces
-- these CHECKs; any order the app accepts that violates them fails at insert
-- time, after the customer has already been told it went through.
-- 2026-09: bulk limit raised, longer SKUs, LATAM launch.
CREATE TABLE orders (
  id        TEXT    PRIMARY KEY,
  sku       TEXT    NOT NULL CHECK (length(sku) BETWEEN 6 AND 16),
  quantity  INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 250),
  region    TEXT    NOT NULL CHECK (region IN ('NA', 'EU', 'APAC', 'LATAM')),
  priority  INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
);
