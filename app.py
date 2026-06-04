from flask import Flask, render_template, request, jsonify
from datetime import datetime, date, timedelta
import sqlite3, os

app = Flask(__name__)
DB = os.path.join(os.path.dirname(__file__), 'study.db')

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(sessions)").fetchall()]

        if not cols:
            # Fresh install — create with seconds only
            conn.execute('''CREATE TABLE sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                subject TEXT DEFAULT 'General',
                duration_seconds INTEGER NOT NULL DEFAULT 0,
                notes TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )''')
        elif 'duration_seconds' not in cols:
            # Old schema — add duration_seconds, migrate data
            conn.execute("ALTER TABLE sessions ADD COLUMN duration_seconds INTEGER NOT NULL DEFAULT 0")
            conn.execute("UPDATE sessions SET duration_seconds = COALESCE(duration_minutes,0) * 60")
        elif 'duration_minutes' in cols:
            # Both columns exist — rebuild table without duration_minutes
            conn.execute('''CREATE TABLE IF NOT EXISTS sessions_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                subject TEXT DEFAULT 'General',
                duration_seconds INTEGER NOT NULL DEFAULT 0,
                notes TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )''')
            conn.execute('''INSERT INTO sessions_new (id,date,subject,duration_seconds,notes,created_at)
                SELECT id,date,subject,
                    CASE WHEN duration_seconds>0 THEN duration_seconds ELSE COALESCE(duration_minutes,0)*60 END,
                    notes,created_at FROM sessions''')
            conn.execute("DROP TABLE sessions")
            conn.execute("ALTER TABLE sessions_new RENAME TO sessions")

        conn.commit()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM sessions ORDER BY date DESC, created_at DESC').fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/sessions', methods=['POST'])
def add_session():
    data = request.json
    secs = int(data.get('duration_seconds', 0))
    if secs == 0 and 'duration_minutes' in data:
        secs = int(data['duration_minutes']) * 60
    with get_db() as conn:
        cursor = conn.execute(
            'INSERT INTO sessions (date, subject, duration_seconds, notes) VALUES (?,?,?,?)',
            (data['date'], data.get('subject','General'), secs, data.get('notes',''))
        )
        conn.commit()
        new_id = cursor.lastrowid
    return jsonify({'ok': True, 'id': new_id})

@app.route('/api/sessions/<int:sid>', methods=['PATCH'])
def update_session(sid):
    data = request.json
    secs = int(data.get('duration_seconds', 0))
    if secs == 0 and 'duration_minutes' in data:
        secs = int(data['duration_minutes']) * 60
    with get_db() as conn:
        conn.execute(
            'UPDATE sessions SET duration_seconds=?, notes=? WHERE id=?',
            (secs, data.get('notes',''), sid)
        )
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/sessions/<int:sid>', methods=['DELETE'])
def delete_session(sid):
    with get_db() as conn:
        conn.execute('DELETE FROM sessions WHERE id=?', (sid,))
        conn.commit()
    return jsonify({'ok': True})

@app.route('/api/stats', methods=['GET'])
def get_stats():
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM sessions ORDER BY date ASC').fetchall()
    sessions = [dict(r) for r in rows]

    total_seconds = sum(s.get('duration_seconds', 0) for s in sessions)
    active_days = len(set(s['date'] for s in sessions))

    day_set = sorted(set(s['date'] for s in sessions))
    current_streak, longest_streak, temp = 0, 0, 0
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    for i, d in enumerate(day_set):
        if i == 0:
            temp = 1
        else:
            prev = (datetime.strptime(day_set[i-1], '%Y-%m-%d') + timedelta(days=1)).strftime('%Y-%m-%d')
            temp = temp + 1 if d == prev else 1
        longest_streak = max(longest_streak, temp)

    if day_set:
        last = day_set[-1]
        if last == today or last == yesterday:
            cs_temp = 0
            for d in reversed(day_set):
                expected = (date.today() - timedelta(days=cs_temp)).isoformat()
                if d == expected:
                    cs_temp += 1
                else:
                    break
            current_streak = cs_temp

    week_start = (date.today() - timedelta(days=date.today().weekday())).isoformat()
    week_sessions = [s for s in sessions if s['date'] >= week_start]
    week_seconds = sum(s.get('duration_seconds', 0) for s in week_sessions)
    week_phases = len(week_sessions)

    heatmap = {}
    for s in sessions:
        heatmap[s['date']] = heatmap.get(s['date'], 0) + s.get('duration_seconds', 0)

    chart_data = {}
    for i in range(13, -1, -1):
        d = (date.today() - timedelta(days=i)).isoformat()
        chart_data[d] = 0
    for s in sessions:
        if s['date'] in chart_data:
            chart_data[s['date']] += s.get('duration_seconds', 0)

    return jsonify({
        'total_seconds': total_seconds,
        'active_days': active_days,
        'total_sessions': len(sessions),
        'current_streak': current_streak,
        'longest_streak': longest_streak,
        'week_seconds': week_seconds,
        'week_phases': week_phases,
        'heatmap': heatmap,
        'chart_data': chart_data,
    })

if __name__ == '__main__':
    init_db()
    print('\n🎯 Study Tracker running at http://localhost:5000\n')
    app.run(debug=True, port=5000)
