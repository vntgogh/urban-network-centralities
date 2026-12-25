# CLAUDE.md — Topic 01: Centralities in urban networks

## 1. Contexte du projet
Projet académique basé sur **Crucitti, Latora & Porta (2006)** — *Phys. Rev. E* 73, 036125.
- **Objectif** : implémenter les 4 mesures de centralité (**betweenness**, **closeness**, **straightness**, **information**), les tester sur de nouvelles villes (auto-organisées vs planifiées, hors article) via **OSMnx** en Python, reproduire l'équivalent de la **Figure 2** (valeurs de *straightness* et *closeness* + estimations en pointillés), analyser la cohérence avec l'article, produire un code documenté prêt à l'emploi et rédiger un rapport d'environ **10 pages**.
- **Mode de travail** : simple dossier local (pas de dépôt Git requis).

## 2. Arborescence cible
```text
./
├── CLAUDE.md                       # Ce fichier (source de vérité, à tenir à jour)
├── pyproject.toml                  # Dépendances figées + version Python
├── configs/
│   └── cities_pilot.yaml           # Échantillon pilote (auto-organisées vs planifiées)
├── data/
│   ├── raw_cache/                  # Graphes OSMnx bruts (.graphml) + métadonnées
│   └── processed/                  # Tables parquets/CSV des centralités & stats
├── src/
│   └── centralities/
│       ├── __init__.py
│       ├── osm_loader.py           # Extraction, projection, simplification, cache
│       ├── graph_checks.py         # Composantes connexes, doublons, sens uniques
│       ├── metrics.py              # Betweenness, Closeness, Straightness, Information
│       ├── distributions.py        # Distributions cumulées & estimations en pointillés
│       └── plotting_fig2.py        # Reproduction Figure 2 + exports vectoriels
├── scripts/
│   ├── 01_fetch_pilot.py           # Extraction & audit pilote OSMnx
│   ├── 02_compute_centralities.py  # Calcul des 4 métriques avec cache/checkpoints
│   └── 03_make_figures.py          # Génération Figure 2 & tableaux de synthèse
├── tests/
│   ├── test_osm_loader.py          # Tests hors-réseau sur graphes synthétiques
│   └── test_metrics_sanity.py      # Bornes, symétrie, validation petits graphes
├── outputs/
│   ├── figures/                    # PNG/PDF (Figure 2, cartes de contrôle)
│   └── tables/                     # Résumés numériques pour le rapport
└── report/
    └── draft_10p.md                # Plan & brouillon structuré (~10 pages)
```

## 3. Règles

*(Section reconstituée le 2026-12-22 à partir des consignes des Tickets 1 et 2 ; l'original manquait.)*

**Code**
- Chemins relatifs à la racine du projet uniquement, aucun chemin absolu.
- Code typé, docstrings concises, fonctions de calcul pures.
- Tests hors-réseau et déterministes. `seed: 42` pour toute étape aléatoire.
- Traiter un ticket à la fois, sans déborder de son périmètre, et mettre à jour la section 5 à la fin.
- Journaliser les versions exactes d'`osmnx` et de `networkx` à chaque exécution et dans les métadonnées des résultats.

**Données**
- Villes hors Crucitti et al. (2006), avec les mêmes paramètres d'extraction pour toutes.
- Ne pas modifier `data/raw_cache/` : ces graphes viennent du miroir `overpass.private.coffee`, téléchargés le 2026-12-22 (heure locale), avec des données OSM observées au 2026-07-24. Un nouveau téléchargement pourrait donner d'autres graphes.

**Méthode (décisions figées)**
- Graphe de travail : non orienté, réduit à la plus grande composante connexe, avec `length` en mètres. Journaliser le pourcentage de nœuds conservés.
- Arêtes multiples : conserver la plus courte entre deux nœuds.
- Toute convention que l'article ne tranche pas est signalée dans la docstring et par `# TODO(paper-check): ...`, jamais masquée.
- Tout écart connu à Crucitti et al. (2006) (données, taille des extraits, définitions, figure) est signalé dans la section 5 et devra l'être dans le rapport.

## 4. Commandes

Depuis la racine du projet :

```bash
pip install -e ".[dev]"              # installation (Python >= 3.12)
pytest -q                            # tests hors-réseau
python scripts/01_fetch_pilot.py     # extraction (ou lecture du cache) + audit
python scripts/01_fetch_pilot.py --overpass-url https://overpass.private.coffee/api   # via un miroir
python scripts/02_compute_centralities.py                  # 4 centralités, ~40 s
python scripts/02_compute_centralities.py --max-nodes 50   # essai rapide, fichiers suffixés _max50
python scripts/03_make_figures.py                          # Figure 2 + diagnostics d'ajustement
```

## 5. Journal d'avancement

- [x] **Ticket 1 — Setup + extraction/audit pilote OSMnx** (2026-12-22)

**Fichiers créés**
- `pyproject.toml`, `configs/cities_pilot.yaml`
- `src/centralities/__init__.py`, `src/centralities/osm_loader.py`, `src/centralities/graph_checks.py`
- `scripts/01_fetch_pilot.py`, `tests/test_osm_loader.py`
- Générés : `outputs/tables/pilot_audit.csv`, 4 `.graphml` + 4 `.json` de métadonnées dans `data/raw_cache/`

**Audit** (osmnx 2.2.0, networkx 3.7 ; `drive`, `dist_m: 1000`, soit une fenêtre de 2 km x 2 km)

| Ville | Type | Nœuds | Arêtes orientées | Composantes faibles | Part de la plus grande | Boucles | Degré moyen (entrant + sortant) |
|---|---|---|---|---|---|---|---|
| Toledo | auto-organisée | 478 | 872 | 9 | 0.946 | 1 | 3.65 |
| Siena | auto-organisée | 416 | 734 | 3 | 0.993 | 0 | 3.53 |
| La Plata | planifiée | 452 | 822 | 1 | 1.000 | 0 | 3.64 |
| Chandigarh | planifiée | 520 | 1110 | 8 | 0.958 | 2 | 4.27 |

**Points d'attention pour la suite**
- **Sens uniques** : la plus grande composante *fortement* connexe ne couvre que 50 % des nœuds à Siena (La Plata 96 %, Toledo 91 %, Chandigarh 90 %). **Tranché (Ticket 2)** : graphe non orienté.
- **Degré moyen** : `mean_degree` compte deux fois les rues à double sens, donc il dépend des sens uniques. En non orienté : La Plata 3.63, Chandigarh 2.74, Siena 2.62, Toledo 2.55.
- **Composantes multiples** : `retain_all: true` les conserve pour l'audit. **Tranché (Ticket 2)** : plus grande composante seulement.
- **Arêtes parallèles** (même origine et même destination) : Chandigarh 9, Siena 4, Toledo 3, La Plata 0.
- **Filtre `drive`** : il exclut les rues piétonnes, ce qui peut appauvrir les centres médiévaux de Toledo et Siena.
- **Effet de bord** : les rues sont coupées aux limites de la fenêtre.
- **Source OSM** : le serveur Overpass principal était saturé ; les 4 villes viennent du miroir `overpass.private.coffee` (option `--overpass-url`), dont les données observées dataient du 2026-07-24. Conserver `data/raw_cache/` pour la reproductibilité.

- [x] **Ticket 2 — `CLAUDE.md` + 4 centralités + tests** (2026-12-22)

**Fichiers créés** : `src/centralities/metrics.py`, `tests/test_metrics_sanity.py`. **Modifiés** : `pyproject.toml` (ajout de `numpy` et `scipy`), `CLAUDE.md` (sections 3 et 4).

**Définitions** : lues dans le préprint arXiv:physics/0504163v2, équations (1) à (5). L'efficacité utilise `d_eucl / d`, et non `1 / d`. Aucun calcul n'est aléatoire.

**Nœuds conservés** (plus grande composante) : La Plata 100 %, Siena 99.3 %, Chandigarh 95.8 %, Toledo 94.6 %.

**Essai sur le cache** (aucun résultat enregistré) : aucune valeur manquante sur les 4 villes, en 18 à 33 s par ville, presque entièrement pour l'information.

**Points d'attention pour la suite**
- **Figure 2** : dans le préprint, elle montre la **betweenness et l'information**, pas la straightness et la closeness (« not shown in figure »). Le sujet demande d'inclure ces deux dernières : prévoir les quatre mesures.
- **Ajustements en pointillés du préprint** : betweenness exponentielle (auto-organisées) ou gaussienne (planifiées) ; information en loi de puissance (auto-organisées) ou exponentielle (planifiées).
- **Taille des extraits** : l'article utilise 1 mile carré (2.6 km²), le pilote 4 km². À harmoniser ou à justifier.
- **Unités** : la closeness est en 1/m et ne se compare pas directement aux valeurs de l'article.
- **Straightness** : `length` est sphérique et `x`/`y` sont en UTM, donc un ratio individuel peut dépasser 1 de quelques millièmes. Les valeurs ne sont pas tronquées.
- **À vérifier dans la version publiée (PRE)** : les `TODO(paper-check)` de `metrics.py`.

- [x] **Ticket 3 — Calcul et export des 4 centralités** (2026-12-22)

**Fichiers créés** : `scripts/02_compute_centralities.py`, `tests/test_compute_script.py`. **Modifiés** : `src/centralities/metrics.py`, `tests/test_metrics_sanity.py`, `CLAUDE.md` (section 3 : ajout des règles sur les versions et sur les écarts à l'article).

**Générés** : `data/processed/<slug>_centralities.csv` (avec `x`, `y` en mètres UTM) et `<slug>_meta.json` pour les 4 villes ; `outputs/tables/centralities_summary.csv`. Tous les calculs sont **complets**.

| Ville | Part GCC | Betweenness moy. | Closeness moy. (1/m) | Straightness moy. (max) | Information moy. (max) |
|---|---|---|---|---|---|
| Toledo | 94.6 % | 0.0377 | 9.07e-4 | 0.667 (0.790) | 0.0100 (0.095) |
| Siena | 99.3 % | 0.0525 | 6.41e-4 | 0.566 (0.725) | 0.0158 (0.421) |
| La Plata | 100 % | 0.0307 | 8.77e-4 | 0.850 (0.907) | 0.0055 (0.013) |
| Chandigarh | 95.8 % | 0.0355 | 6.69e-4 | 0.691 (0.791) | 0.0079 (0.072) |

**Conventions**
- `--max-nodes K` ne réduit que l'**information** : K nœuds tirés au hasard avec `seed: 42` (et non plus les K premiers). Les trois autres mesures couvrent toujours tous les nœuds. Statut `complete` ou `truncated` dans les métadonnées et le tableau.
- Les sorties d'un essai portent le suffixe `_max<K>`, pour ne jamais écraser les résultats complets.
- L'écart-type est celui de la population (`ddof=0`).
- Le script lit `data/raw_cache/` sans y écrire ni télécharger ; si un graphe manque, il s'arrête.

**Points d'attention pour la suite**
- **Siena, information** : trois nœuds dépassent 0.41, le suivant est à 0.18. Ces trois points de passage relient deux parties du réseau (environ 260 et 150 nœuds). Ils pèseront sur la queue de la distribution. Vérifier si ce goulot est réel ou dû au filtre `drive` et à la fenêtre de 2 km.
- **Straightness** : aucun nœud ne dépasse 1 (maximum 0.907) ; pour une paire de nœuds, le ratio atteint 1.0027 (`max_straightness_pair_ratio`), sans troncature.
- **Encore à trancher avant la Figure 2** : mesures à tracer et taille des extraits (voir Ticket 2).

- [x] **Ticket 4 — Figure 2 et diagnostics d'ajustement** (2026-12-22)

**Fichiers créés** : `src/centralities/distributions.py`, `src/centralities/plotting_fig2.py`, `scripts/03_make_figures.py`, `tests/test_distributions.py`. **Modifié** : `pyproject.toml` (ajout de `matplotlib`).

**Générés** : `outputs/figures/fig2_centralities.png` (300 dpi) et `.pdf`, `outputs/tables/fig2_fit_diagnostics.csv`.

**Conventions**
- P(C) = part des nœuds de centralité **supérieure ou égale** à C, comme dans l'article.
- Betweenness et information : formes de l'article, ajustées par moindres carrés sur log10 P(C) avec amplitude libre. L'autre forme est aussi ajustée, pour comparaison (`drawn = False` dans le CSV).
- Information : ajustement à partir de la médiane (borne de queue). Les autres mesures utilisent tous les nœuds.
- Closeness et straightness : loi normale (moyenne et écart-type). C'est **notre choix**, l'article ne donne pas de forme.
- Avertissements : `small_sample` si n < 500 (**les 4 villes**) ; `extremes_dominate` si retirer les 3 plus grands nœuds changerait le paramètre de plus de 10 %. Ce retrait n'est qu'un test : aucun nœud n'est supprimé des courbes ni des ajustements.

**R² des deux formes** (en gras : la forme de l'article, tracée)

| Ville | Betweenness exponentielle | Betweenness gaussienne | Information loi de puissance | Information exponentielle |
|---|---|---|---|---|
| Toledo | **0.974** | 0.692 | **0.985** (gamma = 1.98) | 0.873 |
| Siena | **0.941** | 0.709 | **0.993** (gamma = 1.22) | 0.596 |
| La Plata | 0.957 | **0.742** | 0.949 (gamma = 4.37) | **0.921** |
| Chandigarh | 0.977 | **0.806** | 0.988 (gamma = 1.67) | **0.863** |

**Cohérence avec l'article**
- **Villes auto-organisées : compatibles.** Betweenness exponentielle et information à queue large.
- **Betweenness des villes planifiées : écart.** L'exponentielle décrit mieux La Plata et Chandigarh que la gaussienne de l'article.
- **Information à Chandigarh : écart.** La queue est large, comme celle d'une ville auto-organisée. À La Plata, elle est courte et les deux formes se valent presque.

**Cas de Siena**
- Les 3 nœuds de passage (information > 0.41) sont conservés et annotés sur la figure. Sans eux, gamma passerait de 1.22 à 1.40 (+15 %).
- L'exposant du maximum de vraisemblance, moins sensible à la queue, vaut 1.18. À Toledo, il vaut 1.55 contre 1.98 : l'exposant dépend de la méthode.

**Points d'attention pour la suite**
- Un R² élevé sur une distribution cumulée ne prouve pas une loi de puissance. Avec 2 villes par type et n < 500, parler de « compatible avec », pas de « démontré ».
- Le préprint se contredit sur les panneaux (d) et (e) de sa Figure 2 : texte et légende les intervertissent. Les formes, elles, concordent.
- Méthode et plage d'ajustement de l'article inconnues : voir les `TODO(paper-check)` de `distributions.py`.
- L'emprise reste de 4 km², contre 2.6 km² dans l'article (signalé sur la figure). Passer à `dist_m: 805` imposerait de tout recalculer.

- [x] **Ticket 5 — Brouillon du rapport** (2026-12-22)

**Fichier créé** : `report/draft_10p.md`, brouillon complet (environ 4 400 mots hors tableaux, équations, légendes et références ; 6 tableaux, 1 figure). Aucun autre fichier modifié en dehors de `CLAUDE.md`.

**Fidélité aux données** : les tableaux 1 à 5 ont été générés depuis `outputs/tables/` et `data/processed/`, et les valeurs du texte contrôlées face à ces sources. Les paramètres d'autres villes (Ahmedabad, Le Caire, Venise, Los Angeles, Richmond) viennent du préprint arXiv.

**Décision** : l'emprise de 4 km² (`dist_m: 1000`) est conservée et présentée comme une limite.

**Thèse défendue** : Toledo et Siena sont compatibles avec l'article ; La Plata et Chandigarh s'en écartent sur la betweenness, Chandigarh aussi sur l'information. Hypothèse proposée : l'information reflète le maillage du réseau plus que le caractère planifié (degré moyen non orienté sur la GCC : La Plata 3.63, Chandigarh 2.77, Siena 2.60, Toledo 2.58).

**À faire avant le rendu**
- Compléter les champs `[À compléter]` (auteur, formation, date) en tête du rapport.
- Lever les `TODO(paper-check)` avec la version publiée, puis adapter les sections 2.5 et 5.
- Relire les hypothèses explicatives (relief de Toledo et Siena, secteurs de Chandigarh) : elles ne sont pas testées par nos données.
- Mettre en page et vérifier la longueur réelle (environ 10 pages visées, non mesurée).

- [x] **Passe de relecture du rapport** (2026-12-22)

`report/draft_10p.md` uniquement : en-tête à compléter et statut « Brouillon prêt pour mise en page » ; références [1], [3], [4] et [5] vérifiées sur Crossref, avec DOI. La référence [3] devient Boeing (2025), l'article que la documentation d'OSMnx demande de citer. Mentions de prudence maintenues (version publiée de l'article à vérifier, date du 2026-07-24 indicative). Tableaux et argument central inchangés.

- [x] **Source LaTeX du rapport** (2026-12-22)

**Fichier créé** : `report/report_topic01.tex`, converti depuis `report/draft_10p.md` (texte et tableaux comparés, contenu identique). Compatible `pdflatex` et `xelatex`.

- **Compilation non exécutée localement** : ni Pandoc ni moteur TeX sur la machine. À compiler sur Overleaf ou avec une distribution TeX complète (deux passes pour les renvois), puis vérifier les débordements et le nombre de pages.
- La figure est cherchée dans `../outputs/figures/`, `outputs/figures/`, puis à côté du `.tex`.
- Les numéros de sections, tableaux et citations sont générés par LaTeX. Toute correction ultérieure du texte est à reporter dans les deux fichiers.
