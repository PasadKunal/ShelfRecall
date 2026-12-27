-- The words in each notice, and how many notices use each word. A rare word such
-- as "playpen" says much more about a match than a common one such as "white".
CREATE TABLE recall_words (
    recall_id bigint PRIMARY KEY REFERENCES recalls (id) ON DELETE CASCADE,
    -- Label A: title and product names. Label D: start of the description.
    words     tsvector NOT NULL
);
CREATE INDEX recall_words_idx ON recall_words USING gin (words);

CREATE TABLE word_counts (
    word    text PRIMARY KEY,
    notices integer NOT NULL
);
