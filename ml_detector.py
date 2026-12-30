"""Deux classifieurs supervisés et leur comparaison aux règles existantes."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from benchmark_data import make_statements, NON_RECURRENT, TRAIN_STATEMENTS, TEST_STATEMENTS
from detector import describe_subscription, detect, PERIODS

METHODS = {
    "regles": "Règles d’origine",
    "logistique": "Régression logistique",
    "arbre": "Arbre de décision",
}


@dataclass
class Experiment:
    models: dict
    benchmark: list
    train_groups: int
    train_examples: int
    test_groups: int
    positives: int


def features(group):
    gaps = group.date.diff().dt.days.dropna().to_numpy(dtype=float)
    if not (gaps > 0).any():
        return None

    amounts = group.amount.to_numpy(dtype=float)
    median_amount = np.median(amounts)
    scale = max(median_amount, 0.01)
    amount_spread = (np.percentile(amounts, 90) - np.percentile(amounts, 10)) / scale
    gap_median = np.median(gaps)
    gap_spread = np.median(np.abs(gaps - gap_median)) / max(gap_median, 1)
    values = {
        "paiements": len(group),
        "ecart_median_jours": gap_median,
        "dispersion_ecarts": gap_spread,
        "dispersion_montants": amount_spread,
        "part_montants_stables": np.mean(np.abs(amounts - median_amount) <= 0.25 * scale),
        "part_montants_presque_identiques": np.mean(np.abs(amounts - median_amount) <= 0.03 * scale),
    }
    for frequency, (days, tolerance, _) in PERIODS.items():
        values[f"regularite_{frequency}"] = np.mean(np.abs(gaps - days) <= tolerance)
        values[f"distance_{frequency}"] = abs(gap_median - days) / max(gap_median, days)
    return values


def features_by_merchant(groups):
    rows = {}
    for name, group in groups.items():
        values = features(group)
        if values is not None:
            rows[name] = values
    return pd.DataFrame.from_dict(rows, orient="index")


def predict_classes(model, inputs):
    if inputs.empty:
        return {}
    probabilities = model.predict_proba(inputs)
    choices = probabilities.argmax(axis=1)
    return {
        name: (str(model.classes_[choice]), float(row[choice]))
        for name, choice, row in zip(inputs.index, choices, probabilities)
    }


def detect_all(transactions, models):
    """Tous les résultats sont calculés sur le même relevé déjà nettoyé."""
    groups = dict(tuple(transactions.groupby("merchant", sort=False)))
    inputs = features_by_merchant(groups)
    end = transactions.date.max()
    result = {"regles": detect(transactions)}
    for key, model in models.items():
        predicted = predict_classes(model, inputs)
        result[key] = sorted(
            (
                describe_subscription(name, groups[name], frequency, end, round(probability * 100))
                for name, (frequency, probability) in predicted.items()
                if frequency != NON_RECURRENT
            ),
            key=lambda item: -item["monthly"],
        )
    return result


def benchmark_models(models):
    observed = {
        key: {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "cadence_correcte": 0}
        for key in METHODS
    }
    test_groups = 0
    positives = 0
    for transactions, truth in make_statements(TEST_STATEMENTS, seed=1291):
        predictions = detect_all(transactions, models)
        test_groups += len(truth)
        positives += sum(label != NON_RECURRENT for label in truth.values())
        for key, results in predictions.items():
            predicted = {item["name"]: item["frequency"] for item in results}
            for name, actual in truth.items():
                guess = predicted.get(name, NON_RECURRENT)
                counts = observed[key]
                if actual == NON_RECURRENT:
                    counts["tn" if guess == NON_RECURRENT else "fp"] += 1
                elif guess == NON_RECURRENT:
                    counts["fn"] += 1
                else:
                    counts["tp"] += 1
                    counts["cadence_correcte"] += guess == actual

    rows = []
    for key, counts in observed.items():
        tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
        rows.append({
            "method": METHODS[key],
            **counts,
            "precision": tp / max(tp + fp, 1),
            "recall": tp / max(tp + fn, 1),
            "f1": (2 * tp) / max(2 * tp + fp + fn, 1),
            "frequency_recall": counts["cadence_correcte"] / max(positives, 1),
        })
    return rows, test_groups, positives


@lru_cache(maxsize=1)
def get_experiment():
    train_parts, train_labels = [], []
    train_groups = 0
    for transactions, truth in make_statements(TRAIN_STATEMENTS, seed=327):
        groups = dict(tuple(transactions.groupby("merchant", sort=False)))
        inputs = features_by_merchant(groups)
        train_parts.append(inputs)
        train_labels.extend(truth[name] for name in inputs.index)
        train_groups += len(truth)

    train_inputs = pd.concat(train_parts, ignore_index=True)
    models = {
        "logistique": make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=17),
        ),
        "arbre": DecisionTreeClassifier(
            max_depth=6, min_samples_leaf=10, class_weight="balanced", random_state=17
        ),
    }
    for model in models.values():
        model.fit(train_inputs, train_labels)

    benchmark, test_groups, positives = benchmark_models(models)
    return Experiment(
        models=models,
        benchmark=benchmark,
        train_groups=train_groups,
        train_examples=len(train_labels),
        test_groups=test_groups,
        positives=positives,
    )
