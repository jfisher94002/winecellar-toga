PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS wines (
  wine_id       TEXT PRIMARY KEY,
  name          TEXT NOT NULL,
  wine_name     TEXT,
  varietals     TEXT,
  vintage       TEXT,
  region        TEXT,
  country       TEXT,
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bottles (
  bottle_id     TEXT PRIMARY KEY,
  wine_id       TEXT NOT NULL REFERENCES wines(wine_id) ON DELETE CASCADE,
  location      TEXT,
  purchase_date TEXT,
  purchase_price_cents INTEGER,
  status        TEXT NOT NULL DEFAULT 'cellared',
  notes         TEXT,
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
  note_id       TEXT PRIMARY KEY,
  wine_id       TEXT NOT NULL REFERENCES wines(wine_id) ON DELETE CASCADE,
  rating        INTEGER,
  body          TEXT,
  created_at    TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS wines_fts USING fts5(
  name, wine_name, varietals, region, country,
  content='wines', content_rowid='rowid'
);

-- Triggers to keep FTS synced
CREATE TRIGGER IF NOT EXISTS wines_ai AFTER INSERT ON wines BEGIN
  INSERT INTO wines_fts(rowid, name, wine_name, varietals, region, country)
  VALUES (new.rowid, new.name, new.wine_name, new.varietals, new.region, new.country);
END;
CREATE TRIGGER IF NOT EXISTS wines_ad AFTER DELETE ON wines BEGIN
  INSERT INTO wines_fts(wines_fts, rowid, name, wine_name, varietals, region, country)
  VALUES('delete', old.rowid, old.name, old.varietals, old.region, old.country);
END;
CREATE TRIGGER IF NOT EXISTS wines_au AFTER UPDATE ON wines BEGIN
  INSERT INTO wines_fts(wines_fts, rowid, name, wine_name, varietals, region, country)
  VALUES('delete', old.rowid, old.name, old.wine_name, old.varietals, old.region, old.country);
  INSERT INTO wines_fts(rowid, name, wine_name, varietals, region, country)
  VALUES (new.rowid, new.name, new.wine_name, new.varietals, new.region, new.country);
END;
