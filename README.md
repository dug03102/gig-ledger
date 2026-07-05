# Gig Ledger — MySQL Edition

Your officiating/umpiring dashboard, backed by a MySQL database on this computer
instead of Claude's storage. Same dashboard (filters, charts, add/edit/delete,
CSV export) — plus saved locations with mileage/toll autofill, a one-time
expense tracker, and a multi-day travel mileage log.

## What's in this folder

- `schema.sql` — creates the `gig_ledger` database and all tables (gigs, locations, expenses, travel_legs)
- `seed_data.json` — your 526 existing gig records
- `seed.py` — one-time script that loads `seed_data.json` into MySQL
- `locations_seed.json`, `expenses_seed.json`, `travel_legs_seed.json` — your saved locations, one-time expenses, and travel legs, pulled from your spreadsheet
- `seed_extras.py` — one-time script that loads those three files into MySQL
- `server.py` — small Flask server: serves the dashboard and a REST API in front of MySQL
- `static/index.html` — the dashboard itself
- `config.example.py` — template for your MySQL connection details
- `requirements.txt` — Python packages needed

## One-time setup

1. **Install Python packages** (from this folder):
   ```
   pip install -r requirements.txt
   ```

2. **Create the database and tables.** Run this and enter your MySQL root password when prompted:
   ```
   mysql -u root -p < schema.sql
   ```

3. **Set your MySQL credentials.**
   ```
   cp config.example.py config.py
   ```
   Then open `config.py` and replace `YOUR_MYSQL_PASSWORD` with your actual MySQL password.
   (`config.py` is only read locally — never share it, since it contains your password.)

4. **Load your existing 526 gigs into the database** (only needs to be run once):
   ```
   python seed.py
   ```
   You should see: `Inserted 526 rows, skipped 0 already-existing rows.`

5. **Load your saved locations, expenses, and travel legs** (only needs to be run once):
   ```
   python seed_extras.py
   ```

## Running it

```
python server.py
```

Then open **http://localhost:5000** in your browser. Leave the terminal window open
while you use the dashboard — it's your local server. Close it (Ctrl+C) when you're done.

## Using it day to day

- Every time you want to use the dashboard, open a terminal in this folder and run
  `python server.py`, then go to `http://localhost:5000`.
- The dashboard now has four tabs:
  - **Gigs** — the original dashboard: add/edit/delete gigs, filter, charts, CSV export.
    When adding or editing a gig, pick a **Saved location** to auto-fill mileage,
    tolls, and toll amount (you can still adjust them afterward, or leave it on
    "Custom" and type a location that isn't saved yet).
  - **Locations** — manage the saved Track & Field / Baseball location lists
    (add, edit, delete). This is what feeds the autofill dropdown on the Gigs tab.
  - **Expenses** — track one-time costs like gear, dues, food, and lodging.
    Filter by year/category, see a running total, export to CSV.
  - **Travel Log** — track leg-by-leg mileage for multi-day trips (e.g. drive to
    the airport, hotel to venue, venue to next hotel). Filter by year/event,
    see total miles and tolls, export to CSV.
- Every change writes straight to your MySQL database, so it's there next time
  even if you restart your computer.

## Backing up your data

Since this is now a real database, back it up like you would any database:
```
mysqldump -u root -p gig_ledger > gig_ledger_backup.sql
```
Keep that file somewhere safe (cloud drive, external drive, etc.) — MySQL data
on a single computer isn't backed up automatically.

## Notes / things you might want next

- This only runs when your computer is on and `python server.py` is running —
  it isn't reachable from other devices unless you set up port forwarding or move
  the database to a server (say the word if you want help with that later).
- No login/password is required to use the dashboard itself — anyone with access
  to this computer while the server is running can view and edit the data.
- If port 5000 is already in use by something else, edit the last line of
  `server.py` and change `port=5000` to another number (e.g. `5050`).
- A few Track locations from your spreadsheet didn't have a mileage/toll value
  recorded (e.g. some "(No Travel)" entries and out-of-state one-offs) — they
  were seeded with 0 mileage/no tolls. Edit them on the Locations tab if you'd
  like to fill in real numbers.
