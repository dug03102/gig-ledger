"""
Gig Ledger backend.
Serves the dashboard (static/index.html) and a small REST API backed by MySQL.

Setup (see README.md for full details):
  pip install -r requirements.txt
  cp config.example.py config.py   # then edit config.py with your MySQL password
  mysql -u root -p < schema.sql
  python seed.py                    # one-time: loads your existing 526 gigs
  python server.py                  # starts the app at http://localhost:5000
"""
import json
import time
from flask import Flask, request, jsonify, send_from_directory
import pymysql
import pymysql.cursors
from config import DB_CONFIG

app = Flask(__name__, static_folder='static', static_url_path='')


def get_conn():
    return pymysql.connect(**DB_CONFIG, cursorclass=pymysql.cursors.DictCursor)


def row_to_gig(row):
    return {
        "id": row["id"],
        "sport": row["sport"],
        "date": row["event_date"].isoformat() if row["event_date"] else None,
        "event": row["event"],
        "level": row["level"],
        "location": row["location"],
        "roles": json.loads(row["roles"]) if row["roles"] else [],
        "paid": bool(row["paid"]),
        "amount": float(row["amount"]) if row["amount"] is not None else 0,
        "mileage": float(row["mileage"]) if row["mileage"] is not None else 0,
        "tolls": bool(row["tolls"]),
        "tollAmount": float(row["toll_amount"]) if row["toll_amount"] is not None else 0,
        "checkNo": row["check_no"],
        "datePaid": row["date_paid"].isoformat() if row["date_paid"] else None,
        "innings": float(row["innings"]) if row["innings"] is not None else None,
        "notes": row["notes"],
    }


def row_to_location(row):
    return {
        "id": row["id"],
        "sport": row["sport"],
        "name": row["name"],
        "mileage": float(row["mileage"]) if row["mileage"] is not None else 0,
        "tolls": bool(row["tolls"]),
        "tollAmount": float(row["toll_amount"]) if row["toll_amount"] is not None else 0,
    }


def row_to_expense(row):
    return {
        "id": row["id"],
        "date": row["expense_date"].isoformat() if row["expense_date"] else None,
        "description": row["description"],
        "amount": float(row["amount"]) if row["amount"] is not None else 0,
        "category": row["category"],
        "seller": row["seller"],
        "event": row["event"],
        "year": row["year"],
        "notes": row["notes"],
    }


def row_to_leg(row):
    return {
        "id": row["id"],
        "date": row["leg_date"].isoformat() if row["leg_date"] else None,
        "from": row["from_location"],
        "to": row["to_location"],
        "miles": float(row["miles"]) if row["miles"] is not None else 0,
        "event": row["event"],
        "year": row["year"],
        "tollAmount": float(row["toll_amount"]) if row["toll_amount"] is not None else 0,
    }


@app.route('/')
def index():
    return send_from_directory('static', 'index.html')


@app.route('/api/gigs', methods=['GET'])
def list_gigs():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM gigs ORDER BY event_date")
            rows = cur.fetchall()
        return jsonify([row_to_gig(r) for r in rows])
    finally:
        conn.close()


@app.route('/api/gigs', methods=['POST'])
def create_gig():
    g = request.get_json(force=True)
    new_id = f"gig_{int(time.time() * 1000)}"
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO gigs
                  (id, sport, event_date, event, level, location, roles,
                   paid, amount, mileage, tolls, toll_amount, check_no,
                   date_paid, innings, notes)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                new_id, g.get('sport'), g.get('date'), g.get('event'),
                g.get('level'), g.get('location'), json.dumps(g.get('roles') or []),
                bool(g.get('paid')), g.get('amount') or 0, g.get('mileage') or 0,
                bool(g.get('tolls')), g.get('tollAmount') or 0, g.get('checkNo'),
                g.get('datePaid'), g.get('innings'), g.get('notes')
            ))
        conn.commit()
        g['id'] = new_id
        return jsonify(g), 201
    finally:
        conn.close()


@app.route('/api/gigs/<gig_id>', methods=['PUT'])
def update_gig(gig_id):
    g = request.get_json(force=True)
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE gigs SET
                  sport=%s, event_date=%s, event=%s, level=%s, location=%s, roles=%s,
                  paid=%s, amount=%s, mileage=%s, tolls=%s, toll_amount=%s,
                  check_no=%s, date_paid=%s, innings=%s, notes=%s
                WHERE id=%s
            """, (
                g.get('sport'), g.get('date'), g.get('event'), g.get('level'),
                g.get('location'), json.dumps(g.get('roles') or []),
                bool(g.get('paid')), g.get('amount') or 0, g.get('mileage') or 0,
                bool(g.get('tolls')), g.get('tollAmount') or 0, g.get('checkNo'),
                g.get('datePaid'), g.get('innings'), g.get('notes'),
                gig_id
            ))
            if cur.rowcount == 0:
                return jsonify({"error": "gig not found"}), 404
        conn.commit()
        g['id'] = gig_id
        return jsonify(g)
    finally:
        conn.close()


@app.route('/api/gigs/<gig_id>', methods=['DELETE'])
def delete_gig(gig_id):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM gigs WHERE id=%s", (gig_id,))
            if cur.rowcount == 0:
                return jsonify({"error": "gig not found"}), 404
        conn.commit()
        return jsonify({"deleted": gig_id})
    finally:
        conn.close()


@app.route('/api/locations', methods=['GET'])
def list_locations():
    sport = request.args.get('sport')
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            if sport:
                cur.execute("SELECT * FROM locations WHERE sport=%s ORDER BY name", (sport,))
            else:
                cur.execute("SELECT * FROM locations ORDER BY sport, name")
            rows = cur.fetchall()
        return jsonify([row_to_location(r) for r in rows])
    finally:
        conn.close()


@app.route('/api/locations', methods=['POST'])
def create_location():
    l = request.get_json(force=True)
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO locations (sport, name, mileage, tolls, toll_amount)
                VALUES (%s,%s,%s,%s,%s)
            """, (l.get('sport'), l.get('name'), l.get('mileage') or 0,
                  bool(l.get('tolls')), l.get('tollAmount') or 0))
            new_id = cur.lastrowid
        conn.commit()
        l['id'] = new_id
        return jsonify(l), 201
    finally:
        conn.close()


@app.route('/api/locations/<int:loc_id>', methods=['PUT'])
def update_location(loc_id):
    l = request.get_json(force=True)
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE locations SET sport=%s, name=%s, mileage=%s, tolls=%s, toll_amount=%s
                WHERE id=%s
            """, (l.get('sport'), l.get('name'), l.get('mileage') or 0,
                  bool(l.get('tolls')), l.get('tollAmount') or 0, loc_id))
            if cur.rowcount == 0:
                return jsonify({"error": "location not found"}), 404
        conn.commit()
        l['id'] = loc_id
        return jsonify(l)
    finally:
        conn.close()


@app.route('/api/locations/<int:loc_id>', methods=['DELETE'])
def delete_location(loc_id):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM locations WHERE id=%s", (loc_id,))
            if cur.rowcount == 0:
                return jsonify({"error": "location not found"}), 404
        conn.commit()
        return jsonify({"deleted": loc_id})
    finally:
        conn.close()


@app.route('/api/expenses', methods=['GET'])
def list_expenses():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM expenses ORDER BY expense_date")
            rows = cur.fetchall()
        return jsonify([row_to_expense(r) for r in rows])
    finally:
        conn.close()


@app.route('/api/expenses', methods=['POST'])
def create_expense():
    e = request.get_json(force=True)
    new_id = f"exp_{int(time.time() * 1000)}"
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO expenses (id, expense_date, description, amount, category, seller, event, year, notes)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (new_id, e.get('date'), e.get('description'), e.get('amount') or 0,
                  e.get('category'), e.get('seller'), e.get('event'), e.get('year'), e.get('notes')))
        conn.commit()
        e['id'] = new_id
        return jsonify(e), 201
    finally:
        conn.close()


@app.route('/api/expenses/<expense_id>', methods=['PUT'])
def update_expense(expense_id):
    e = request.get_json(force=True)
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE expenses SET expense_date=%s, description=%s, amount=%s, category=%s,
                  seller=%s, event=%s, year=%s, notes=%s
                WHERE id=%s
            """, (e.get('date'), e.get('description'), e.get('amount') or 0, e.get('category'),
                  e.get('seller'), e.get('event'), e.get('year'), e.get('notes'), expense_id))
            if cur.rowcount == 0:
                return jsonify({"error": "expense not found"}), 404
        conn.commit()
        e['id'] = expense_id
        return jsonify(e)
    finally:
        conn.close()


@app.route('/api/expenses/<expense_id>', methods=['DELETE'])
def delete_expense(expense_id):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM expenses WHERE id=%s", (expense_id,))
            if cur.rowcount == 0:
                return jsonify({"error": "expense not found"}), 404
        conn.commit()
        return jsonify({"deleted": expense_id})
    finally:
        conn.close()


@app.route('/api/travel-legs', methods=['GET'])
def list_travel_legs():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM travel_legs ORDER BY leg_date")
            rows = cur.fetchall()
        return jsonify([row_to_leg(r) for r in rows])
    finally:
        conn.close()


@app.route('/api/travel-legs', methods=['POST'])
def create_travel_leg():
    g = request.get_json(force=True)
    new_id = f"leg_{int(time.time() * 1000)}"
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO travel_legs (id, leg_date, from_location, to_location, miles, event, year, toll_amount)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """, (new_id, g.get('date'), g.get('from'), g.get('to'), g.get('miles') or 0,
                  g.get('event'), g.get('year'), g.get('tollAmount') or 0))
        conn.commit()
        g['id'] = new_id
        return jsonify(g), 201
    finally:
        conn.close()


@app.route('/api/travel-legs/<leg_id>', methods=['PUT'])
def update_travel_leg(leg_id):
    g = request.get_json(force=True)
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE travel_legs SET leg_date=%s, from_location=%s, to_location=%s, miles=%s,
                  event=%s, year=%s, toll_amount=%s
                WHERE id=%s
            """, (g.get('date'), g.get('from'), g.get('to'), g.get('miles') or 0,
                  g.get('event'), g.get('year'), g.get('tollAmount') or 0, leg_id))
            if cur.rowcount == 0:
                return jsonify({"error": "travel leg not found"}), 404
        conn.commit()
        g['id'] = leg_id
        return jsonify(g)
    finally:
        conn.close()


@app.route('/api/travel-legs/<leg_id>', methods=['DELETE'])
def delete_travel_leg(leg_id):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM travel_legs WHERE id=%s", (leg_id,))
            if cur.rowcount == 0:
                return jsonify({"error": "travel leg not found"}), 404
        conn.commit()
        return jsonify({"deleted": leg_id})
    finally:
        conn.close()


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
