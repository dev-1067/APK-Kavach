"""Loads the trained permission model and scores an app's permission list."""
from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL = Path(__file__).resolve().parent.parent / "models" / "permission_model.joblib"


class Ensemble:
    """Soft vote of fitted models; predict_proba returns the averaged malware probability."""

    def __init__(self, models, names):
        self.models, self.names = models, names

    def predict_proba(self, X):
        return np.mean([m.predict_proba(X) for m in self.models], axis=0)

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)



@lru_cache(maxsize=1)
def load():
    import joblib
    return joblib.load(MODEL)


def score(permissions):
    """Malware probability (0..1) from the app's requested permissions, plus how many of the
    model's 86 known permissions the app requests (0 means the model has little to go on)."""
    b = load()
    feats = b["features"]
    perms = set(permissions)
    x = np.array([[1.0 if f in perms else 0.0 for f in feats]], dtype=np.float32)
    return float(b["model"].predict_proba(x)[0, 1]), int(x.sum())
