-- NEXORA developer identity, sessions, and API key metadata.
-- Secrets are never stored in plaintext. API key hashes are SHA-256 digests.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS nexora_users (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  display_name TEXT NOT NULL DEFAULT '',
  password_hash TEXT,
  password_salt TEXT,
  email_verified_at TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  CHECK ((password_hash IS NULL AND password_salt IS NULL) OR
         (password_hash IS NOT NULL AND password_salt IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS nexora_oauth_accounts (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES nexora_users(id) ON DELETE CASCADE,
  provider TEXT NOT NULL CHECK (provider IN ('google')),
  provider_subject TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(provider, provider_subject),
  UNIQUE(user_id, provider)
);

CREATE TABLE IF NOT EXISTS nexora_sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES nexora_users(id) ON DELETE CASCADE,
  token_hash TEXT NOT NULL UNIQUE,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL,
  last_seen_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS nexora_email_verification_tokens (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES nexora_users(id) ON DELETE CASCADE,
  token_hash TEXT NOT NULL UNIQUE,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL,
  consumed_at TEXT
);

CREATE TABLE IF NOT EXISTS nexora_oauth_states (
  state_hash TEXT PRIMARY KEY,
  code_verifier TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS nexora_api_keys (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES nexora_users(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  key_prefix TEXT NOT NULL,
  key_hash TEXT NOT NULL UNIQUE,
  tier TEXT NOT NULL DEFAULT 'free' CHECK (tier IN ('free','medium','high','max')),
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','revoked')),
  created_at TEXT NOT NULL,
  last_used_at TEXT,
  revoked_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_nexora_sessions_user ON nexora_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_nexora_sessions_expiry ON nexora_sessions(expires_at);
CREATE INDEX IF NOT EXISTS idx_nexora_verify_user ON nexora_email_verification_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_nexora_api_keys_user ON nexora_api_keys(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_nexora_api_keys_status ON nexora_api_keys(key_hash, status);
