-- D1 schema for the contact form (functions/api/contact.ts with a LEADS_DB binding)
-- npx wrangler d1 create agency-leads ; npx wrangler d1 execute agency-leads --remote --file d1_leads.sql
CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created TEXT NOT NULL,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  message TEXT,
  source TEXT,
  status TEXT DEFAULT 'new'
);
CREATE INDEX IF NOT EXISTS leads_created ON leads(created);
