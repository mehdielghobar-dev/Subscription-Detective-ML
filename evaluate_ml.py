from benchmark_data import TRAIN_STATEMENTS, TEST_STATEMENTS
from ml_detector import get_experiment


if __name__ == "__main__":
    experiment = get_experiment()
    print(f"Entraînement : {TRAIN_STATEMENTS} relevés fictifs, "
          f"{experiment.train_examples} séries utilisables sur {experiment.train_groups} groupes.")
    print(f"Test : {TEST_STATEMENTS} relevés fictifs distincts ({experiment.test_groups} groupes, "
          f"dont {experiment.positives} abonnements).")
    print()
    print(f"{'Méthode':25s} {'Précision':>9s} {'Rappel':>8s} {'F1':>8s} {'FP':>5s} {'FN':>5s} {'Cadence':>8s}")
    for row in experiment.benchmark:
        print(
            f"{row['method']:25s} {row['precision']:9.1%} {row['recall']:8.1%} {row['f1']:8.1%}"
            f" {row['fp']:5d} {row['fn']:5d} {row['frequency_recall']:8.1%}"
        )
    print("\nCadence : part des vrais abonnements détectés avec la bonne fréquence.")
