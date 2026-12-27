-- Trigram search compares text by three-letter chunks, so "grako" finds "graco".
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- One row per official notice.
CREATE TABLE recalls (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source        text NOT NULL CHECK (source IN ('cpsc', 'fsis', 'fda', 'nhtsa')),
    recall_number text NOT NULL,
    title         text NOT NULL,
    description   text NOT NULL DEFAULT '',
    hazard        text NOT NULL DEFAULT '',
    remedy        text NOT NULL DEFAULT '',
    recall_date   date NOT NULL,
    -- Every match has to link to the official notice, so this can't be missing.
    url           text NOT NULL CHECK (url ~ '^https?://'),
    fetched_at    timestamptz NOT NULL DEFAULT now(),
    -- Loading the same notice twice must update it, not duplicate it.
    UNIQUE (source, recall_number)
);

-- One row per product named in a notice.
CREATE TABLE recalled_products (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    recall_id    bigint NOT NULL REFERENCES recalls (id) ON DELETE CASCADE,
    name         text NOT NULL,
    product_type text NOT NULL DEFAULT '',
    brand        text,
    -- Lists, because one product is often sold under several model numbers.
    models       text[] NOT NULL DEFAULT '{}',
    upcs         text[] NOT NULL DEFAULT '{}',
    UNIQUE (recall_id, name)
);

CREATE INDEX recalls_date_idx ON recalls (recall_date DESC);
CREATE INDEX recalled_products_name_trgm_idx
    ON recalled_products USING gin (name gin_trgm_ops);
