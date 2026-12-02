"""Trains and tests the permission-based malware model on the UCI NATICUSdroid dataset.

    python -m kavach.train

Honest evaluation:
  * NATICUSdroid has 29,332 rows but only 7,395 distinct permission vectors (many apps request
    exactly the same permissions). A plain random split would put identical rows in train and test.
    We split by *group* (identical vectors stay on one side), so the test set holds only permission
    patterns the model never saw.
  * Model choice and the neural network's epoch count use the validation split only.
    The test split is scored once, at the end.
  * We also report 5-fold cross-validation on the de-duplicated vectors (one row per pattern),
    the strictest view.
"""
import json
import time
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import GroupShuffleSplit, StratifiedKFold, cross_val_score
from sklearn.neural_network import MLPClassifier

from kavach.model import Ensemble

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "data.csv"
OUT = ROOT / "models"
OUT.mkdir(exist_ok=True)
SEED = 42


def metrics(y, p):
    pred = (p >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {"accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred), "recall": recall_score(y, pred),
            "f1": f1_score(y, pred), "roc_auc": roc_auc_score(y, p), "false_positive_rate": fp / (fp + tn),
            "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}, "n": int(len(y))}


def train_mlp(Xtr, ytr, Xva, yva, epochs=40):
    """Trains an MLP one epoch at a time, keeps the epoch with the best validation accuracy."""
    mlp = MLPClassifier(hidden_layer_sizes=(64, 32), alpha=3e-2, learning_rate_init=2e-4, batch_size=512, random_state=SEED)
    classes = np.array([0, 1])
    hist, best, best_state = [], -1, None
    rng = np.random.default_rng(SEED)
    for ep in range(1, epochs + 1):
        idx = rng.permutation(len(Xtr))
        mlp.partial_fit(Xtr[idx], ytr[idx], classes=classes)
        tr_acc = accuracy_score(ytr, mlp.predict(Xtr))
        va_acc = accuracy_score(yva, mlp.predict(Xva))
        hist.append({"epoch": ep, "loss": float(mlp.loss_), "train_acc": tr_acc, "val_acc": va_acc})
        if va_acc > best:
            best, best_state = va_acc, (ep, [w.copy() for w in mlp.coefs_], [b.copy() for b in mlp.intercepts_])
    ep, coefs, inter = best_state
    mlp.coefs_, mlp.intercepts_ = coefs, inter
    return mlp, hist, ep


def main():
    t0 = time.time()
    d = pd.read_csv(RAW)
    feats = [c for c in d.columns if c != "Result"]
    X, y = d[feats].to_numpy(dtype=np.float32), d["Result"].to_numpy()
    key = pd.Series(["".join(map(str, r)) for r in X.astype(int)])
    groups = key.groupby(key).ngroup().to_numpy()

    # 70 / 15 / 15 split by group
    g1 = GroupShuffleSplit(1, test_size=0.15, random_state=SEED)
    trva, te = next(g1.split(X, y, groups))
    g2 = GroupShuffleSplit(1, test_size=0.15 / 0.85, random_state=SEED)
    tr_i, va_i = next(g2.split(X[trva], y[trva], groups[trva]))
    tr, va = trva[tr_i], trva[va_i]
    assert not (set(groups[tr]) & set(groups[te])) and not (set(groups[va]) & set(groups[te]))
    Xtr, ytr, Xva, yva, Xte, yte = X[tr], y[tr], X[va], y[va], X[te], y[te]
    print(f"rows {len(d)}, distinct vectors {len(set(groups))}, train {len(tr)}, val {len(va)}, test {len(te)}")

    cands = {
        "logistic_regression": LogisticRegression(max_iter=3000),
        "random_forest": RandomForestClassifier(n_estimators=500, min_samples_leaf=1, n_jobs=-1, random_state=SEED),
        "gradient_boosting": HistGradientBoostingClassifier(max_iter=500, learning_rate=0.05, random_state=SEED),
    }
    val = {}
    for name, m in cands.items():
        m.fit(Xtr, ytr)
        val[name] = accuracy_score(yva, m.predict(Xva))
        print(f"  {name:20s} val acc {val[name]:.4f}")
    mlp, hist, best_ep = train_mlp(Xtr, ytr, Xva, yva)
    cands["neural_net"] = mlp
    val["neural_net"] = hist[best_ep - 1]["val_acc"]
    print(f"  {'neural_net':20s} val acc {val['neural_net']:.4f} (best epoch {best_ep} of {len(hist)})")
    ens = Ensemble([cands["random_forest"], cands["gradient_boosting"], cands["neural_net"]], ["random_forest", "gradient_boosting", "neural_net"])
    val["ensemble"] = accuracy_score(yva, ens.predict(Xva))
    print(f"  {'ensemble':20s} val acc {val['ensemble']:.4f}")

    chosen = max(val, key=val.get)
    final = ens if chosen == "ensemble" else cands[chosen]
    print("chosen on validation:", chosen)

    # the one and only look at the test split
    test = {name: metrics(yte, (ens if name == "ensemble" else cands[name]).predict_proba(Xte)[:, 1]) for name in list(cands) + ["ensemble"]}
    print("TEST accuracy:", {k: round(v["accuracy"], 4) for k, v in test.items()})

    # strictest view: 5-fold CV on one row per distinct vector (majority label)
    u = pd.DataFrame(X.astype(int), columns=feats).assign(Result=y, key=key).groupby("key").agg(lambda s: s.mode()[0])
    cv = cross_val_score(RandomForestClassifier(n_estimators=500, n_jobs=-1, random_state=SEED), u[feats], u["Result"],
                         cv=StratifiedKFold(5, shuffle=True, random_state=SEED), scoring="accuracy")
    print(f"dedup 5-fold CV (random forest): {cv.mean():.4f} ± {cv.std():.4f}")

    rf = cands["random_forest"]
    imp = sorted(zip(feats, rf.feature_importances_), key=lambda t: -t[1])[:15]

    joblib.dump({"model": final, "features": feats, "chosen": chosen}, OUT / "permission_model.joblib", compress=3)
    out = {
        "dataset": {"name": "NATICUSdroid (Android Permissions) Dataset", "source": "UCI Machine Learning Repository, id 722",
                    "url": "https://archive.ics.uci.edu/dataset/722/naticusdroid+android+permissions+dataset",
                    "rows": int(len(d)), "distinct_vectors": int(len(set(groups))), "features": len(feats),
                    "malware": int(y.sum()), "benign": int(len(y) - y.sum())},
        "split": {"method": "grouped by identical permission vector, 70/15/15", "train": int(len(tr)), "val": int(len(va)), "test": int(len(te)), "seed": SEED},
        "validation_accuracy": val, "chosen": chosen, "test": test,
        "dedup_cv": {"model": "random_forest", "folds": 5, "rows": int(len(u)), "mean": float(cv.mean()), "std": float(cv.std()), "scores": cv.tolist()},
        "mlp_history": hist, "mlp_best_epoch": best_ep, "top_features": [{"feature": f, "importance": float(v)} for f, v in imp],
        "trained_at": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0, 1),
    }
    (OUT / "metrics.json").write_text(json.dumps(out, indent=2))

    # charts
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
    ep = [h["epoch"] for h in hist]
    ax.plot(ep, [h["train_acc"] for h in hist], label="train", color="#1f6f5c")
    ax.plot(ep, [h["val_acc"] for h in hist], label="validation", color="#e08a1e")
    ax.axvline(best_ep, ls="--", color="#999", lw=1)
    ax.set_xlabel("epoch"); ax.set_ylabel("accuracy"); ax.set_title("Neural network training (kept best validation epoch)")
    ax.legend(frameon=False); ax.grid(alpha=.25); fig.tight_layout(); fig.savefig(OUT / "training_curve.png")
    plt.close(fig)
    print("saved models/permission_model.joblib, models/metrics.json")


if __name__ == "__main__":
    main()
