-- People type "cr 100" for CR-100 and drop leading zeros from barcodes, so
-- codes are compared in a stripped-down form.
CREATE FUNCTION model_keys(codes text[]) RETURNS text[]
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT coalesce(array_agg(upper(regexp_replace(code, '[^A-Za-z0-9]', '', 'g'))), '{}')
    FROM unnest(codes) AS code
$$;

CREATE FUNCTION upc_keys(codes text[]) RETURNS text[]
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT coalesce(array_agg(ltrim(code, '0')), '{}') FROM unnest(codes) AS code
$$;

DROP INDEX recalls_models_idx, recalls_upcs_idx;
ALTER TABLE recalls
    ADD COLUMN model_keys text[] GENERATED ALWAYS AS (model_keys(models)) STORED,
    ADD COLUMN upc_keys   text[] GENERATED ALWAYS AS (upc_keys(upcs)) STORED;
CREATE INDEX recalls_model_keys_idx ON recalls USING gin (model_keys);
CREATE INDEX recalls_upc_keys_idx ON recalls USING gin (upc_keys);

-- Names that identify who made a product, worked out from the notices.
CREATE TABLE recall_brands (
    recall_id bigint NOT NULL REFERENCES recalls (id) ON DELETE CASCADE,
    brand     text NOT NULL,
    PRIMARY KEY (recall_id, brand)
);
CREATE INDEX recall_brands_brand_idx ON recall_brands (brand);
CREATE INDEX recall_brands_trgm_idx ON recall_brands USING gin (brand gin_trgm_ops);
ALTER TABLE recalled_products DROP COLUMN brand;

-- Ordinary words such as "crib". A word that isn't here is probably a name.
CREATE TABLE common_words (word text PRIMARY KEY);
