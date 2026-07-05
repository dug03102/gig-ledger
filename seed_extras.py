"""
Loads locations_seed.json, expenses_seed.json, and travel_legs_seed.json
into the gig_ledger database. Run once, after schema.sql and seed.py:

  python seed_extras.py

Reads DB connection settings from config.py. Safe to re-run: locations are
upserted by (sport, name); expenses and travel legs are skipped if their id
already exists.
"""
import json
import time
import pymysql
import pymysql.cursors
from config import DB_CONFIG


def load_locations(cur):
    with open('locations_seed.json', encoding='utf-8') as f:
        locs = json.load(f)
    inserted, updated = 0, 0
    for loc in locs:
        cur.execute("SELECT id FROM locations WHERE sport=%s AND name=%s", (loc['sport'], loc['name']))
        row = cur.fetchone()
        if row:
            cur.execute("""
                UPDATE locations SET mileage=%s, tolls=%s, toll_amount=%s WHERE id=%s
            """, (loc['mileage'], bool(loc['tolls']), loc['tollAmount'], row['id']))
            updated += 1
        else:
            cur.execute("""
                INSERT INTO locations (sport, name, mileage, tolls, toll_amount)
                VALUES (%s,%s,%s,%s,%s)
            """, (loc['sport'], loc['name'], loc['mileage'], bool(loc['tolls']), loc['tollAmount']))
            inserted += 1
    print(f"Locations: inserted {inserted}, updated {updated}.")


def load_expenses(cur):
    with open('expenses_seed.json', encoding='utf-8') as f:
        expenses = json.load(f)
    inserted, skipped = 0, 0
    for i, e in enumerate(expenses):
        eid = f"exp_seed_{i:04d}"
        cur.execute("SELECT 1 FROM expenses WHERE id=%s", (eid,))
        if cur.fetchone():
            skipped += 1
            continue
        cur.execute("""
            INSERT INTO expenses (id, expense_date, description, amount, category, seller, event, year, notes)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (eid, e.get('date'), e.get('description'), e.get('amount') or 0,
              e.get('category'), e.get('seller'), e.get('event'), e.get('year'), e.get('notes')))
        inserted += 1
    print(f"Expenses: inserted {inserted} rows, skipped {skipped} already-existing rows.")


def load_travel_legs(cur):
    with open('travel_legs_seed.json', encoding='utf-8') as f:
        legs = json.load(f)
    inserted, skipped = 0, 0
    for i, g in enumerate(legs):
        gid = f"leg_seed_{i:04d}"
        cur.execute("SELECT 1 FROM travel_legs WHERE id=%s", (gid,))
        if cur.fetchone():
            skipped += 1
            continue
        cur.execute("""
            INSERT INTO travel_legs (id, leg_date, from_location, to_location, miles, event, year, toll_amount)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (gid, g.get('date'), g.get('from'), g.get('to'), g.get('miles') or 0,
              g.get('event'), g.get('year'), g.get('tollAmount') or 0))
        inserted += 1
    print(f"Travel legs: inserted {inserted} rows, skipped {skipped} already-existing rows.")


def main():
    conn = pymysql.connect(**DB_CONFIG, autocommit=False, cursorclass=pymysql.cursors.DictCursor)
    try:
        with conn.cursor() as cur:
            load_locations(cur)
            load_expenses(cur)
            load_travel_legs(cur)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == '__main__':
    main()
