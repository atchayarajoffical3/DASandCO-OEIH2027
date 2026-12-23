"""Optional complaint classification and routing (used only if text / office fields exist)."""
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline


def train_text(df, val_start, test_start):
    out = {"classifier": None, "routing": None, "metrics": {}}
    train, test = df[df.created_at < val_start], df[df.created_at >= test_start]
    if df.text.notna().any():
        clf = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                            LogisticRegression(max_iter=2000, class_weight="balanced"))
        tr, te = train.dropna(subset=["text"]), test.dropna(subset=["text"])
        clf.fit(tr.text, tr.category)
        out["classifier"] = clf
        out["metrics"]["category_macro_f1"] = float(f1_score(te.category, clf.predict(te.text), average="macro"))
    if df.office.notna().any():
        table = train.dropna(subset=["office"]).groupby("category").office.agg(lambda s: s.mode().iat[0])
        out["routing"] = table.to_dict()
        te = test.dropna(subset=["office"])
        out["metrics"]["routing_accuracy"] = float((te.category.map(table) == te.office).mean())
    return out


def suggest(bundle_text, complaint_text):
    """Return (category, confidence, office). Low confidence should go to a person."""
    clf = bundle_text.get("classifier")
    if clf is None or not complaint_text.strip():
        return None, 0.0, None
    p = clf.predict_proba([complaint_text])[0]
    cat = clf.classes_[p.argmax()]
    return cat, float(p.max()), (bundle_text.get("routing") or {}).get(cat)
