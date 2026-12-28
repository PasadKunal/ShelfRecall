-- Checks the rules the tables should enforce. Everything is rolled back.
\set ON_ERROR_STOP on
BEGIN;

INSERT INTO recalls (source, recall_number, title, recall_date, url)
VALUES ('cpsc', 'TEST-1', 'Test crib recall', '2026-01-01', 'https://example.com/1');

INSERT INTO recalled_products (recall_id, name)
SELECT id, 'Example Wooden Crib' FROM recalls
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

-- Deleting an account has to remove everything saved for it.
DO $$
DECLARE
    owner uuid;
    list uuid;
    item bigint;
    recall bigint;
    match bigint;
BEGIN
    INSERT INTO recalls (source, recall_number, title, recall_date, url)
    VALUES ('cpsc', 'TEST-3', 'Test chair recall', '2026-01-01', 'https://example.com/3')
    RETURNING id INTO recall;
    INSERT INTO users (email) VALUES ('schema-test@example.com') RETURNING id INTO owner;
    INSERT INTO sessions VALUES ('\x01', owner, now());
    INSERT INTO watchlists (user_id, name) VALUES (owner, 'Test') RETURNING id INTO list;
    INSERT INTO watch_items (watchlist_id, position, text)
    VALUES (list, 1, 'test chair') RETURNING id INTO item;
    INSERT INTO matches (item_id, recall_id, answer, reasons, score)
    VALUES (item, recall, 'Check this', '{}', 1) RETURNING id INTO match;
    INSERT INTO outbox (match_id, contents) VALUES (match, '{}');

    BEGIN
        INSERT INTO matches (item_id, recall_id, answer, reasons, score)
        VALUES (item, recall, 'Likely match', '{}', 1);
        RAISE EXCEPTION 'the same match was stored twice';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO outbox (match_id, contents) VALUES (match, '{}');
        RAISE EXCEPTION 'the same match was queued twice';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    DELETE FROM users WHERE id = owner;
    ASSERT NOT EXISTS (SELECT FROM sessions WHERE user_id = owner)
       AND NOT EXISTS (SELECT FROM watchlists WHERE id = list)
       AND NOT EXISTS (SELECT FROM watch_items WHERE id = item)
       AND NOT EXISTS (SELECT FROM matches WHERE id = match)
       AND NOT EXISTS (SELECT FROM outbox WHERE match_id = match),
        'something was left behind after an account was deleted';
END $$;

ROLLBACK;
\echo schema checks passed
