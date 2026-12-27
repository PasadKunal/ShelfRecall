-- CPSC gives barcodes per notice, and model numbers only appear in the notice
-- text. When a notice covers several products, we can't tell which product a
-- code belongs to, so the codes are stored on the notice.
ALTER TABLE recalls
    ADD COLUMN models text[] NOT NULL DEFAULT '{}',
    ADD COLUMN upcs   text[] NOT NULL DEFAULT '{}';

ALTER TABLE recalled_products
    DROP COLUMN models,
    DROP COLUMN upcs;

CREATE INDEX recalls_models_idx ON recalls USING gin (models);
CREATE INDEX recalls_upcs_idx ON recalls USING gin (upcs);
