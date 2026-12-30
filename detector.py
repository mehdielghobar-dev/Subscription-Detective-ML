import re, unicodedata
from difflib import SequenceMatcher
from functools import lru_cache
import pandas as pd

COLS = {"date": ("date", "date operation", "date opération"),
        "label": ("libelle", "libellé", "description", "label", "commercant", "commerçant"),
        "amount": ("montant", "amount", "debit", "débit")}
ALIASES = {"NETFLIX": "Netflix", "SPOTIFY": "Spotify", "APPLE": "Apple", "GOOGLE": "Google",
           "AMAZON PRIME": "Amazon Prime", "ADOBE": "Adobe", "CANVA": "Canva", "FITNESS": "Salle de sport"}
NOISE = r"\b(PRLV|PRELEVEMENT|SEPA|CB|CARTE|PAIEMENT|ACHAT|FACTURE|COM|WWW|REF|MA|MAD)\b"
# nom: (jours, tolérance, occurrences minimales)
PERIODS = {"Hebdomadaire": (7, 2, 4), "Mensuel": (30.44, 5, 3),
           "Trimestriel": (91, 10, 3), "Annuel": (365, 20, 2)}

def to_date(v):
    s = str(v).strip()
    return pd.to_datetime(s, errors="coerce", dayfirst=not re.match(r"\d{4}-", s))

def to_amount(v):
    s = re.sub(r"[^\d,.\-]", "", str(v))
    if s.rfind(",") > s.rfind("."):
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None

def merchant(label):
    s = unicodedata.normalize("NFKD", str(label).upper()).encode("ascii", "ignore").decode()
    for key, name in ALIASES.items():
        if key in s:
            return name
    s = re.sub(r"\S*\d\S*|[^A-Z ]", " ", s)
    return " ".join(re.sub(NOISE, " ", s).split()).title() or "Inconnu"

def clean(df):
    df.columns = [str(c).strip().lower() for c in df.columns]
    found = {k: next((c for c in names if c in df.columns), None) for k, names in COLS.items()}
    if not all(found.values()):
        raise ValueError("Colonnes attendues : date, libelle, montant.")
    d = pd.DataFrame({"date": df[found["date"]].map(to_date), "label": df[found["label"]],
                      "amount": df[found["amount"]].map(to_amount)}).dropna().drop_duplicates()
    if (d.amount < 0).any():          # relevé signé : on garde les débits
        d = d[d.amount < 0]
    if d.empty:
        raise ValueError("Aucune dépense exploitable dans ce fichier.")
    d["amount"] = d.amount.abs()
    names = []                        # rapproche les libellés presque identiques
    @lru_cache(maxsize=None)
    def canon(n):
        match = next((x for x in names if SequenceMatcher(None, x, n).ratio() > .85), None)
        if not match:
            names.append(n)
        return match or n
    d["merchant"] = d.label.map(merchant).map(canon)
    return d.sort_values("date")

def describe_subscription(name, group, frequency, end_date, score):
    """Même projection et mêmes alertes pour les règles et les deux modèles."""
    days = PERIODS[frequency][0]
    previous, last = (float(amount) for amount in group.amount.iloc[-2:])
    last_date, first_date = group.date.iloc[-1], group.date.iloc[0]
    active = (end_date - last_date).days <= days * 1.5
    alerts = []
    price_changed = abs(last / previous - 1) > 0.05 if previous else last > 0
    if price_changed:
        alerts.append(f"Montant modifié : {previous:.2f} → {last:.2f} DH")
    if not active:
        alerts.append("Aucun paiement récent : arrêté ?")
    elif (end_date - first_date).days > 180:
        alerts.append("Ancien abonnement : l’utilisez-vous encore ?")
    monthly = last * 30.44 / days
    return {
        "name": name,
        "amount": round(last, 2),
        "frequency": frequency,
        "active": bool(active),
        "last": last_date.strftime("%d/%m/%Y"),
        "monthly": round(monthly, 2),
        "yearly": round(monthly * 12, 2),
        "score": int(score),
        "alerts": alerts,
        "history": [(day.strftime("%Y-%m"), float(a)) for day, a in zip(group.date, group.amount)],
    }


def detect(d):
    today, subs = d.date.max(), []    # référence : fin du relevé
    for name, g in d.groupby("merchant"):
        gaps = g.date.diff().dt.days.dropna()
        if gaps.empty:
            continue
        for freq, (days, tol, minimum) in PERIODS.items():
            regular = ((gaps - days).abs() <= tol).mean()
            stable = ((g.amount / g.amount.median() - 1).abs() <= .25).mean()
            if len(g) < minimum or abs(gaps.median() - days) > tol or regular < .7 or stable < .7:
                continue
            score = round(100 * (regular + stable) / 2)
            subs.append(describe_subscription(name, g, freq, today, score))
            break
    return sorted(subs, key=lambda s: -s["monthly"])
