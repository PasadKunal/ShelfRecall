-- Checks the rules the tables should enforce. Everything is rolled back.
\set ON_ERROR_STOP on
BEGIN;

INSERT INTO recalls (source, recall_number, title, recall_date, url)
VALUES ('cpsc', 'TEST-1', 'Test crib recall', '2026-01-01', 'https://example.com/1');

INSERT INTO recalled_products (recall_id, name, models)
SELECT id, 'Example Wooden Crib', '{CR-100,CR-200}' FROM recalls
WHERE recall_number = 'TEST-1';

DO $$
BEGIN
    BEGIN
        INSERT INTO recalls (source, recall_number, title, recall_date, url)
        VALUES ('cpsc', 'TEST-1', 'Copy', '2026-01-01', 'https://example.com/1');
        RAISE EXCEPTION 'duplicate recall was accepted';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO recalls (source, recall_number, title, recall_date, url)
        VALUES ('cpsc', 'TEST-2', 'No link', '2026-01-01', '');
        RAISE EXCEPTION 'recall without a link was accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    ASSERT (SELECT count(*) FROM recalled_products
            WHERE word_similarity('woden crib', name) > 0.5
              AND name = 'Example Wooden Crib') = 1,
        'misspelled search missed the crib';

    DELETE FROM recalls WHERE recall_number = 'TEST-1';
    ASSERT NOT EXISTS (SELECT 1 FROM recalled_products
                       WHERE name = 'Example Wooden Crib'),
        'products were left behind after their recall was deleted';
END $$;

ROLLBACK;
\echo schema checks passed
