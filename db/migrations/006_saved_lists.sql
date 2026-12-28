-- Saved lists. Deleting a user deletes everything below that belongs to them.
CREATE TABLE users (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email      text NOT NULL UNIQUE CHECK (email = lower(email)),
    created_at timestamptz NOT NULL DEFAULT now()
);

-- Only a hash of each secret is stored, so a leaked copy of the database can't be
-- used to sign in. Used and expired rows are kept for a day to limit how many
-- emails can be sent, then deleted.
CREATE TABLE sign_in_links (
    token_hash bytea PRIMARY KEY,
    email      text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    used_at    timestamptz
);
CREATE INDEX sign_in_links_created_idx ON sign_in_links (created_at);

CREATE TABLE sessions (
    token_hash bytea PRIMARY KEY,
    user_id    uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);
CREATE INDEX sessions_user_idx ON sessions (user_id);

CREATE TABLE watchlists (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    name       text NOT NULL CHECK (name <> ''),
    -- Whether the owner asked to be emailed about new recalls.
    alerts     boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    checked_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX watchlists_user_idx ON watchlists (user_id);

CREATE TABLE watch_items (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    watchlist_id uuid NOT NULL REFERENCES watchlists (id) ON DELETE CASCADE,
    position     integer NOT NULL,
    text         text NOT NULL CHECK (text <> ''),
    -- What to add to the line when it is too vague to check.
    note         text NOT NULL DEFAULT '',
    UNIQUE (watchlist_id, text)
);

-- Each item and recall pair is stored once and never forgotten, so the same match
-- is never reported as new twice.
CREATE TABLE matches (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_id   bigint NOT NULL REFERENCES watch_items (id) ON DELETE CASCADE,
    recall_id bigint NOT NULL REFERENCES recalls (id) ON DELETE CASCADE,
    answer    text NOT NULL CHECK (answer IN ('Likely match', 'Check this')),
    reasons   text[] NOT NULL,
    score     real NOT NULL,
    -- False when the latest check no longer found it.
    current   boolean NOT NULL DEFAULT true,
    found_at  timestamptz NOT NULL DEFAULT now(),
    -- Empty until the owner marks it as seen.
    seen_at   timestamptz,
    UNIQUE (item_id, recall_id)
);
CREATE INDEX matches_recall_idx ON matches (recall_id);

-- Alerts waiting for the Alert Service. Each is saved in the same transaction as
-- its match, so neither can exist without the other. No email address is copied
-- here: whoever sends the alert looks it up, and checks that it is still wanted.
CREATE TABLE outbox (
    event_id   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    match_id   bigint NOT NULL UNIQUE REFERENCES matches (id) ON DELETE CASCADE,
    contents   jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    sent_at    timestamptz
);
CREATE INDEX outbox_waiting_idx ON outbox (created_at) WHERE sent_at IS NULL;
