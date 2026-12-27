-- USDA names the company separately. CPSC only has it in the title.
ALTER TABLE recalls ADD COLUMN makers text[] NOT NULL DEFAULT '{}';
