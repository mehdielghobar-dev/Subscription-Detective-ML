import argparse
import os
import webbrowser
from collections import defaultdict
from pathlib import Path
from threading import Timer

import pandas as pd
from flask import Flask, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from benchmark_data import TRAIN_STATEMENTS, TEST_STATEMENTS
from detector import clean
from ml_detector import METHODS, detect_all, get_experiment

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
DEMO_FILES = {
    "classique": Path(__file__).with_name("releve_1_classique.csv"),
    "comparaison": Path(__file__).with_name("releve_5_comparaison.csv"),
}


def save(tx, subs):
    """Stockage local facultatif des transactions et des détections par règles."""
    uri = os.getenv("MONGO_URI")
    if not uri:
        return
    from pymongo import MongoClient

    with MongoClient(uri, serverSelectionTimeoutMS=3000) as client:
        db = client.subscription_detective
        for collection, rows in (
            (db.transactions, tx[["date", "merchant", "amount"]].to_dict("records")),
            (db.subscriptions, subs),
        ):
            collection.delete_many({})
            if rows:
                collection.insert_many(rows)


def read_statement():
    demo = request.form.get("demo")
    if demo in DEMO_FILES:
        source = DEMO_FILES[demo]
        filename = source.name
    else:
        upload = request.files.get("file")
        if upload is None or not upload.filename:
            raise ValueError("Choisissez un relevé CSV ou Excel.")
        source, filename = upload, upload.filename

    name = filename.lower()
    if name.endswith(".csv"):
        data = pd.read_csv(source, sep=None, engine="python", dtype=str, encoding="utf-8-sig")
    elif name.endswith(".xlsx"):
        data = pd.read_excel(source)
    else:
        raise ValueError("Choisissez un fichier .csv ou .xlsx.")
    return clean(data), filename


def dashboard(subscriptions):
    months = defaultdict(float)
    for item in subscriptions:
        for month, amount in item["history"]:
            months[month] += amount
    active = [item for item in subscriptions if item["active"]]
    return {
        "subscriptions": subscriptions,
        "monthly": sum(item["monthly"] for item in active),
        "shares": [(item["name"], item["monthly"]) for item in active],
        "months": sorted(months.items()),
    }


def differences(results):
    by_method = {
        key: {item["name"]: item["frequency"] for item in items}
        for key, items in results.items()
    }
    names = sorted({name for decisions in by_method.values() for name in decisions})
    rows = []
    for name in names:
        decisions = {key: values.get(name, "—") for key, values in by_method.items()}
        if len(set(decisions.values())) > 1:
            rows.append((name, decisions))
    return rows


@app.template_filter("argent")
def money(value):
    return f"{value:,.2f}".replace(",", "\u202f").replace(".", ",")


@app.template_filter("taux")
def rate(value):
    return f"{100 * value:.1f} %".replace(".", ",")


@app.route("/", methods=["GET", "POST"])
def index():
    experiment = get_experiment()
    context = {
        "methods": METHODS,
        "benchmark": experiment.benchmark,
        "train_statements": TRAIN_STATEMENTS,
        "test_statements": TEST_STATEMENTS,
        "test_groups": experiment.test_groups,
        "positives": experiment.positives,
    }
    if request.method == "POST":
        try:
            transactions, filename = read_statement()
            result = detect_all(transactions, experiment.models)
            dashboards = {key: dashboard(items) for key, items in result.items()}
            context.update(
                filename=filename,
                count=len(transactions),
                dashboards=dashboards,
                differences=differences(result),
                chart_data={
                    key: {"shares": data["shares"], "months": data["months"]}
                    for key, data in dashboards.items()
                },
            )
            if os.getenv("MONGO_URI"):
                from pymongo.errors import PyMongoError

                try:
                    save(transactions, result["regles"])
                except PyMongoError:
                    app.logger.exception("Connexion ou écriture MongoDB")
                    context["storage_error"] = "Le stockage MongoDB est indisponible."
        except RequestEntityTooLarge:
            context["error"] = "La taille de l’envoi dépasse 2 Mio."
            return render_template("index.html", **context), 413
        except (UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
            context["error"] = "Le fichier CSV est vide ou illisible. Vérifiez son encodage UTF-8 et ses colonnes."
        except ValueError as error:
            context["error"] = str(error)
        except Exception:
            app.logger.exception("Import du relevé")
            context["error"] = "Traitement impossible. Vérifiez le format et le contenu du relevé."
    return render_template("index.html", **context)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lancer Subscription Detective en local.")
    parser.add_argument("--open-browser", action="store_true", help="Ouvrir le tableau de bord.")
    arguments = parser.parse_args()
    print("Entraînement des deux modèles et évaluation sur les relevés fictifs…", flush=True)
    get_experiment()
    if arguments.open_browser:
        Timer(1.0, webbrowser.open, args=("http://127.0.0.1:5000",)).start()
    app.run(host="127.0.0.1", port=5000)
