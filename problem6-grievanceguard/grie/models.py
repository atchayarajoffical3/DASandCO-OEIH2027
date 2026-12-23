"""Model training, selection, calibration and local explanations."""
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42


class RiskModel:
    """Logistic regression vs LightGBM, chosen on validation PR-AUC, isotonic-calibrated."""

    def __init__(self, cat, num):
        self.cat, self.num = cat, num

    def _x(self, frame):
        x = frame[self.cat + self.num].copy()
        for c in self.cat:
            x[c] = pd.Categorical(x[c], categories=self.levels[c])
        return x

    def fit(self, train, ytr, val, yva):
        self.levels = {c: sorted(train[c].unique()) for c in self.cat}
        logit = make_pipeline(
            ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), self.cat),
                               ("n", StandardScaler(), self.num)]),
            LogisticRegression(max_iter=2000, random_state=SEED))
        logit.fit(train[self.cat + self.num], ytr)
        gbm = lgb.LGBMClassifier(n_estimators=600, learning_rate=0.03, num_leaves=31,
                                 min_child_samples=80, subsample=0.8, subsample_freq=1,
                                 colsample_bytree=0.8, reg_lambda=2.0, random_state=SEED,
                                 deterministic=True, force_row_wise=True, verbose=-1)
        gbm.fit(self._x(train), ytr, eval_set=[(self._x(val), yva)], eval_metric="average_precision",
                callbacks=[lgb.early_stopping(50, verbose=False)])
        self.logit, self.gbm = logit, gbm
        self.val_scores = {
            "logistic_regression": float(average_precision_score(yva, logit.predict_proba(val[self.cat + self.num])[:, 1])),
            "lightgbm": float(average_precision_score(yva, gbm.predict_proba(self._x(val))[:, 1]))}
        self.chosen = max(self.val_scores, key=self.val_scores.get)
        self.iso = IsotonicRegression(out_of_bounds="clip").fit(self.raw(val), yva)
        return self

    def raw(self, frame, which=None):
        if (which or self.chosen) == "lightgbm":
            return self.gbm.predict_proba(self._x(frame))[:, 1]
        return self.logit.predict_proba(frame[self.cat + self.num])[:, 1]

    def predict(self, frame):
        return self.iso.predict(self.raw(frame))

    def contributions(self, frame):
        """Per-feature contributions to the log-odds (TreeSHAP for LightGBM)."""
        names = self.cat + self.num
        if self.chosen == "lightgbm":
            c = self.gbm.booster_.predict(self._x(frame), pred_contrib=True)[:, :-1]
            return pd.DataFrame(c, columns=names)
        pre, clf = self.logit[0], self.logit[1]
        z = pre.transform(frame[names])
        z = z.toarray() if hasattr(z, "toarray") else z
        parts = z * clf.coef_[0]
        cols, i = {}, 0
        for c, levels in zip(self.cat, pre.named_transformers_["c"].categories_):
            cols[c] = parts[:, i:i + len(levels)].sum(1)
            i += len(levels)
        for j, c in enumerate(self.num):
            cols[c] = parts[:, i + j]
        return pd.DataFrame(cols)[names]


REASONS = {
    "category": "category {category} tends to run late", "area": "{area} tends to run late",
    "urban": "urban/rural response target", "target_h": "response target of {target_h:.0f} h",
    "hour": "filed at {hour:.0f}:00", "dow": "day of week filed", "month": "seasonal period",
    "safety": "safety wording in text", "elapsed_frac": "{elapsed_frac:.0%} of the target time already used",
    "hours_left": "{hours_left:.0f} h left to target", "open_area": "{open_area:.0f} complaints open in {area}",
    "open_all": "{open_all:.0f} complaints open overall",
    "arrivals_area_24h": "{arrivals_area_24h:.0f} new complaints in {area} in 24 h",
    "same_cat_unit_7d": "{same_cat_unit_7d:.0f} similar complaints on this unit in 7 days",
    "hist_breach_cat_area": "{hist_breach_cat_area:.0%} recent late rate, this category and area",
    "hist_breach_cat": "{hist_breach_cat:.0%} recent late rate, this category",
}


def reason_codes(model, frame, top=3):
    contrib = model.contributions(frame).to_numpy()
    names = model.cat + model.num
    out = []
    for i, rec in enumerate(frame.to_dict("records")):
        order = np.argsort(-contrib[i])[:top]
        out.append([REASONS.get(names[j], names[j]).format(**rec) for j in order if contrib[i][j] > 0])
    return out
