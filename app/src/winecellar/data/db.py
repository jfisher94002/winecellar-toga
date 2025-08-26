import sqlite3, pathlib, datetime, uuid

DB_PATH = pathlib.Path("winecellar.db")  # later: move to app-specific data dir

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def connect():
    """Open a SQLite connection, ensuring schema exists."""
    new_db = not DB_PATH.exists()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    if new_db:
        init_schema(conn)
    else:
        # Run any necessary migrations for existing databases
        migrate_schema(conn)
    return conn

def init_schema(conn):
    schema_file = pathlib.Path(__file__).with_name("schema.sql")
    sql = schema_file.read_text()
    conn.executescript(sql)
    conn.commit()

def migrate_schema(conn):
    """Apply any necessary schema migrations to existing databases."""
    # Migration 1: Change vintage column from INTEGER to TEXT
    try:
        # Check if vintage column is INTEGER (old schema)
        cursor = conn.execute("PRAGMA table_info(wines)")
        columns = cursor.fetchall()
        vintage_column = next((col for col in columns if col['name'] == 'vintage'), None)
        
        if vintage_column and vintage_column['type'] == 'INTEGER':
            print("Migrating vintage column from INTEGER to TEXT...")
            # SQLite doesn't support ALTER COLUMN, so we need to recreate the table
            conn.executescript("""
                -- Create new table with TEXT vintage
                CREATE TABLE wines_new (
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
                
                -- Copy data, converting vintage to TEXT
                INSERT INTO wines_new 
                SELECT wine_id, name, wine_name, varietals, 
                       CAST(vintage AS TEXT), region, country, created_at, updated_at 
                FROM wines;
                
                -- Drop old table and rename new one
                DROP TABLE wines;
                ALTER TABLE wines_new RENAME TO wines;
                
                -- Recreate FTS table
                DROP TABLE IF EXISTS wines_fts;
                CREATE VIRTUAL TABLE wines_fts USING fts5(
                  name, wine_name, varietals, region, country,
                  content='wines', content_rowid='rowid'
                );
                
                -- Recreate triggers
                DROP TRIGGER IF EXISTS wines_ai;
                DROP TRIGGER IF EXISTS wines_ad;
                DROP TRIGGER IF EXISTS wines_au;
                
                CREATE TRIGGER wines_ai AFTER INSERT ON wines BEGIN
                  INSERT INTO wines_fts(rowid, name, wine_name, varietals, region, country)
                  VALUES (new.rowid, new.name, new.wine_name, new.varietals, new.region, new.country);
                END;
                
                CREATE TRIGGER wines_ad AFTER DELETE ON wines BEGIN
                  INSERT INTO wines_fts(wines_fts, rowid, name, wine_name, varietals, region, country)
                  VALUES('delete', old.rowid, old.name, old.wine_name, old.varietals, old.region, old.country);
                END;
                
                CREATE TRIGGER wines_au AFTER UPDATE ON wines BEGIN
                  INSERT INTO wines_fts(wines_fts, rowid, name, wine_name, varietals, region, country)
                  VALUES('delete', old.rowid, old.name, old.wine_name, old.varietals, old.region, old.country);
                  INSERT INTO wines_fts(rowid, name, wine_name, varietals, region, country)
                  VALUES (new.rowid, new.name, new.wine_name, new.varietals, new.region, new.country);
                END;
                
                -- Rebuild FTS index
                INSERT INTO wines_fts(wines_fts) VALUES('rebuild');
            """)
            conn.commit()
            print("Migration completed successfully!")
    except Exception as e:
        print(f"Migration failed: {e}")
        # Don't raise the error to avoid breaking the app

# --- CRUD helpers ---

def add_wine(conn, name, wine_name=None, varietals=None, vintage=None,
             region=None, country=None):
    wid = str(uuid.uuid4())
    ts = now()
    conn.execute("""
      INSERT INTO wines (wine_id, name, wine_name, varietals, vintage,
                         region, country, created_at, updated_at)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (wid, name, wine_name, varietals, vintage, region, country, ts, ts))
    conn.commit()
    return wid

def list_wines(conn, limit=50):
    cur = conn.execute("SELECT * FROM wines ORDER BY updated_at DESC LIMIT ?", (limit,))
    return cur.fetchall()

def search_wines(conn, query):
    cur = conn.execute("""
      SELECT w.* FROM wines w
      JOIN wines_fts f ON f.rowid = w.rowid
      WHERE wines_fts MATCH ?
      ORDER BY rank
    """, (query,))
    return cur.fetchall()

def add_bottle(conn, wine_id, location=None, purchase_date=None,
               purchase_price_cents=None, status="cellared", notes=None):
    bid = str(uuid.uuid4())
    ts = now()
    conn.execute("""
      INSERT INTO bottles (bottle_id, wine_id, location, purchase_date, purchase_price_cents,
                           status, notes, created_at, updated_at)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (bid, wine_id, location, purchase_date, purchase_price_cents, status, notes, ts, ts))
    conn.commit()
    return bid