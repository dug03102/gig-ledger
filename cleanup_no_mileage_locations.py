"""
Cleans up duplicate "travel"-flagged saved locations.

Background: some locations were saved twice -- once with real mileage/toll
details, and once as a duplicate like "<Name> No Travel" (spelling of the
"No" part varies -- typos happen) with 0 miles/tolls, used for gigs where
mileage was actually tracked separately (multi-stop days). Now that gigs
have a real "separate mileage" flag (tracked in the Travel Log tab), these
duplicates aren't needed.

A location is "flagged" if the word "travel" (case-insensitive) appears
anywhere in its name -- that part is spelled consistently even where the
rest of the label has typos.

For every flagged location:
  1. Strip out the words "no"/"travel"/"mileage" and any parentheses/extra
     punctuation to get a candidate base name (e.g. "Memorial Field No
     Travel" -> "Memorial Field").
  2. Compare that candidate to every non-flagged same-sport location name:
       - exact match (case-insensitive, after normalizing whitespace)
         -> confident match, included in the plan
       - otherwise, similarity >= 0.6 (difflib) -> shown as a suggestion
         for manual review, NOT auto-applied
       - otherwise -> reported as no match found
  3. For confident matches, every gig currently pointing at the flagged
     location gets:
       - location   -> the matched real location's name
       - separateMileage -> TRUE
       - mileage, tolls, tollAmount -> 0 (matches what checking the box
         in the dashboard does)

The flagged location rows themselves are NOT deleted -- once you've
reviewed the report and confirmed the gigs moved correctly, you can delete
the now-unused ones from the Locations tab in the dashboard.

Usage:
  python cleanup_no_mileage_locations.py          # dry run -- prints the plan only
  python cleanup_no_mileage_locations.py --apply  # actually performs the updates
"""
import sys
import re
import difflib
import pymysql
from config import DB_CONFIG

FLAG_RE = re.compile(r'travel', re.IGNORECASE)
STRIP_WORDS_RE = re.compile(r'\b(no|travel|mileage)\b', re.IGNORECASE)
PUNCT_RE = re.compile(r'[()\-_/]+')
WHITESPACE_RE = re.compile(r'\s+')


def normalize(name):
    s = PUNCT_RE.sub(' ', name or '')
    s = STRIP_WORDS_RE.sub(' ', s)
    s = WHITESPACE_RE.sub(' ', s).strip()
    return s


def main():
    apply_changes = '--apply' in sys.argv

    conn = pymysql.connect(**DB_CONFIG, cursorclass=pymysql.cursors.DictCursor, autocommit=False)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, sport, name, mileage, tolls, toll_amount FROM locations")
            all_locs = cur.fetchall()

            flagged_locs = [l for l in all_locs if FLAG_RE.search(l['name'] or '')]

            if not flagged_locs:
                print("No locations with 'travel' in the name were found. Nothing to do.")
                return

            plan = []       # confident matches -- will be updated
            suggestions = []  # fuzzy matches -- printed for manual review, not applied
            skipped = []    # no match at all

            for loc in flagged_locs:
                candidate = normalize(loc['name'])
                same_sport_others = [
                    l for l in all_locs
                    if l['sport'] == loc['sport']
                    and l['id'] != loc['id']
                    and not FLAG_RE.search(l['name'] or '')
                ]

                cur.execute(
                    "SELECT COUNT(*) AS c FROM gigs WHERE sport=%s AND location=%s",
                    (loc['sport'], loc['name'])
                )
                gig_count = cur.fetchone()['c']

                exact = [l for l in same_sport_others if (l['name'] or '').strip().lower() == candidate.lower()]

                if len(exact) == 1:
                    plan.append({
                        'sport': loc['sport'],
                        'flagged_name': loc['name'],
                        'real_name': exact[0]['name'],
                        'gig_count': gig_count,
                    })
                    continue

                if same_sport_others:
                    names = [l['name'] for l in same_sport_others]
                    best = difflib.get_close_matches(candidate, names, n=1, cutoff=0.6)
                    if best:
                        ratio = difflib.SequenceMatcher(None, candidate.lower(), best[0].lower()).ratio()
                        suggestions.append({
                            'sport': loc['sport'],
                            'flagged_name': loc['name'],
                            'suggested_name': best[0],
                            'similarity': round(ratio * 100),
                            'gig_count': gig_count,
                        })
                        continue

                skipped.append({
                    'sport': loc['sport'],
                    'flagged_name': loc['name'],
                    'gig_count': gig_count,
                })

            print("=== Confident matches (will be updated) ===")
            if not plan:
                print("  (none)")
            for p in plan:
                print(f"  [{p['sport']}] \"{p['flagged_name']}\" -> \"{p['real_name']}\" "
                      f"({p['gig_count']} gig(s))")

            print("\n=== Fuzzy suggestions -- needs manual confirmation, NOT applied automatically ===")
            if not suggestions:
                print("  (none)")
            for s in suggestions:
                print(f"  [{s['sport']}] \"{s['flagged_name']}\" -- best guess: \"{s['suggested_name']}\" "
                      f"({s['similarity']}% similar, {s['gig_count']} gig(s) point here)")

            print("\n=== No match found ===")
            if not skipped:
                print("  (none)")
            for s in skipped:
                print(f"  [{s['sport']}] \"{s['flagged_name']}\" -- no candidate found "
                      f"({s['gig_count']} gig(s) point here)")

            if not apply_changes:
                print("\nDry run only -- no changes made. Re-run with --apply to perform the "
                      "confident-match updates above. Fuzzy suggestions are never auto-applied; "
                      "rename a location so the match becomes exact, then re-run, if you want "
                      "one of those handled automatically.")
                return

            total_updated = 0
            for p in plan:
                cur.execute("""
                    UPDATE gigs
                    SET location=%s, separate_mileage=1, mileage=0, tolls=0, toll_amount=0
                    WHERE sport=%s AND location=%s
                """, (p['real_name'], p['sport'], p['flagged_name']))
                total_updated += cur.rowcount

            conn.commit()
            print(f"\nUpdated {total_updated} gig row(s) across {len(plan)} location(s).")
            print("The flagged location entries were left in place -- delete them from the "
                  "Locations tab once you've confirmed everything looks right.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == '__main__':
    main()

