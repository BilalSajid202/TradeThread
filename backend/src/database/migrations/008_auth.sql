CREATE TABLE login_guard(member TEXT PRIMARY KEY REFERENCES staff,attempts INTEGER NOT NULL,reset_at BIGINT NOT NULL,last_code BIGINT NOT NULL);
ALTER TABLE sessions ADD COLUMN binding TEXT;
CREATE INDEX session_expiry ON sessions(expires);
