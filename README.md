# Lead Score Manager (Flask + AI + Chart.js)

A minimal, production-ready starter for lead scoring:
- Flask + SQLAlchemy (SQLite)
- Simulated Facebook lead import
- AI scoring (Logistic Regression with fallback heuristic)
- Dashboard charts with Chart.js
- Pages: Dashboard, Leads, Major Leads, Low Leads, Profile, Add Lead
- Simple demo auth (admin/admin)

## Quickstart
```bash
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000 and login with **admin / admin**.

## Notes
- Click **Import Fake FB Leads** for sample data
- Click **Train AI Model** after you have some leads to fit a real model
- Thresholds: Major ≥ 0.70, Low < 0.40 (editable in app.py)
