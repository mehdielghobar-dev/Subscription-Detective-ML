# Subscription Detective

Mehdi El Ghobar et Marwa Gharrou  
Projet du module Intelligence artificielle

Cette version analyse le même type de relevé CSV ou Excel que le prototype initial. Après l’import, on peut consulter les résultats de trois méthodes sur le même fichier :

- **Règles d’origine** — seuils fixes pour les dates et les montants.
- **Régression logistique** — apprend à combiner les indices de régularité et de stabilité.
- **Arbre de décision** — apprend des questions simples du type « est-ce que cet indice dépasse un seuil ? ».

## Lancer la démo

Il faut Python 3.10 ou plus récent. Si une version de l’application tourne déjà sur le port 5000, arrêter ce serveur avec **Ctrl+C** dans son Terminal.

**Sur Mac**, ouvrir un Terminal dans le dossier extrait et exécuter :

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py --open-browser
```

Pour les lancements suivants, seule la dernière commande est nécessaire.

**Sur Windows**, extraire le ZIP et double-cliquer sur **LANCER.bat**. Le lanceur crée l’environnement Python local et installe ses dépendances. Cette installation utilise Internet. Les graphiques sont fournis localement et restent utilisables ensuite sans connexion.

Dans le navigateur, ouvrir **http://127.0.0.1:5000**. Cliquer sur **Essayer le relevé classique**, ou choisir `releve_1_classique.csv` puis **Analyser le relevé**. La méthode affichée est sélectionnable sans refaire l’import. **Écarts sur ce relevé** montre les services pour lesquels les méthodes diffèrent.

Sur le relevé classique, la méthode par règles affiche **120 dépenses**, **5 abonnements actifs** et un coût estimé à **804,99 DH par mois**.

Le bouton **Essayer le relevé comparatif** charge `releve_5_comparaison.csv`, un exemple fictif à part. Le scénario comporte des achats libres nommés Santal, ainsi que des abonnements nommés Jasmin (mensuel) et Flamant (annuel). La section **Écarts sur ce relevé** permet de repérer les détections différentes sur ces trois services.

## Ce que les modèles apprennent

Un exemple d’apprentissage correspond à une série de paiements d’un commerçant dans un relevé. Les deux modèles reçoivent les mêmes informations : nombre de paiements, intervalles entre dates, régularité pour chaque fréquence et dispersion des montants. Le nom du commerçant sert à regrouper les lignes, puis seules ces mesures numériques sont transmises aux modèles.

Les modèles apprennent cinq classes : non récurrent, hebdomadaire, mensuel, trimestriel et annuel. Une série sans deux dates distinctes est écartée par les modèles. Le statut actif, l’estimation du budget et les alertes suivent les mêmes calculs après la détection.

## Comparer les performances

Au démarrage, les deux modèles s’entraînent avec scikit-learn sur **72 relevés fictifs annotés**. Les étiquettes viennent du scénario qui a produit les paiements, par exemple un abonnement mensuel avec des prélèvements parfois décalés, ou une série d’achats libres. Le simulateur propose aussi des changements de tarif, des paiements manquants et des achats qu’on peut confondre avec des abonnements.

On évalue les trois méthodes sur **24 autres relevés**, générés séparément avec une graine différente. L’entraînement et l’évaluation utilisent ce corpus synthétique. L’évaluation porte sur la présence d’un abonnement, même si celui-ci est inactif à la fin du relevé. La fréquence exacte est mesurée séparément.

- **Précision** — proportion de bonnes détections parmi les paiements signalés.
- **Rappel** — proportion des abonnements annotés qui sont retrouvés.
- **Score F1** — résumé de la précision et du rappel.

Les scores sont affichés dans **Comparaison des méthodes**. Pour les recalculer dans le Terminal, activer l’environnement ou utiliser son interpréteur :

```bash
.venv/bin/python evaluate_ml.py
```

Sous Windows, utiliser `.venv\Scripts\python.exe evaluate_ml.py`. Les scores décrivent ces scénarios fictifs. Des relevés bancaires annotés seraient nécessaires pour mesurer la performance réelle.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `app.py` | Import, tableaux de bord Flask et stockage facultatif |
| `detector.py` | Nettoyage, détection par règles et calcul des budgets |
| `benchmark_data.py` | Génération des relevés annotés |
| `ml_detector.py` | Création des variables, entraînement et comparaison |
| `evaluate_ml.py` | Résultats du test comparatif dans le Terminal |

## MongoDB facultatif

Pour activer le stockage, lancer l’application avec une adresse MongoDB dans `MONGO_URI`. Le stockage concerne les transactions nettoyées et les détections des règles d’origine. Les deux sorties ML sont disponibles dans le tableau de bord de l’analyse en cours. L’application est conçue pour s’exécuter en local sur le port 5000.

Chart.js 4.4.1 est distribué avec sa licence dans `static/vendor`.
