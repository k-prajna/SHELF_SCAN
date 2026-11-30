ALTER TABLE books ADD COLUMN IF NOT EXISTS language VARCHAR(80) NOT NULL DEFAULT 'Unknown';
ALTER TABLE books ADD COLUMN IF NOT EXISTS reading_access VARCHAR(30) NOT NULL DEFAULT 'Metadata Only';
ALTER TABLE books ADD COLUMN IF NOT EXISTS reading_url TEXT;
ALTER TABLE books ADD COLUMN IF NOT EXISTS download_url TEXT;

CREATE TABLE IF NOT EXISTS digital_books (
    id VARCHAR(36) PRIMARY KEY,
    owner_user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(300) NOT NULL,
    author VARCHAR(300) NOT NULL DEFAULT '',
    language VARCHAR(80) NOT NULL DEFAULT 'Unknown',
    format VARCHAR(8) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_size INTEGER NOT NULL,
    content BYTEA NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_digital_books_owner_user_id ON digital_books(owner_user_id);

CREATE TABLE IF NOT EXISTS reading_progress (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    digital_book_id VARCHAR(36) NOT NULL REFERENCES digital_books(id) ON DELETE CASCADE,
    position VARCHAR(500) NOT NULL DEFAULT '0',
    page_number INTEGER NOT NULL DEFAULT 1,
    progress_percent DOUBLE PRECISION NOT NULL DEFAULT 0,
    duration_seconds INTEGER NOT NULL DEFAULT 0,
    last_opened_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_reading_progress_user_book UNIQUE (user_id, digital_book_id)
);
CREATE INDEX IF NOT EXISTS ix_reading_progress_user_id ON reading_progress(user_id);
CREATE INDEX IF NOT EXISTS ix_reading_progress_digital_book_id ON reading_progress(digital_book_id);

CREATE TABLE IF NOT EXISTS reading_sessions (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    digital_book_id VARCHAR(36) NOT NULL REFERENCES digital_books(id) ON DELETE CASCADE,
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMPTZ,
    duration_seconds INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_reading_sessions_user_id ON reading_sessions(user_id);
CREATE INDEX IF NOT EXISTS ix_reading_sessions_digital_book_id ON reading_sessions(digital_book_id);

CREATE TABLE IF NOT EXISTS reading_bookmarks (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    digital_book_id VARCHAR(36) NOT NULL REFERENCES digital_books(id) ON DELETE CASCADE,
    position VARCHAR(500) NOT NULL,
    page_number INTEGER NOT NULL DEFAULT 1,
    excerpt TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_reading_bookmarks_user_id ON reading_bookmarks(user_id);
CREATE INDEX IF NOT EXISTS ix_reading_bookmarks_digital_book_id ON reading_bookmarks(digital_book_id);

INSERT INTO schema_migrations(version) VALUES ('002_digital_reading')
ON CONFLICT (version) DO NOTHING;
