"""Entrena, evalúa y registra los componentes de ML del Asistente Cognitivo NexaBank.

1. Clasificador del motivo de contacto (TF-IDF + Regresión Logística):
   - selección de C con validación cruzada agrupada (StratifiedGroupKFold) sobre entrenamiento,
   - umbral de confianza elegido con predicciones out-of-fold (sin tocar test),
   - evaluación final sobre el conjunto de prueba independiente y línea base.
2. Recuperador RAG (TF-IDF + coseno): Recall@1, Recall@3 y MRR (desarrollo y holdout).
3. Registro del experimento en MLflow: parámetros, métricas, versión de datos, commit de Git y artefactos.

Todos los parámetros viven en configs/params.yaml (versionado). Uso, desde la raíz del repo:
    python training/train.py                                  # escribe en model/artifacts (campeón)
    python training/train.py --out build/candidate            # candidato para el quality gate (CI)
    python training/train.py --no-mlflow                      # sin registro de experimento
Variables: MLFLOW_TRACKING_URI (por defecto sqlite:///mlruns/mlflow.db), ACN_RUN_NAME, ACN_RUN_NOTE.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import sklearn
import yaml
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict, cross_validate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "training"))

from data_manifest import build_manifest  # noqa: E402

from app.services.classifier import SENSITIVE_INTENTS, build_pipeline  # noqa: E402
from app.services.retriever import KnowledgeBaseRetriever, load_articles  # noqa: E402

DEFAULT_PARAMS = ROOT / "configs" / "params.yaml"
DEFAULT_OUT = ROOT / "model" / "artifacts"


def load_params(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def git_sha() -> str:
    if os.getenv("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"]
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "desconocido"


def read_csv(path: Path) -> tuple[list[str], list[str], list[str]]:
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [r["text"] for r in rows], [r["label"] for r in rows], [r["core_id"] for r in rows]


def evaluate_retriever(retriever: KnowledgeBaseRetriever, eval_path: Path, classifier=None) -> dict:
    queries = json.loads(eval_path.read_text(encoding="utf-8"))["queries"]
    hits1 = hits3 = 0
    rr = []
    for q in queries:
        hint = classifier.predict([q["query"]])[0] if classifier is not None else None
        ids = [r.article.id for r in retriever.search(q["query"], top_k=len(retriever.articles), category_hint=hint)]
        rank = ids.index(q["expected"]) + 1 if q["expected"] in ids else None
        hits1 += rank == 1
        hits3 += rank is not None and rank <= 3
        rr.append(1 / rank if rank else 0.0)
    n = len(queries)
    return {"n_queries": n, "recall_at_1": round(hits1 / n, 4), "recall_at_3": round(hits3 / n, 4), "mrr": round(float(np.mean(rr)), 4)}


def train(params: dict) -> tuple[object, dict, dict, list[str], np.ndarray]:
    seed = params["seed"]
    data = {k: ROOT / v for k, v in params["data"].items()}
    X_train, y_train, groups = read_csv(data["train"])
    X_test, y_test, _ = read_csv(data["test"])
    labels = sorted(set(y_train))

    # 1) Selección de C SOLO con validación cruzada agrupada por frase núcleo (test no se usa aquí).
    cv = StratifiedGroupKFold(n_splits=params["training"]["cv_folds"], shuffle=True, random_state=seed)
    search = []
    sens_true_train = np.isin(y_train, list(SENSITIVE_INTENTS))
    for c in params["training"]["c_grid"]:
        for w in params["training"].get("sensitive_weight_grid", [1.0]):
            res = cross_validate(build_pipeline(seed, C=c, sensitive_weight=w), X_train, y_train, groups=groups, cv=cv,
                                 scoring=["accuracy", "f1_macro"])
            oof_pred = cross_val_predict(build_pipeline(seed, C=c, sensitive_weight=w), X_train, y_train, groups=groups, cv=cv)
            sens_pred = np.isin(oof_pred, list(SENSITIVE_INTENTS))
            search.append({"C": c, "sensitive_weight": w,
                           "accuracy_mean": round(float(res["test_accuracy"].mean()), 4),
                           "accuracy_std": round(float(res["test_accuracy"].std()), 4),
                           "f1_macro_mean": round(float(res["test_f1_macro"].mean()), 4),
                           "f1_macro_std": round(float(res["test_f1_macro"].std()), 4),
                           "oof_sensitive_recall": round(float((sens_pred & sens_true_train).sum() / sens_true_train.sum()), 4)})
    # Regla de selección (solo datos de entrenamiento): F1 macro dentro de la tolerancia del mejor y,
    # entre esas, mayor recall sensible OOF; desempate por F1 macro.
    top_f1 = max(r["f1_macro_mean"] for r in search)
    tol = params["training"].get("f1_tolerance", 0.0)
    eligible = [r for r in search if r["f1_macro_mean"] >= top_f1 - tol]
    best = max(eligible, key=lambda r: (r["oof_sensitive_recall"], r["f1_macro_mean"]))
    sw = best["sensitive_weight"]

    # 1b) Umbral de confianza con predicciones out-of-fold.
    conf_cfg = params["confidence"]
    grid = [round(x, 2) for x in np.arange(conf_cfg["grid_start"], conf_cfg["grid_stop"] + 1e-9, conf_cfg["grid_step"])]
    # (se calcula fold a fold: cross_val_predict codifica las etiquetas como enteros y eso rompe class_weight por nombre)
    oof = np.zeros((len(X_train), len(labels)))
    X_arr, y_arr = np.array(X_train, dtype=object), np.array(y_train)
    for tr_idx, va_idx in cv.split(X_arr, y_arr, groups):
        fold_model = build_pipeline(seed, C=best["C"], sensitive_weight=sw).fit(list(X_arr[tr_idx]), y_arr[tr_idx])
        oof[va_idx] = fold_model.predict_proba(list(X_arr[va_idx]))
    oof_classes = np.array(labels)
    oof_conf, oof_ok = oof.max(axis=1), oof_classes[oof.argmax(axis=1)] == np.array(y_train)
    threshold = next((t for t in grid if oof_ok[oof_conf >= t].mean() >= conf_cfg["target_precision"]), grid[-1])

    # 2) Entrenamiento final y evaluación en el conjunto de prueba independiente.
    model = build_pipeline(seed, C=best["C"], sensitive_weight=sw).fit(X_train, y_train)
    y_pred = model.predict(X_test)
    proba = model.predict_proba(X_test)
    baseline = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)

    sensitive_true = np.array([y in SENSITIVE_INTENTS for y in y_test])
    sensitive_pred = np.array([y in SENSITIVE_INTENTS for y in y_pred])
    report = classification_report(y_test, y_pred, labels=labels, output_dict=True, zero_division=0)
    conf_test = proba.max(axis=1)
    ok_test = y_pred == np.array(y_test)
    confidence_analysis = {
        "threshold_selected_oof": threshold,
        "target_precision": conf_cfg["target_precision"],
        "test_coverage_above_threshold": round(float((conf_test >= threshold).mean()), 4),
        "test_accuracy_above_threshold": round(float(ok_test[conf_test >= threshold].mean()), 4),
        "test_accuracy_below_threshold": round(float(ok_test[conf_test < threshold].mean()), 4) if (conf_test < threshold).any() else None,
    }

    # 3) Recuperador RAG: solo y guiado por la categoría predicha.
    retriever = KnowledgeBaseRetriever(load_articles(data["knowledge_base"]))
    retrieval = {
        "standalone": evaluate_retriever(retriever, data["retrieval_eval"]),
        "with_classifier_hint": evaluate_retriever(retriever, data["retrieval_eval"], classifier=model),
        "holdout_standalone": evaluate_retriever(retriever, data["retrieval_eval_holdout"]),
        "holdout_with_classifier_hint": evaluate_retriever(retriever, data["retrieval_eval_holdout"], classifier=model),
    }

    metrics = {
        "classifier": {
            "cross_validation_train": {"folds": params["training"]["cv_folds"], "strategy": "StratifiedGroupKFold (grupo = frase núcleo)",
                                       "selected_C": best["C"], "selected_sensitive_weight": sw,
                                       **{k: v for k, v in best.items() if k not in ("C", "sensitive_weight")}},
            "hyperparameter_search": search,
            "test": {
                "n": len(y_test),
                "accuracy": round(accuracy_score(y_test, y_pred), 4),
                "f1_macro": round(f1_score(y_test, y_pred, average="macro"), 4),
                "f1_weighted": round(f1_score(y_test, y_pred, average="weighted"), 4),
                "mean_confidence": round(float(proba.max(axis=1).mean()), 4),
                "sensitive_recall": round(float((sensitive_pred & sensitive_true).sum() / sensitive_true.sum()), 4),
                "sensitive_precision": round(float((sensitive_pred & sensitive_true).sum() / max(sensitive_pred.sum(), 1)), 4),
                "escalation_rate": round(float(sensitive_pred.mean()), 4),
            },
            "confidence_analysis": confidence_analysis,
            "baseline_most_frequent_test_accuracy": round(accuracy_score(y_test, baseline.predict(X_test)), 4),
            "per_class": {k: {m: round(v, 4) for m, v in report[k].items()} for k in labels},
        },
        "retriever": retrieval,
    }
    extra = {"best_C": best["C"], "sensitive_weight": sw, "threshold": threshold, "n_train": len(X_train), "n_test": len(X_test)}
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    return model, metrics, extra, labels, cm


def write_artifacts(out: Path, model, metrics: dict, extra: dict, labels: list[str], cm: np.ndarray, params: dict,
                    manifest: dict, sha_commit: str) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    model_path = out / "intent_classifier.joblib"
    joblib.dump(model, model_path, compress=3)
    metadata = {
        "model_name": params["model"]["name"],
        "model_version": params["model"]["version"],
        "algorithm": f"FeatureUnion(TF-IDF palabras 1-2 + TF-IDF caracteres 3-5) -> LogisticRegression(C={extra['best_C']}, "
                     f"{'balanced' if extra['sensitive_weight'] == 1.0 else 'peso sensible x' + str(extra['sensitive_weight'])})",
        "classes": list(model.classes_),
        "sensitive_intents": sorted(SENSITIVE_INTENTS),
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "train_size": extra["n_train"],
        "test_size": extra["n_test"],
        "seed": params["seed"],
        "sklearn_version": sklearn.__version__,
        "python_version": platform.python_version(),
        "classifier_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
        "confidence_threshold": extra["threshold"],
        "data_version": manifest["data_version"],
        "git_commit": sha_commit,
        "data_note": "Datos sintéticos generados por training/generate_dataset.py (NexaBank es ficticia).",
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "model_metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    with (out / "confusion_matrix.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["real\\predicho", *labels])
        writer.writerows([[lab, *row] for lab, row in zip(labels, cm.tolist(), strict=True)])
    return metadata


def log_to_mlflow(params: dict, metrics: dict, metadata: dict, manifest: dict, out: Path, params_path: Path) -> str | None:
    try:
        import mlflow
    except ImportError:
        print("MLflow no instalado: se omite el registro del experimento", file=sys.stderr)
        return None
    (ROOT / "mlruns").mkdir(exist_ok=True)
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", f"sqlite:///{ROOT / 'mlruns' / 'mlflow.db'}"))
    mlflow.set_experiment(params["model"]["name"])
    clf, ret = metrics["classifier"], metrics["retriever"]
    with mlflow.start_run(run_name=os.getenv("ACN_RUN_NAME", f"v{params['model']['version']}")) as run:
        mlflow.set_tags({
            "git_commit": metadata["git_commit"], "data_version": manifest["data_version"],
            "model_version": params["model"]["version"], "sklearn_version": sklearn.__version__,
            "origen": "github-actions" if os.getenv("GITHUB_ACTIONS") else "local",
            "nota": os.getenv("ACN_RUN_NOTE", ""),
        })
        mlflow.log_params({"seed": params["seed"], "selected_C": clf["cross_validation_train"]["selected_C"],
                           "c_grid": str(params["training"]["c_grid"]), "cv_folds": params["training"]["cv_folds"],
                           "selected_sensitive_weight": clf["cross_validation_train"].get("selected_sensitive_weight", 1.0),
                           "sensitive_weight_grid": str(params["training"].get("sensitive_weight_grid", [1.0])),
                           "confidence_threshold": metadata["confidence_threshold"],
                           "target_precision": params["confidence"]["target_precision"],
                           "train_size": metadata["train_size"], "test_size": metadata["test_size"]})
        flat = {f"test_{k}": v for k, v in clf["test"].items() if k != "n"}
        flat.update({"cv_f1_macro_mean": clf["cross_validation_train"]["f1_macro_mean"],
                     "cv_oof_sensitive_recall": clf["cross_validation_train"].get("oof_sensitive_recall", 0.0),
                     "baseline_accuracy": clf["baseline_most_frequent_test_accuracy"],
                     "retriever_recall_at_3": ret["with_classifier_hint"]["recall_at_3"],
                     "retriever_holdout_recall_at_3": ret["holdout_with_classifier_hint"]["recall_at_3"],
                     "retriever_holdout_mrr": ret["holdout_with_classifier_hint"]["mrr"]})
        flat.update({f"f1_{k}": v["f1-score"] for k, v in clf["per_class"].items()})
        mlflow.log_metrics(flat)
        mlflow.log_artifacts(str(out), artifact_path="model_artifacts")
        mlflow.log_artifact(str(params_path), artifact_path="config")
        mlflow.log_dict(manifest, "data/DATA_VERSION.json")
        return run.info.run_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Entrenamiento del clasificador ACN")
    parser.add_argument("--params", type=Path, default=DEFAULT_PARAMS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--no-mlflow", action="store_true")
    args = parser.parse_args()

    params = load_params(args.params)
    manifest = build_manifest()
    model, metrics, extra, labels, cm = train(params)
    metadata = write_artifacts(args.out, model, metrics, extra, labels, cm, params, manifest, git_sha())
    run_id = None if args.no_mlflow else log_to_mlflow(params, metrics, metadata, manifest, args.out, args.params)

    print(json.dumps({"model_version": metadata["model_version"], "data_version": manifest["data_version"], "mlflow_run_id": run_id,
                      "cv": metrics["classifier"]["cross_validation_train"], "test": metrics["classifier"]["test"],
                      "confidence": metrics["classifier"]["confidence_analysis"],
                      "baseline": metrics["classifier"]["baseline_most_frequent_test_accuracy"], "retriever": metrics["retriever"]}, indent=2))


if __name__ == "__main__":
    main()
