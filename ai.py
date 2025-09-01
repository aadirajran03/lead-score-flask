import joblib, os
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

NUM = ["experience_years","budget"]
CAT = ["location","category","source"]

def _pipe():
    return Pipeline([
        ("prep", ColumnTransformer([
            ("num","passthrough",NUM),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT)
        ])),
        ("clf", LogisticRegression(max_iter=400))
    ])

def train_and_save(df, path):
    if df.empty:
        return None
    for c in CAT: df[c] = df[c].fillna("Unknown")
    for n in NUM: df[n] = df[n].fillna(0)
    if "converted" not in df: df["converted"] = (df["ai_score"]>0.6).astype(int)
    X = df[NUM+CAT]; y = df["converted"].astype(int)
    pipe = _pipe().fit(X,y)
    joblib.dump(pipe, path)
    return pipe

def load(path):
    if os.path.exists(path):
        try: return joblib.load(path)
        except Exception: return None
    return None

def score_one(pipe, lead):
    # heuristic fallback
    if pipe is None:
        exp = float(lead.get("experience_years") or 0)
        budget = float(lead.get("budget") or 0)
        base = 0.2 + min(exp, 10)*0.05 + min(budget, 200000)/400000.0
        cat = (lead.get("category") or "").lower()
        city = (lead.get("location") or "").lower()
        if cat in {"saas","it","software"}: base += 0.1
        if city in {"mumbai","bengaluru","bangalore","pune","delhi"}: base += 0.05
        return max(0.02, min(base, 0.98))
    row = {k:[lead.get(k)] for k in NUM+CAT}
    df = pd.DataFrame(row)
    for c in CAT: df[c] = df[c].fillna("Unknown")
    for n in NUM: df[n] = df[n].fillna(0)
    return float(pipe.predict_proba(df)[:,1][0])
