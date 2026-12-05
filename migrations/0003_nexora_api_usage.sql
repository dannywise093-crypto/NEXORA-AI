-- Daily request accounting for NEXORA's developer-facing model API.
CREATE TABLE IF NOT EXISTS nexora_api_usage_daily (
  key_id TEXT NOT NULL REFERENCES nexora_api_keys(id) ON DELETE CASCADE,
  usage_date TEXT NOT NULL,
  request_count INTEGER NOT NULL DEFAULT 0 CHECK (request_count >= 0),
  input_tokens_estimate INTEGER NOT NULL DEFAULT 0 CHECK (input_tokens_estimate >= 0),
  PRIMARY KEY (key_id, usage_date)
);
CREATE INDEX IF NOT EXISTS idx_nexora_api_usage_date ON nexora_api_usage_daily(usage_date);
