"""Relevés fictifs annotés à partir de scénarios de paiement."""
from calendar import monthrange
from datetime import date, timedelta
from random import Random

import pandas as pd

from detector import PERIODS, clean, merchant

NON_RECURRENT = "Non récurrent"
TRAIN_STATEMENTS = 72
TEST_STATEMENTS = 24

MERCHANTS = (
    "Aurore", "Boréal", "Cobalt", "Dahlia", "Érable", "Flamant",
    "Grenat", "Hélios", "Ivoire", "Jasmin", "Kiwi", "Lilas",
    "Mistral", "Nacre", "Orchidée", "Quartz", "Santal", "Toundra",
)
MONTH_STEPS = {"Mensuel": 1, "Trimestriel": 3, "Annuel": 12}
NEGATIVE_SCENARIOS = (
    "ponctuel", "ponctuel", "irrégulier", "irrégulier",
    "irrégulier", "groupé", "habitude", "habitude",
)


def billing_dates(first, end, frequency):
    """Échéances hebdomadaires ou échéances du calendrier."""
    dates = []
    current = first
    while current <= end:
        dates.append(current)
        if frequency == "Hebdomadaire":
            current += timedelta(days=7)
        else:
            month_number = current.year * 12 + current.month - 1 + MONTH_STEPS[frequency]
            year, month_index = divmod(month_number, 12)
            month = month_index + 1
            current = date(year, month, min(first.day, monthrange(year, month)[1]))
    return dates


def subscription_payments(rng, start, end, frequency):
    period, tolerance, _ = PERIODS[frequency]
    start_margin = max(0, min(int(period), (end - start).days - int(period) - 3))
    first = start + timedelta(days=rng.randint(0, start_margin))
    dates = billing_dates(first, end, frequency)
    scenario = rng.choices(("stable", "décalé", "sauté", "court"), weights=(43, 23, 20, 14))[0]

    if scenario == "court" or frequency == "Hebdomadaire":
        max_length = min(len(dates), 30 if frequency == "Hebdomadaire" else 6)
        length = rng.randint(2, max_length)
        offset = rng.randint(0, len(dates) - length)
        dates = dates[offset:offset + length]
    elif scenario == "sauté":
        dates = [dates[0], *[day for day in dates[1:-1] if rng.random() > 0.25], dates[-1]]

    jitter = max(1, int(tolerance * (1.5 if scenario == "décalé" else 0.55)))
    base = rng.uniform(25, 1600)
    price_type = rng.choices(("fixe", "hausse", "variable"), weights=(59, 22, 19))[0]
    change_at = rng.randint(1, len(dates) - 1)
    change = rng.uniform(1.08, 1.55)
    payments = []
    for index, day in enumerate(dates):
        posted = min(end, max(start, day + timedelta(days=rng.randint(-jitter, jitter))))
        price = base
        if price_type == "hausse" and index >= change_at:
            price *= change
        elif price_type == "variable":
            price *= rng.uniform(0.58, 1.48)
        payments.append((posted, price))
    return payments


def purchase_payments(rng, start, end, scenario):
    horizon = (end - start).days
    base = rng.uniform(18, 1400)
    fixed_price = False

    if scenario == "habitude":
        frequency = rng.choice(tuple(PERIODS))
        first = start + timedelta(days=rng.randint(0, min(36, horizon // 4)))
        dates = billing_dates(first, end, frequency)
        offset = rng.randrange(len(dates))
        dates = dates[offset:offset + rng.randint(2, 24)]
        # Des achats libres peuvent parfois imiter le rythme d’un abonnement.
        jitter = max(1, round(PERIODS[frequency][1] * rng.uniform(0.45, 2.4)))
        dates = [
            min(end, max(start, day + timedelta(days=rng.randint(-jitter, jitter))))
            for day in dates
        ]
        fixed_price = rng.random() < 0.35
    else:
        if scenario == "ponctuel":
            days = rng.sample(range(horizon + 1), rng.choices((1, 2, 3), (60, 30, 10))[0])
            fixed_price = rng.random() < 0.35
        elif scenario == "groupé":
            center = rng.randint(10, horizon - 35)
            days = rng.sample(range(center, center + 32), rng.randint(3, 12))
        else:
            days = rng.sample(range(horizon + 1), rng.randint(3, 28))
            fixed_price = rng.random() < 0.18
        dates = [start + timedelta(days=day) for day in days]

    return [
        (day, base if fixed_price else base * rng.uniform(0.48, 1.72))
        for day in dates
    ]


def make_statements(count, seed):
    """Chaque élément contient un relevé nettoyé et les vérités par commerçant."""
    rng = Random(seed)
    for _ in range(count):
        start = date(2022, 1, 1) + timedelta(days=rng.randint(0, 900))
        end = start + timedelta(days=rng.randint(405, 815))
        scenarios = [*PERIODS, "Mensuel", *NEGATIVE_SCENARIOS]
        if rng.random() < 0.5:
            scenarios.append(rng.choice(tuple(PERIODS)))
        rng.shuffle(scenarios)
        names = rng.sample(MERCHANTS, len(scenarios))
        rows, truth = [], {}
        for name, scenario in zip(names, scenarios):
            normalized_name = merchant(name)
            if scenario in PERIODS:
                truth[normalized_name] = scenario
                payments = subscription_payments(rng, start, end, scenario)
            else:
                truth[normalized_name] = NON_RECURRENT
                payments = purchase_payments(rng, start, end, scenario)
            for day, amount in payments:
                prefix = rng.choice(("CB", "CARTE", "PAIEMENT", "FACTURE", "PRLV"))
                rows.append((day.isoformat(), f"{prefix} {name} {rng.randrange(1000, 9999)}", -round(amount, 2)))
        data = pd.DataFrame(sorted(rows), columns=["date", "libelle", "montant"])
        yield clean(data), truth
