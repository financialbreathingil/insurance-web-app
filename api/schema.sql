-- Agents table: one row per insurance agent
CREATE TABLE IF NOT EXISTS agents (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug                  TEXT UNIQUE NOT NULL,       -- URL slug e.g. "itai-keller"
  first_name            TEXT NOT NULL,
  last_name             TEXT NOT NULL,
  license_number        TEXT,
  company_agent_number  TEXT,
  agency_name           TEXT,
  phone                 TEXT,
  email                 TEXT NOT NULL,              -- receives filled PDFs
  logo_url              TEXT,                       -- optional branding logo
  created_at            TIMESTAMPTZ DEFAULT NOW()
);

-- Submissions table: one row per client submission
CREATE TABLE IF NOT EXISTS submissions (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  agent_id          UUID REFERENCES agents(id),
  status            TEXT DEFAULT 'filling',
  -- filling → pending_signature → pending_agent → complete
  ocr_fields        JSONB,           -- raw OCR output from ID photos
  form_fields       JSONB,           -- reviewed/edited fields from client
  client_name       TEXT,
  client_signature  TEXT,            -- base64 PNG data URL
  client_signed_at  TIMESTAMPTZ,
  agent_signature   TEXT,
  agent_signed_at   TIMESTAMPTZ,
  pdf_paths         JSONB,
  created_at        TIMESTAMPTZ DEFAULT NOW()
);

-- Seed a test agent (update with real data)
INSERT INTO agents (slug, first_name, last_name, license_number, agency_name, email, phone)
VALUES ('itai-keller', 'איתי', 'קלר', '12345', 'סוכנות קלר', 'itaikeller@example.com', '054-0000000')
ON CONFLICT (slug) DO NOTHING;
