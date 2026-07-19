"""
Imports any gigs from seed_data.json that aren't already in the gigs table.

Unlike seed.py, this dedupes on CONTENT (date + event + location + sport),
not just id -- so it's safe to run even if some existing rows were entered
manually through the dashboard and don't carry the original gig_XXXX ids.

Run from the project folder (same place seed.py lives):
  python import_missing_gigs.py

Safe to re-run: anything already present (by id or by content match) is skipped.
"""
import json
import pymysql
from config import DB_CONFIG


def existing_keys(cur):
    cur.execute("SELECT id, event_date, event, location, sport FROM gigs")
    rows = cur.fetchall()
    by_id = set()
    by_content = set()
    for row in rows:
        rid, date, event, location, sport = row
        by_id.add(rid)
        date_str = date.isoformat() if date else ''
        by_content.add((date_str, event or '', location or '', sport or ''))
    return by_id, by_content


def main():
    with open('seed_data.json', encoding='utf-8') as f:
        gigs = json.load(f)

    conn = pymysql.connect(**DB_CONFIG, autocommit=False)
    inserted, skipped_id, skipped_content = 0, 0, 0
    try:
        with conn.cursor() as cur:
            by_id, by_content = existing_keys(cur)

            for g in gigs:
                key = (g.get('date', ''), g.get('event', '') or '',
                       g.get('location', '') or '', g.get('sport', '') or '')

                if g['id'] in by_id:
                    skipped_id += 1
                    continue
                if key in by_content:
                    skipped_content += 1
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
                # keep our in-memory sets current in case seed_data.json has its own dupes
                by_id.add(g['id'])
                by_content.add(key)

        conn.commit()
        print(f"Inserted {inserted} rows.")
        print(f"Skipped {skipped_id} already present by id, {skipped_content} already present by content match.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == '__main__':
    main()
