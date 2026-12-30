import csv
from datetime import date, timedelta

rows = []
for m in range(1, 13):
    rows += [(date(2026, m, 3 + m % 3), f"CB NETFLIX.COM {1000+m}", -95 if m < 10 else -120),
             (date(2026, m, 12), "PRLV SEPA SPOTIFY AB", -49.99),
             (date(2026, m, 1), "FITNESS PARK KENITRA", -250),
             (date(2026, m, (m * 7) % 27 + 1), "CARTE SUPERMARCHE", -(80 + m * 67 % 400))]
rows += [(date(2025, 3, 15), "ADOBE ANNUEL", -700), (date(2026, 3, 15), "ADOBE ANNUEL", -700),
         (date(2026, 6, 20), "ACHAT LIBRAIRIE", -180)]
with open("releve_exemple.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["date", "libelle", "montant"])
    w.writerows(sorted(rows))
