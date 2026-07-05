"""
Loads seed_data.json into the gig_ledger.gigs table.
Run once, after creating the schema: python seed.py

Reads DB connection settings from config.py (copy config.example.py to config.py first).
Safe to re-run: it skips rows whose id already exists.
"""
import json
import pymysql
from config import DB_CONFIG

def main():
    with open('seed_data.json', encoding='utf-8') as f:
        gigs = json.load(f)

    conn = pymysql.connect(**DB_CONFIG, autocommit=False)
    inserted, skipped = 0, 0
    try:
        with conn.cursor() as cur:
            for g in gigs:
                cur.execute("SELECT 1 FROM gigs WHERE id=%s", (g['id'],))
                if cur.fetchone():
                    skipped += 1
                    continue
                cur.execute("""
                    INSERT INTO gigs
                      (id, sport, event_date, event, level, location, roles,
                       paid, amount, mileage, tolls, toll_amount, check_no,
                       date_paid, innings, notes)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (
                    g['id'], g['sport'], g.get('date'), g.get('event'),
                    g.get('level'), g.get('location'), json.dumps(g.get('roles') or []),
                    bool(g.get('paid')), g.get('amount') or 0, g.get('mileage') or 0,
                    bool(g.get('tolls')), g.get('tollAmount') or 0, g.get('checkNo'),
                    g.get('datePaid'), g.get('innings'), g.get('notes')
                ))
                inserted += 1
        conn.commit()
        print(f"Inserted {inserted} rows, skipped {skipped} already-existing rows.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    main()
