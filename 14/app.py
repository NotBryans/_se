import csv
import datetime
import io
import os
import sqlite3
from flask import Flask, Response, jsonify, render_template_string, request

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "cuttrack.db")

TARGETS = {"calories": 2200, "protein": 165, "carbs": 260, "fat": 55}


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(seed=True):
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS meals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT NOT NULL,
            name TEXT NOT NULL,
            calories REAL NOT NULL,
            protein REAL NOT NULL,
            carbs REAL NOT NULL,
            fat REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT NOT NULL,
            exercise TEXT NOT NULL,
            weight_kg REAL NOT NULL,
            reps INTEGER NOT NULL,
            rpe REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS daily_metrics (
            log_date TEXT PRIMARY KEY,
            steps INTEGER NOT NULL DEFAULT 0,
            bodyweight_kg REAL NOT NULL DEFAULT 0
        );
    """)
    if seed:
        existing = cur.execute("SELECT COUNT(*) FROM meals").fetchone()[0]
        if existing == 0:
            today = datetime.date.today()
            sample_days = [
                (4, 2150, 74.6, 12400),
                (3, 2080, 74.4, 15200),
                (2, 2240, 74.2, 11800),
                (1, 1980, 74.1, 16500),
            ]
            for offset, cal, bw, steps in sample_days:
                d = (today - datetime.timedelta(days=offset)).isoformat()
                cur.execute(
                    "INSERT INTO meals (log_date, name, calories, protein, carbs, fat) VALUES (?, ?, ?, ?, ?, ?)",
                    (d, "Whole-Food Daily Prep", cal, 168, 250, 52),
                )
                cur.execute(
                    "INSERT OR REPLACE INTO daily_metrics (log_date, steps, bodyweight_kg) VALUES (?, ?, ?)",
                    (d, steps, bw),
                )
            today_str = today.isoformat()
            cur.executemany(
                "INSERT INTO meals (log_date, name, calories, protein, carbs, fat) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (today_str, "Whole Eggs (6 pcs)", 430, 36, 3, 30),
                    (today_str, "Chicken Breast (250g)", 412, 77, 0, 9),
                    (today_str, "White Rice (2 bowls)", 520, 10, 116, 1),
                    (today_str, "Air-Fried Potatoes (300g)", 260, 6, 60, 0.5),
                ],
            )
            cur.executemany(
                "INSERT INTO workouts (log_date, exercise, weight_kg, reps, rpe) VALUES (?, ?, ?, ?, ?)",
                [
                    (today_str, "Incline Dumbbell Press (HIT Top Set)", 32.5, 8, 10.0),
                    (today_str, "Weighted Chin-Up (To Failure)", 15.0, 7, 10.0),
                ],
            )
            cur.execute(
                "INSERT OR REPLACE INTO daily_metrics (log_date, steps, bodyweight_kg) VALUES (?, ?, ?)",
                (today_str, 14200, 73.9),
            )
    conn.commit()
    conn.close()


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-TW">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CutTrack Pro — Nutrition & HIT Tracker</title>
  <style>
    :root {
      --bg: #0b0f17; --card: #131a26; --border: #232f44;
      --text: #f1f5f9; --muted: #94a3b8;
      --accent: #38bdf8; --green: #22c55e; --amber: #f59e0b; --red: #ef4444;
    }
    * { box-sizing: border-box; font-family: "Segoe UI", system-ui, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); padding: 20px; }
    .container { max-width: 1180px; margin: 0 auto; }
    header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 20px; }
    h1 { margin: 0; font-size: 1.6rem; letter-spacing: 0.5px; }
    .badge { background: #1e293b; color: var(--accent); padding: 4px 10px; border-radius: 999px; font-size: 0.8rem; margin-left: 8px; }
    .controls { display: flex; gap: 10px; align-items: center; }
    input, button { background: #0f172a; color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px; font-size: 0.9rem; }
    button { background: var(--accent); color: #082f49; font-weight: 700; cursor: pointer; border: none; }
    button:hover { opacity: 0.9; }
    button.secondary { background: #1e293b; color: var(--text); border: 1px solid var(--border); }
    button.danger { background: transparent; color: var(--red); border: 1px solid #3f1d24; padding: 4px 8px; font-size: 0.8rem; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px; }
    .card h2 { margin: 0 0 14px; font-size: 1.05rem; color: var(--accent); }
    .macro-row { margin-bottom: 12px; }
    .macro-label { display: flex; justify-content: space-between; font-size: 0.88rem; margin-bottom: 4px; }
    .bar { height: 9px; background: #1e293b; border-radius: 999px; overflow: hidden; }
    .fill { height: 100%; border-radius: 999px; transition: width 0.25s; }
    .presets { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
    .presets button { background: #1e293b; color: var(--text); font-weight: 500; font-size: 0.82rem; padding: 6px 10px; }
    .form-row { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-bottom: 8px; }
    .form-row.full { grid-template-columns: 1fr; }
    ul { list-style: none; padding: 0; margin: 12px 0 0; }
    li { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px solid #1e293b; font-size: 0.88rem; }
    .sub { color: var(--muted); font-size: 0.78rem; display: block; }
    svg { width: 100%; height: 180px; display: block; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>CutTrack Pro <span class="badge">Final Showcase v2.0</span></h1>
        <span class="sub">Full-Stack Nutrition, NEAT & HIT Progressive Overload Dashboard — 資工二 11141230 宋明輝</span>
      </div>
      <div class="controls">
        <input type="date" id="datePicker" />
        <button class="secondary" onclick="window.location='/api/export/csv'">Export CSV</button>
      </div>
    </header>

    <div class="grid">
      <div class="card">
        <h2>Daily Calorie & Macro Progress</h2>
        <div id="macroBars"></div>
        <div style="margin-top:16px; padding-top:12px; border-top:1px solid var(--border);">
          <div class="form-row">
            <div><span class="sub">Daily Steps (NEAT)</span><input type="number" id="stepsInput" style="width:100%" /></div>
            <div><span class="sub">Bodyweight (kg)</span><input type="number" step="0.1" id="bwInput" style="width:100%" /></div>
          </div>
          <button style="width:100%" onclick="saveMetrics()">Save Daily Metrics</button>
        </div>
      </div>

      <div class="card">
        <h2>7-Day Calorie & Bodyweight Trend</h2>
        <svg id="trendSvg" viewBox="0 0 420 180"></svg>
        <span class="sub" style="margin-top:8px;">Bars = Daily Calories (kcal)  |  Gold Line = Morning Bodyweight (kg)</span>
      </div>

      <div class="card">
        <h2>Meals & One-Click Presets</h2>
        <div class="presets">
          <button onclick="addPreset('Chicken Breast (200g)', 330, 62, 0, 7)">+ Chicken 200g</button>
          <button onclick="addPreset('Whole Eggs (4 pcs)', 288, 24, 2, 20)">+ 4 Eggs</button>
          <button onclick="addPreset('White Rice (1 bowl)', 260, 5, 58, 0.5)">+ Rice</button>
          <button onclick="addPreset('Air-Fried Potato (200g)', 174, 4, 40, 0.3)">+ Potato</button>
          <button onclick="addPreset('Banana (1 pc)', 105, 1.3, 27, 0.4)">+ Banana</button>
        </div>
        <div class="form-row full"><input id="mName" placeholder="Custom food name" /></div>
        <div class="form-row">
          <input type="number" id="mCal" placeholder="Calories" />
          <input type="number" id="mPro" placeholder="Protein (g)" />
          <input type="number" id="mCarb" placeholder="Carbs (g)" />
          <input type="number" id="mFat" placeholder="Fat (g)" />
        </div>
        <button style="width:100%" onclick="addMeal()">Add Meal</button>
        <ul id="mealList"></ul>
      </div>

      <div class="card">
        <h2>HIT Working Sets (To Failure)</h2>
        <div class="form-row full"><input id="wEx" placeholder="Exercise (e.g., Weighted Dips)" /></div>
        <div class="form-row">
          <input type="number" step="0.5" id="wKg" placeholder="Weight (kg)" />
          <input type="number" id="wReps" placeholder="Reps" />
        </div>
        <div class="form-row full"><input type="number" step="0.5" id="wRpe" placeholder="RPE (8 - 10)" value="10" /></div>
        <button style="width:100%" onclick="addWorkout()">Log HIT Top Set</button>
        <ul id="workoutList"></ul>
      </div>
    </div>
  </div>

  <script>
    const TARGETS = {{ targets | tojson }};
    const picker = document.getElementById("datePicker");
    picker.value = new Date().toISOString().slice(0, 10);
    picker.addEventListener("change", loadDay);

    async function loadDay() {
      const date = picker.value;
      const res = await fetch(`/api/day?date=${date}`);
      const data = await res.json();

      const t = data.totals;
      const bars = [
        ["Calories", t.calories, TARGETS.calories, "kcal", "#38bdf8"],
        ["Protein", t.protein, TARGETS.protein, "g", "#22c55e"],
        ["Carbs", t.carbs, TARGETS.carbs, "g", "#f59e0b"],
        ["Fat", t.fat, TARGETS.fat, "g", "#ef4444"]
      ];
      document.getElementById("macroBars").innerHTML = bars.map(([lbl, v, goal, unit, col]) => {
        const pct = Math.min(100, Math.round((v / goal) * 100));
        return `<div class="macro-row">
          <div class="macro-label"><span>${lbl}</span><span>${Math.round(v)} / ${goal} ${unit} (${pct}%)</span></div>
          <div class="bar"><div class="fill" style="width:${pct}%;background:${col}"></div></div>
        </div>`;
      }).join("");

      document.getElementById("stepsInput").value = data.metrics.steps;
      document.getElementById("bwInput").value = data.metrics.bodyweight_kg;

      document.getElementById("mealList").innerHTML = data.meals.map(m =>
        `<li><div><strong>${m.name}</strong><span class="sub">${m.calories} kcal | P ${m.protein}g / C ${m.carbs}g / F ${m.fat}g</span></div>
         <button class="danger" onclick="delMeal(${m.id})">X</button></li>`
      ).join("") || "<li><span class='sub'>No meals logged for this date.</span></li>";

      document.getElementById("workoutList").innerHTML = data.workouts.map(w =>
        `<li><div><strong>${w.exercise}</strong><span class="sub">${w.weight_kg} kg x ${w.reps} reps @ RPE ${w.rpe}</span></div>
         <button class="danger" onclick="delWorkout(${w.id})">X</button></li>`
      ).join("") || "<li><span class='sub'>Rest / Recovery day (HIT split).</span></li>";

      loadTrends();
    }

    async function loadTrends() {
      const res = await fetch("/api/trends");
      const rows = await res.json();
      const svg = document.getElementById("trendSvg");
      if (!rows.length) { svg.innerHTML = ""; return; }
      const maxCal = Math.max(2500, ...rows.map(r => r.calories));
      const bws = rows.map(r => r.bodyweight_kg).filter(v => v > 0);
      const minBw = bws.length ? Math.min(...bws) - 1 : 70;
      const maxBw = bws.length ? Math.max(...bws) + 1 : 80;
      const stepX = 380 / Math.max(rows.length, 1);

      let html = "";
      let pts = [];
      rows.forEach((r, i) => {
        const x = 25 + i * stepX;
        const barH = Math.round((r.calories / maxCal) * 120);
        const y = 145 - barH;
        html += `<rect x="${x}" y="${y}" width="${Math.max(18, stepX - 18)}" height="${barH}" rx="4" fill="#38bdf8" opacity="0.75"></rect>`;
        html += `<text x="${x + 12}" y="165" fill="#94a3b8" font-size="10">${r.log_date.slice(5)}</text>`;
        if (r.bodyweight_kg > 0) {
          const bwY = 135 - ((r.bodyweight_kg - minBw) / Math.max(0.1, maxBw - minBw)) * 100;
          pts.push(`${x + 14},${bwY}`);
          html += `<circle cx="${x + 14}" cy="${bwY}" r="4" fill="#f59e0b"></circle>`;
          html += `<text x="${x + 2}" y="${bwY - 8}" fill="#f59e0b" font-size="10">${r.bodyweight_kg}kg</text>`;
        }
      });
      if (pts.length > 1) {
        html += `<polyline fill="none" stroke="#f59e0b" stroke-width="2.5" points="${pts.join(" ")}"></polyline>`;
      }
      svg.innerHTML = html;
    }

    async function addPreset(name, calories, protein, carbs, fat) {
      await fetch("/api/meals", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({log_date: picker.value, name, calories, protein, carbs, fat})
      });
      loadDay();
    }

    async function addMeal() {
      const name = document.getElementById("mName").value.trim();
      if (!name) return;
      await addPreset(
        name,
        Number(document.getElementById("mCal").value || 0),
        Number(document.getElementById("mPro").value || 0),
        Number(document.getElementById("mCarb").value || 0),
        Number(document.getElementById("mFat").value || 0)
      );
      ["mName","mCal","mPro","mCarb","mFat"].forEach(id => document.getElementById(id).value = "");
    }

    async function delMeal(id) { await fetch(`/api/meals/${id}`, {method: "DELETE"}); loadDay(); }

    async function addWorkout() {
      const exercise = document.getElementById("wEx").value.trim();
      if (!exercise) return;
      await fetch("/api/workouts", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
          log_date: picker.value, exercise,
          weight_kg: Number(document.getElementById("wKg").value || 0),
          reps: Number(document.getElementById("wReps").value || 0),
          rpe: Number(document.getElementById("wRpe").value || 10)
        })
      });
      ["wEx","wKg","wReps"].forEach(id => document.getElementById(id).value = "");
      loadDay();
    }

    async function delWorkout(id) { await fetch(`/api/workouts/${id}`, {method: "DELETE"}); loadDay(); }

    async function saveMetrics() {
      await fetch("/api/metrics", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
          log_date: picker.value,
          steps: Number(document.getElementById("stepsInput").value || 0),
          bodyweight_kg: Number(document.getElementById("bwInput").value || 0)
        })
      });
      loadDay();
    }

    loadDay();
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE, targets=TARGETS)


@app.route("/api/day")
def get_day():
    log_date = request.args.get("date") or datetime.date.today().isoformat()
    conn = get_conn()
    meals = [dict(r) for r in conn.execute("SELECT * FROM meals WHERE log_date=? ORDER BY id DESC", (log_date,))]
    workouts = [dict(r) for r in conn.execute("SELECT * FROM workouts WHERE log_date=? ORDER BY id DESC", (log_date,))]
    row = conn.execute("SELECT steps, bodyweight_kg FROM daily_metrics WHERE log_date=?", (log_date,)).fetchone()
    conn.close()
    totals = {
        "calories": sum(m["calories"] for m in meals),
        "protein": sum(m["protein"] for m in meals),
        "carbs": sum(m["carbs"] for m in meals),
        "fat": sum(m["fat"] for m in meals),
    }
    metrics = dict(row) if row else {"steps": 0, "bodyweight_kg": 0}
    return jsonify({"date": log_date, "meals": meals, "workouts": workouts, "totals": totals, "metrics": metrics})


@app.route("/api/meals", methods=["POST"])
def create_meal():
    d = request.get_json(force=True)
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO meals (log_date, name, calories, protein, carbs, fat) VALUES (?, ?, ?, ?, ?, ?)",
        (d["log_date"], d["name"], float(d["calories"]), float(d["protein"]), float(d["carbs"]), float(d["fat"])),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"id": new_id}), 201


@app.route("/api/meals/<int:meal_id>", methods=["DELETE"])
def delete_meal(meal_id):
    conn = get_conn()
    conn.execute("DELETE FROM meals WHERE id=?", (meal_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": meal_id})


@app.route("/api/workouts", methods=["POST"])
def create_workout():
    d = request.get_json(force=True)
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO workouts (log_date, exercise, weight_kg, reps, rpe) VALUES (?, ?, ?, ?, ?)",
        (d["log_date"], d["exercise"], float(d["weight_kg"]), int(d["reps"]), float(d["rpe"])),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"id": new_id}), 201


@app.route("/api/workouts/<int:workout_id>", methods=["DELETE"])
def delete_workout(workout_id):
    conn = get_conn()
    conn.execute("DELETE FROM workouts WHERE id=?", (workout_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": workout_id})


@app.route("/api/metrics", methods=["POST"])
def upsert_metrics():
    d = request.get_json(force=True)
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO daily_metrics (log_date, steps, bodyweight_kg) VALUES (?, ?, ?)",
        (d["log_date"], int(d["steps"]), float(d["bodyweight_kg"])),
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/trends")
def get_trends():
    conn = get_conn()
    rows = conn.execute("""
        SELECT d.log_date,
               COALESCE((SELECT SUM(calories) FROM meals m WHERE m.log_date = d.log_date), 0) AS calories,
               COALESCE(dm.bodyweight_kg, 0) AS bodyweight_kg,
               COALESCE(dm.steps, 0) AS steps
        FROM (
            SELECT log_date FROM meals
            UNION
            SELECT log_date FROM daily_metrics
        ) d
        LEFT JOIN daily_metrics dm ON dm.log_date = d.log_date
        ORDER BY d.log_date DESC
        LIMIT 7
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in reversed(rows)])


@app.route("/api/export/csv")
def export_csv():
    conn = get_conn()
    meals = conn.execute("SELECT log_date, name, calories, protein, carbs, fat FROM meals ORDER BY log_date DESC").fetchall()
    conn.close()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Date", "Food", "Calories", "Protein_g", "Carbs_g", "Fat_g"])
    for m in meals:
        writer.writerow([m["log_date"], m["name"], m["calories"], m["protein"], m["carbs"], m["fat"]])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=cuttrack_export.csv"},
    )


if __name__ == "__main__":
    init_db(seed=True)
    app.run(host="0.0.0.0", port=5000, debug=False)
