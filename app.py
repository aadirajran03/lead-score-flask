from flask import Flask, render_template, request, redirect, url_for, flash, session
from models import db, Lead, User
from fb_sync import fetch_facebook_leads
from ai import load, train_and_save, score_one
from datetime import datetime
import pandas as pd
import os

MAJOR_THRESHOLD = 0.7
LOW_THRESHOLD = 0.4
MODEL_PATH = "model.pkl"

def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dev_key_change_me"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///leads.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username="admin").first():
            db.session.add(User(username="admin", password="admin"))
            db.session.commit()
    return app

app = create_app()

def login_required(fn):
    from functools import wraps
    @wraps(fn)
    def w(*a, **k):
        if not session.get("user"):
            return redirect(url_for("login"))
        return fn(*a, **k)
    return w

def _model():
    return load(MODEL_PATH)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username")
        p = request.form.get("password")
        user = User.query.filter_by(username=u, password=p).first()
        if user:
            session["user"] = u
            return redirect(url_for("dashboard"))
        flash("Invalid credentials. Try admin/admin (demo).")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

@app.route("/")
@login_required
def dashboard():
    leads = Lead.query.order_by(Lead.created_at.desc()).all()
    total = len(leads)
    converted = sum(1 for l in leads if l.converted)
    conv_rate = round((converted/total)*100,2) if total else 0
    scores_pct = [round((l.ai_score or 0)*100,2) for l in leads]
    # pie by category
    by_cat = {}
    for l in leads:
        key = l.category or "Unknown"
        by_cat[key] = by_cat.get(key,0)+1
    # major/low counts
    major = sum(1 for l in leads if (l.ai_score or 0) >= MAJOR_THRESHOLD)
    low = sum(1 for l in leads if (l.ai_score or 0) < LOW_THRESHOLD)
    return render_template("index.html",
        total=total, conv_rate=conv_rate, major=major, low=low,
        by_cat=by_cat, scores=scores_pct)

@app.route("/leads")
@login_required
def leads_view():
    q = Lead.query
    category = request.args.get("category")
    location = request.args.get("location")
    search = request.args.get("search")
    if category: q = q.filter(Lead.category==category)
    if location: q = q.filter(Lead.location==location)
    if search:
        like = f"%{search}%"
        q = q.filter((Lead.name.ilike(like)) | (Lead.email.ilike(like)) | (Lead.phone.ilike(like)))
    leads = q.order_by(Lead.created_at.desc()).all()
    categories = sorted({l.category for l in Lead.query.all() if l.category})
    locations = sorted({l.location for l in Lead.query.all() if l.location})
    return render_template("leads.html", leads=leads, categories=categories, locations=locations)

@app.route("/leads/add", methods=["GET","POST"])
@login_required
def add_lead():
    if request.method == "POST":
        data = {
            "name": request.form.get("name"),
            "email": request.form.get("email"),
            "phone": request.form.get("phone"),
            "location": request.form.get("location"),
            "category": request.form.get("category"),
            "experience_years": int(request.form.get("experience_years") or 0),
            "budget": int(request.form.get("budget") or 0),
            "source": request.form.get("source") or "manual",
        }
        pipe = _model()
        score = score_one(pipe, data)
        lead = Lead(**data, ai_score=score, converted=False)
        db.session.add(lead); db.session.commit()
        return redirect(url_for("leads_view"))
    return render_template("add_lead.html")

@app.route("/leads/major")
@login_required
def major_leads():
    leads = Lead.query.filter(Lead.ai_score >= MAJOR_THRESHOLD).order_by(Lead.ai_score.desc()).all()
    return render_template("major_leads.html", leads=leads, threshold=int(MAJOR_THRESHOLD*100))

@app.route("/leads/low")
@login_required
def low_leads():
    leads = Lead.query.filter(Lead.ai_score < LOW_THRESHOLD).order_by(Lead.ai_score.asc()).all()
    return render_template("low_leads.html", leads=leads, threshold=int(LOW_THRESHOLD*100))

@app.route("/sync/fake")
@login_required
def sync_fake():
    new = 25
    leads = fetch_facebook_leads(n=new)
    pipe = _model()
    for L in leads:
        L["ai_score"] = score_one(pipe, L)
        db.session.add(Lead(**L))
    db.session.commit()
    flash(f"Imported {new} simulated Facebook leads.")
    return redirect(url_for("leads_view"))

@app.route("/train")
@login_required
def train():
    # Train a quick model from current leads
    leads = Lead.query.all()
    if not leads:
        flash("No leads to train on yet. Import some first.")
        return redirect(url_for("dashboard"))
    import pandas as pd
    df = pd.DataFrame([{
        "experience_years": l.experience_years,
        "budget": l.budget,
        "location": l.location,
        "category": l.category,
        "source": l.source,
        "ai_score": l.ai_score,
        "converted": l.converted
    } for l in leads])
    pipe = train_and_save(df, MODEL_PATH)
    if pipe is None:
        flash("Training failed.")
    else:
        flash("Model trained and saved.")
    return redirect(url_for("dashboard"))

@app.route("/profile")
@login_required
def profile():
    # very simple static profile for demo
    return render_template("profile.html", user=session.get("user","admin"),
                           major_threshold=int(MAJOR_THRESHOLD*100),
                           low_threshold=int(LOW_THRESHOLD*100))

if __name__ == "__main__":
    app.run(debug=True)
