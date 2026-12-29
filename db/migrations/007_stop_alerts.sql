-- The secret in the "stop these emails" link. It isn't hashed, because every email
-- has to include it again. All it can do is turn alert emails off.
ALTER TABLE users ADD COLUMN stop_token uuid NOT NULL UNIQUE DEFAULT gen_random_uuid();
