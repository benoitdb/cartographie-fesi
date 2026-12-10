# Cartographie FESI — fonds européens structurels et d'investissement

## Pourquoi

Dashboard d'exploration et de pilotage des opérations conventionnées FEDER /
FSE+ / FTJ sur la programmation 2021-2027

## État actuel

Dashboard Streamlit multipage fonctionnel (Accueil + Vue Régionale + Volet
National + Comparateur), alimenté par un pipeline Python qui transforme le
fichier XLSX source en JSON.

**La programmation 2014-2020 a son espace dédié** (`pages/5_Période_2014-2020.py`,
issue #83) : un écran, un sélecteur de périmètre en barre latérale (ensemble
national / volet national / une région), et non un sélecteur de période sur les
pages 2021-2027. Il n'y a **pas** de comparaison inter-périodes à outiller — les
logiques de programmation ont changé et REACT-EU a déformé la fin de période.
Les libellés de colonnes sont adaptés au chargement par `utils/periodes.py`, **par
source et non par période** depuis l'issue #95 (`RENOMMAGES` indexé sur une clé de
schéma — une période peut avoir plusieurs fichiers aux libellés différents, #68) ;
ce que la période n'a pas y est déclaré dans `CAPACITES` et retiré de l'écran, avec
son explication, et ce qu'une **source** 2014-2020 n'a pas en plus (`CAPACITES_SOURCE`
— trajectoire, rattachement départemental). Les **plafonds de cofinancement de la
période** y sont câblés depuis l'issue #81 (`categories_ue_2014_2020.json`, décision
2014/99), et le **pilotage** depuis l'issue #93 (dotations de l'Accord de partenariat
14-20 et maquettes REACT-EU transcrites). Reste absente la dimension thématique, que
la source ne porte pas (#82).

**Le rattachement départemental est calculé par le pipeline** depuis #232 (ADR 002,
étape 2) : `data-pipeline/departements.py`, appelé par `ingest.py`, écrit les
colonnes `dept` et `dept_source` dans chaque Parquet ; Streamlit et dbt/Metabase
les lisent sans recalculer (`load_data.py` les charge dans `operations`, le
staging dbt les porte sur les deux cibles). Les colonnes d'entrée viennent de `schema_source`
(clés `departement`, `zone`, `cp_beneficiaire`, `nom_benef`). Seul import du
pipeline par le dashboard : `DEPT_SOURCES`, les libellés d'origine affichés.
**Il utilise le champ Zone en repli** (issue #92) : avant le code postal du
bénéficiaire (siège du porteur, pas nécessairement le lieu du projet), la
cascade `rattacher_departement` essaie `zone_dept`, qui parse le champ Zone
Synergie (préfixes hiérarchiques `REG/DEPT/COMM/ARRDT/CANT/QUAR`, codes INSEE
réels). Validé sur les données réelles avant implémentation : 100 % d'accord
(zéro désaccord sur les cas comparables, 2014-2020 et 2021-2027) avec le champ
pipeline `Département de l'opération` déjà tenu pour fiable — Zone porte donc
la même localisation (lieu du projet), pas celle du bénéficiaire. Gain de
rattachement fiable en 2014-2020 : 13,0 % → 56,6 % (mieux que le 33 % de
2021-2027). Résout aussi la Corse sans ambiguïté (2A/2B explicite dans le code
Zone), là où `cp_to_dept` ne peut pas trancher un code postal préfixé `20`.
La règle valant pour toutes les sources, lues par `pages/1_Vue_Régionale.py`
(2021-2027) et la page 2014-2020, le gain profite aux deux périodes — moindre
côté 2021-2027 (son champ pipeline est déjà mieux renseigné).

**Normandie, Nouvelle-Aquitaine et Bretagne lisent leur propre fichier régional
hors-Synergie** depuis l'issue #95, pas l'extraction Synergie qui les sous-comptait
fortement (Normandie en était même absente — #68) : toute la page 5, pas seulement
l'onglet Pilotage, bascule sur ce fichier pour ces trois périmètres (`utils/data_loader`,
loaders tolérants à son absence — gitignorés comme `data_2014-2020.json`, la CI
tourne sur un clone nu). Conséquence : leur millésime affiché est le leur, pas celui
de Synergie (22/08/2025, 31/05/2026 et 12/02/2024 contre 30/08/2023), et des capacités
leur manquent en propre — pas de date de programmation pour aucune des trois
(trajectoire retirée, jamais remplacée par la date de début, qui daterait autre
chose) et, pour Nouvelle-Aquitaine seule, ni code postal ni département (carte
départementale retirée). Bretagne a rejoint les deux autres en dernier (2026-08) :
son premier fichier régional (europe.bzh, 2022-06-09) n'avait ni numéro de dossier
ni code postal exploitable, contrairement à l'export officiel data.bretagne.bzh qui
l'a remplacé pour cet usage — resté ingéré à part et consultable sur la page
« Validation de la source » sous son propre identifiant (`2014-2020-bretagne`), le
temps de confirmer qu'il n'apporte plus rien.

**Le fichier PON FSE (hors Synergie, #68) porte sept programmes distincts, routés
chacun vers son périmètre depuis l'issue #95 (point 3)** — pas un seul périmètre
régional comme les trois fichiers ci-dessus, d'où une fusion **additive** avec
l'engagé Synergie plutôt qu'une substitution (`utils.periodes.REGIONS_PON_FSE_2014_2020`) :
les cinq PO FSE État des DROM (Réunion, Guadeloupe, Martinique, Guyane, Mayotte)
rejoignent l'engagé de leur région, PON FSE et PO IEJ national rejoignent le Volet
national. Ce dernier arbitrage — les garder agrégés au national plutôt que ventilés
par région — tient à leur dotation dans l'Accord de partenariat, une ligne
**nationale unique**, distincte des dotations IEJ *régionales* que portent déjà les
programmes FEDER-FSE gérés par les Conseils régionaux ; une vue par région de ces
deux programmes (carte, engagé sans taux) reste possible mais n'est pas construite
(issue #102). Mayotte n'a pas de PO FSE État séparé dans l'Accord (contrairement à
Guyane/Martinique/Réunion) : son engagé PON FSE se compare à la ligne FSE de son
programme combiné FEDER-FSE, seule dotation FSE que porte Mayotte.

Le pilotage 14-20 n'est plus masqué sur aucun périmètre agrégé depuis l'arbitrage
Phase 4 (issue #121) : « Ensemble national » fusionne désormais les trois régions
hors-Synergie ET le PON FSE (`dashboard/utils/periodes.fusionner_ensemble_national_2014_2020`,
jumeau Python du mart dbt `perimetre_2014_2020`), comme « Volet national »
depuis que PON FSE et IEJ national y sont fusionnés — c'était la seule pièce qui
manquait à chacun. Un taux calculé sur un engagé partiel afficherait une donnée
manquante comme une sous-consommation. Normandie, Nouvelle-Aquitaine et Bretagne
retombent sur ce même masquage — désormais seulement régional, jamais sur un agrégat —
si leur fichier régional est absent du poste (repli, pas un cas d'erreur), et
« Ensemble national » retombe alors sur leur sous-comptage Synergie pour la même
raison plutôt que d'être masqué en bloc. Le KPI d'« Ensemble national » (Vue
d'ensemble) fusionne les six sources ; la carte et le classement par région du même
écran restent, eux, sur la substitution seule, sans le PON FSE (issue #128) — écart
connu, documenté à l'écran. Le FSE breton affiche un taux au-dessus de 100 % (111 % au
12/02/2024) qui n'est pas une surconsommation mais un effet de granularité — ses sept
lignes sont des marchés de formation du Conseil régional, pas des opérations
unitaires (#95, point 2, non résolu par le changement de source) — signalé à l'écran
plutôt que masqué, comme les autres dépassements de la période (REACT-EU Normandie,
IEJ Nouvelle-Aquitaine).

**`main` est la référence** depuis la fusion de `streamlit-dashboard`
(PR #49, 2026-08-20) : elle porte le dashboard, ce fichier et les tests. Partir
de `main` et travailler sur une branche dédiée (`feat/...`, `fix/...`,
`test/...`), fusionnée par PR une fois la CI verte — pas de commit direct sur
`main` pour du code (les corrections de doc peuvent y aller directement).

**Contours géographiques** : `data/geo/` (lus par le dashboard et servis à la
stack Metabase), provenance de chaque fichier dans `data/geo/SOURCES.md`.
L'ancien prototype React/Vite, abandonné au profit de Streamlit, a été retiré
(#198) ; il reste consultable par le tag `archive/frontend-react`.

**Déploiement Streamlit Community Cloud** (issue #119) : l'app est en ligne sur
[sid-fesi.streamlit.app](https://sid-fesi.streamlit.app/) — repo
`benoitdb/cartographie-fesi`, branche `main`, fichier `dashboard/Accueil.py`. Les
fichiers de données (JSON et Parquet, ~23 Mo, open data) sont committés dans le
repo pour que Streamlit Cloud les trouve directement. **Mise à jour des
données** : quand un nouveau XLSX sort (~5×/an), régénérer les fichiers
localement, committer et pousser — Streamlit
Cloud redéploie automatiquement sur push `main`. Il installe le `requirements.txt`
racine, qui est le lockfile du dashboard (ADR 001).

## Commandes

Cinq environnements, chacun avec son lockfile : `dashboard/venv/` pour
l'application (`requirements.txt` à la racine), le pipeline
(`data-pipeline/requirements.txt`), `venv/` à la racine pour les tests
(`requirements-dev.txt`), `dbt/venv/` pour la couche dbt
(`requirements-dbt.txt`), et `orchestration/venv/` pour Dagster
(`requirements-dagster.txt`, qui tire le pipeline et dbt). **Ces fichiers sont
générés, épinglés et hashés : ne jamais les éditer à la main.** Les dépendances
directes se déclarent dans `requirements/*.in`, puis
`./outils.sh verrouiller-dependances` (ADR 001,
`docs/decisions/001-reproductibilite.md`). **Ni dbt ni Dagster ne doivent
jamais entrer dans `requirements/dashboard.in`** : Streamlit Cloud ne régénère
aucune donnée, il lit des Parquet committés.

- **Tri hebdomadaire des PR Dependabot** (issue #224) : Dependabot passe chaque
  semaine (pip, docker-compose, Actions) ; rien ne monte plus de version tout
  seul, une PR laissée sans suite est un correctif non appliqué. Lister avec
  `gh pr list --author app/dependabot`, puis :
  - **pip et Actions** : la CI teste vraiment la mise à jour. Verte = fusion,
    **une PR à la fois** — plusieurs touchent les mêmes lockfiles, attendre que
    Dependabot recale les suivantes et que leur CI repasse. Version majeure :
    lire les notes de version avant.
  - **docker-compose** (`metabase/`) : **aucun job CI n'utilise le compose, une
    CI verte n'y prouve rien.** Avant fusion : sauvegarder le volume (ci-dessous),
    lancer `./outils.sh metabase` puis `./outils.sh marts` sur la branche, puis
    les scripts de vérification Metabase. Une montée de l'image `postgres` se reporte à la main
    dans le service de `.github/workflows/ci.yml` (même tag, même digest) :
    Dependabot ne suit pas les images de service d'un workflow. Les majeures de
    `postgres` sont ignorées exprès (format de fichiers incompatible).
  - **Sauvegarde de `metabase_pgdata`**, stack arrêtée, hors du dépôt :
    ```
    docker run --rm --network none -v metabase_pgdata:/data:ro \
        -v ~/sauvegardes/cartographie-fesi:/backup postgres:16-alpine \
        tar czf /backup/metabase_pgdata-AAAA-MM-JJ.tar.gz -C /data .
    ```
    Restauration : dans un volume vide, `tar xzf … -C /data`, puis
    `chown -R postgres:postgres /data`.
- **Outils locaux : un port fixe par outil, tous sur 127.0.0.1** (issue #188),
  lancés par `./outils.sh`, qui porte seul la table des ports :
  ```
  ./outils.sh ports       # table des ports, et ce qui écoute déjà
  ./outils.sh dashboard   # 8501  Streamlit
  ./outils.sh metabase    # 3000  Metabase + 5437 PostgreSQL (docker compose)
  ./outils.sh dbt-docs    # 8081  graphe et documentation dbt
  ./outils.sh duckdb-ui   # 4213  carnet SQL sur dbt/target/fesi.duckdb
  ./outils.sh dagster     # 3001  graphe d'assets (spike #183)
  ```
  Le script **refuse un port déjà pris** plutôt que de laisser l'outil glisser
  sur le suivant. **Ne jamais publier un port Docker sans `127.0.0.1:`** :
  Docker ouvre alors toutes les interfaces en contournant le pare-feu, et la
  base (mot de passe par défaut) devient joignable depuis le réseau local.
  **Le carnet DuckDB tient le verrou du fichier** : tant qu'il est ouvert,
  `dbt build` et Dagster échouent (constaté pendant #183).
  Registre des ports tous projets : `../docs/ports-locaux.md` (8502 = Assistant
  RAG UE ; 5432-5436 déjà pris sur le poste).
- **Lancer le dashboard** : `./outils.sh dashboard` (depuis `dashboard/` en
  interne, les imports `utils.*` en dépendent).
- **Régénérer les données** — depuis `data-pipeline/`. Seul
  `beneficiaires_fuzzy.py` lit une sortie d'`ingest.py` (`data.parquet`) et doit
  passer après lui ; les six scripts de totaux dérivent de
  `data-pipeline/reference/` et ne dépendent d'aucune ingestion (établi par le
  graphe du spike Dagster, #183 — l'ancienne consigne « `ingest.py` d'abord car
  les autres en dépendent » était fausse pour eux) :
  ```
  python ingest.py                        # XLSX 2021-2027 -> data.json
  python ingest.py 2014-2020-synergie     # XLSX Synergie  -> data_2014-2020.json
  python beneficiaires_fuzzy.py           # lit data.parquet, écrit beneficiaires_fuzzy.json
  python programme_totals.py              # Tableau 9B  -> programme_totals.json + programme_detail.json
  python dotations_os_totals.py           # Tableau 8   -> dotations_os.json
  python interreg_totals.py               # Tableau 10  -> interreg.json
  python transferts_solidarite_totals.py  # Tableau 3A/3B -> transferts_solidarite.json
  python categories_ue_2014_2020.py       # Décision 2014/99 -> categories_ue_2014_2020.json
  python programme_totals_2014_2020.py    # Accord 14-20 + maquettes REACT-EU
                                          #   -> programme_totals_2014_2020.json
                                          #    + programme_detail_2014_2020.json
  ```
- **Profil d'une source** (page « Validation de la source »), un JSON **committé**
  par fichier source, à régénérer à chaque nouveau millésime :
  ```
  python profil_source.py 2021-2027-conventionnees
  python profil_source.py 2014-2020-synergie
  ```
  Les identifiants sont les clés de `sources.SOURCES`.
- **`region_metadata.py`** est un script **one-shot** qui appelle Wikidata par
  le réseau. Ne pas le lancer dans une régénération de routine : son résultat
  est committé exprès pour que le dashboard tourne sans dépendance externe.
  À relancer une fois par an environ.
- **Stack Metabase locale** (issue #121, exploratoire — cohabitation ciblée
  Streamlit/Metabase, voir l'étude d'impact liée à l'issue) : `ingest.py` ne
  dépend d'aucune base de données et le reste volontairement, pour que
  Streamlit Cloud puisse régénérer les JSON sans infra. La sortie SQL est donc
  un chargement **découplé**, à relancer après toute régénération quand la
  stack tourne (`cd metabase && docker compose up -d`) :
  ```
  metabase/venv/bin/python metabase/load_data.py       # charge les 7 sources dans PostgreSQL
  ./outils.sh marts                                     # construit les marts dbt que lit Metabase
  metabase/venv/bin/python metabase/verify_aggregates.py  # recoupe les agrégats SQL vs JSON
                                          # (marts 2021-2027 seulement, #231)
  metabase/venv/bin/python metabase/verify_pilotage_2014_2020.py  # recoupe la fusion des
                                          # six sources 14-20 (substitution des trois régions
                                          # à fichier propre, addition du PON FSE) SQL vs dashboard
  metabase/venv/bin/python metabase/verify_vues_unifiees.py  # vérifie les marts `_all`
                                          # (union par période, issue #129) contre les marts
                                          # de période, et l'absence de double-comptage
  venv/bin/python metabase/verify_dashboards.py  # recoupe les cartes Metabase (interrogées
                                          # par l'API, filtres appliqués) vs le dashboard
                                          # Streamlit — venv RACINE, pas metabase/venv
  ```
  **La connexion Metabase « FESI » utilise le compte lecteur** (#197), limitée aux
  schémas `public` et `marts` : `setup_metabase.ensure_database()` réaligne une
  connexion existante et **échoue si l'état relu n'est pas conforme** (#235 ; une
  connexion antérieure à #197 était restée sur le compte propriétaire).
  **Metabase lit les marts dbt** du schéma `marts` (ADR 002, #231), construits
  par `./outils.sh marts` : à relancer après tout rechargement des données, ce
  sont des tables. Les vues SQL de `metabase/init/` ont été retirées (#231) :
  `01_schema.sql` ne porte plus que les tables.
  Les trois scripts de vérification se recouvrent volontairement peu : les deux
  premiers valident les **marts** en attaquant PostgreSQL, le troisième valide ce
  qu'un utilisateur **lit** (SQL de la carte, template-tag, `parameter_mapping`),
  seule couche où une erreur passe en silence — un paramètre mal câblé n'échoue
  pas, le filtre est simplement ignoré.
  Schéma dans `metabase/init/*.sql` (appliqué à la création du volume Docker
  uniquement — `docker compose down -v` puis `up` pour repartir d'un schéma
  modifié).

  **Le double-comptage 2014-2020.** Les vues `v_pilotage` et
  `v_engage_by_perimetre_fonds` produisaient aussi des lignes 2014-2020, en
  sommant les six sources qui se chevauchent (#68/#95) ; les vues unifiées
  devaient filtrer leur côté 21-27 (`WHERE periode = '2021-2027'`), faute de quoi
  la période doublait (19 901 → 39 958 M€). Les marts dbt partent du staging de
  la seule source 2021-2027 et ne produisent plus ces lignes (#135).
  `verify_vues_unifiees.py` échoue si `marts.pilotage` en porte de nouveau, ou si
  `marts.pilotage_all` sur 2014-2020 s'écarte de `marts.pilotage_2014_2020`.

  **Les trois partitions d'`agregats.py` sont exclusives** (mono-région,
  interrégional, national) : une vue qui se veut le total d'une période doit
  porter les trois. `v_engage_all` en avait oublié une — 13 opérations, 1,625 M€
  sur 2021-2027, soit 0,02 %, assez peu pour passer inaperçu à l'oeil et assez
  pour faire mentir un KPI. Contrôle de complétude ajouté à
  `verify_vues_unifiees.py` (somme des périmètres == `marts.by_fonds`).

  **`repartition_all` porte `'Non renseigné'` et non un filtre** : la
  dimension thématique de 2014-2020 (`domaine_intervention`) n'est renseignée
  que sur 9,6 % du montant (trois fichiers régionaux). Filtrer les opérations
  sans domaine rendrait un treemap muet sur 90 % de la période — sans que rien
  à l'écran n'en explique la cause. Le `COALESCE(…, 'Non renseigné')` rend
  l'asymétrie visible et le contrôle de complétude possible (point 5 de
  `verify_vues_unifiees.py`).

  **`plafond_cofinancement` dans `region_metadata` est calculé en Python**, pas
  en SQL : une catégorie mixte (Auvergne-Rhône-Alpes) est une moyenne pondérée
  extraite du libellé par regex (`dashboard/utils/cofinancement.plafond_categorie`).
  `load_data.py` l'appelle au chargement, et `verify_vues_unifiees.py` contrôle
  que la valeur en base correspond au calcul Python (point 8).

  **Un field filter (`"type": "dimension"`) est multi-valeurs, un template-tag
  `"type": "text"` ne l'est pas.** C'est la limite qui avait imposé deux
  paramètres `region_a`/`region_b` en Phase 2, et sa levée fait disparaître
  l'écran Comparateur (#129). Un field filter suppose que Metabase ait
  **synchronisé la table**, colonnes comprises : une table créée après la
  synchro initiale n'a pas d'id de champ, d'où `setup_metabase.sync_views()`, qui
  attend les colonnes et pas seulement la table (#231).

- **Tests** : `venv/bin/python -m pytest -q` (376 tests, ~40 s). Ils tournent sur
  un clone nu et en CI : aucun ne lit le XLSX ni les JSON générés. Ceux du
  pipeline éprouvent la logique sur des cas construits ; ceux du dashboard
  lisent les fixtures committées dans `tests/fixtures/` (**une par période** —
  voir son README, **à régénérer quand le schéma d'un `data*.json` change**).
  Environnement de test à la racine : `requirements-dev.txt`, compilé depuis
  `requirements/dev.in`, qui tire le pipeline *et* le dashboard (streamlit est
  nécessaire aux tests de fumée) ainsi que psycopg2 (scripts `metabase/`).
- **Lint** : `ruff check .` (config dans `pyproject.toml`), lancé en CI sur
  chaque PR. **`ruff format` n'est volontairement pas activé** : reformater 29
  fichiers sur 38 (~3 300 lignes) sur une couche dashboard sans tests produirait
  un diff que rien ne valide. À reconsidérer quand les tests couvriront le
  dashboard.
  La ligne de base transitoire (issues #50 à #54) est **soldée** depuis la
  PR #59 : `ignore` ne contient plus que `RUF001/002/003`, qui concernent les
  apostrophes typographiques et espaces insécables du français et sont
  permanentes. **Ne pas ajouter d'`ignore` sans ouvrir l'issue qui va avec** —
  et la retirer fait partie de la correction.

- **Couche dbt** (issue #135) — 20 marts qui portent les 19 vues SQL de
  `metabase/init/`, sur deux cibles : DuckDB (embarqué, zéro infra) et PostgreSQL
  (la stack Metabase, qui les lit depuis #231). Sur PostgreSQL, un schéma par
  couche (`staging`, `marts`, `reference` pour les seeds ;
  `macros/generate_schema_name.sql`) ; DuckDB reste à plat dans `main`.
  **Huit marts ne couvrent que 2021-2027** (`by_region`, `national`,
  `interregional`, `by_fonds`, `by_region_fonds`, `by_objectif_strategique`,
  `pilotage`, `cofinancement_2021_2027`) : la période 2014-2020 passe par ses
  marts dédiés et les marts unifiés (#231, option A). Lancer dbt **depuis `dbt/`** : DuckDB résout la variable
  `chemin_data` contre le répertoire courant du process.
  ```
  dbt/venv/bin/python dbt/generer.py    # AVANT tout dbt build — voir ci-dessous
  cd dbt && venv/bin/dbt build --profiles-dir . --target duckdb
  ./outils.sh marts                     # cible postgres : génère puis construit
  ```
  **`generer.py` n'est pas optionnel** : le SQL de staging, les seeds et les
  variables de règles de `dbt_project.yml` sont **générés** depuis le Python
  (`schema_source`, `periodes`, `cofinancement`). C'est ce qui empêche les règles
  métier d'exister en double (issue #125) — dbt ne sait pas importer du Python,
  ses macros sont du Jinja. Modifier une règle Python sans relancer le codegen
  fait rougir la CI, qui exige `git diff --exit-code` sur `dbt/` après
  régénération.

- **Vérifier la couche dbt** :
  ```
  dbt/venv/bin/python dbt/verifier_equivalence.py     # vs agregats.py, sur DuckDB
  ```
  Il tourne **en CI** (job `equivalence-dbt`) : la cible DuckDB ne demande
  aucune infrastructure et les Parquet sont committés, donc un clone nu suffit.
  C'est ce qui débloque le garde-fou que l'issue #125 décrivait comme impossible
  à mettre en CI. Côté PostgreSQL, les marts sont vérifiés par les scripts de
  `metabase/` (job `verify-metabase`). Le filet de la période de recouvrement,
  `dbt/verifier_vues_postgres.py`, a disparu avec les vues (#231), après être
  resté vert sur les 19 comparaisons (#230).

## Quoi (repo map)

- `dashboard/` — application Streamlit. `Accueil.py` = point d'entrée,
  `pages/` = pages multipage, `utils/` = toute la logique (chargement, calculs,
  styles, thèmes)
- `data-pipeline/` — scripts de transformation, un par sortie JSON.
  `agregats.py`, `schema_source.py` et `sources.py` font exception : ce sont des
  modules importés (par `ingest.py`, et par le générateur de fixture pour le
  premier), pas des scripts à lancer.
  **`sources.py` décrit chaque fichier source une seule fois** — motif de nom,
  feuille, période (donc schéma), date d'extraction, table programme → région.
  `ingest.py` et `profil_source.py` le lisent tous les deux : les deux doivent
  lire le même fichier de la même façon, sinon le profil atteste une donnée qui
  n'est pas celle qu'on a ingérée. Ajouter une source = une entrée dans
  `SOURCES`, pas un second script.
- `data-pipeline/reference/` — **données réglementaires saisies à la main**
  depuis l'Accord de partenariat 2021-2027 (tableaux 3A/3B, 8, 9B, 10), NUTS,
  catégories de cohésion UE. C'est la source de vérité des montants *programmés*,
  par opposition aux montants *engagés* qui viennent du XLSX.
- `data/raw/` — le XLSX source, **non versionné**
- `data/processed/` — JSON générés, **un par période** (`data.json` =
  2021-2027, `data_2014-2020.json`) : les fusionner chargerait ~100 Mo en
  mémoire Streamlit à chaque page pour n'en afficher qu'une. Tous les JSON
  sont committés (open data, nécessaire au déploiement Streamlit Cloud — voir
  les commentaires du `.gitignore`). Le XLSX source reste gitignoré
- `dbt/` — la couche dbt (issue #135). `models/staging/` est **généré**, ne pas
  l'éditer à la main ; `models/marts/` est écrit à la main ; `generer.py` fait le
  pont avec le Python. `dbt/venv/`, `dbt/target/` et `dbt/logs/` sont gitignorés.
- `orchestration/` — Dagster (spike #183, rapport `docs/spike-dagster-183.md`) :
  **outil local** de visualisation et d'exécution du cycle XLSX → PostgreSQL,
  sans planification ni CI. Chaque asset appelle le script existant, rien n'est
  réécrit. **Deux liens y sont déclarés à la main** (Parquet → staging, JSON lus
  par `generer.py`) : ajouter une source ou une lecture à `generer.py` sans les
  reporter rend le graphe faux sans que rien ne rougisse (#186).
  `verifier_fidelite.py` compare les contenus régénérés à `HEAD`. Le venv et
  l'instance (`storage/`, historique des runs) sont gitignorés.
- `docs/sources/` — notes de travail sur les documents de référence, non versionné

## Pièges non devinables

- **Un clone frais tourne** depuis l'issue #119 : les JSON de données sont
  committés (open data, ~120 Mo). Le XLSX source reste gitignoré — le
  régénérer demande de le récupérer et de relancer le pipeline.
- **Source du XLSX** :
  [europe-en-france.gouv.fr — liste des opérations FEDER/FSE+/FTJ 2021-2027](https://www.europe-en-france.gouv.fr/fr/ressources/liste-operations-feder-fse-ftj-2021-2027).
  Version utilisée : `20260316_liste_operations_conventionnees_FEDER_FSE_FTJ_0.xlsx`.
- **`DataFrame.to_dict("records")` change les manquants en `NaN`, pas en
  `None`** — et `NaN` est vrai en Python : `if x and x.startswith(...)` plante.
  Garder par `isinstance(x, str)` toute valeur passée par une conversion
  DataFrame → dicts, et tester par le même chemin que la page (les dicts bruts
  de `data.json` ont `None`, eux).
- **Nouveau chemin de données dans `data_loader.py`** : l'ajouter aussi au
  `monkeypatch` de `donnees_fixture()` (`tests/test_dashboard_pages.py`). Sinon
  la suite passe en local, où le vrai fichier traîne, et échoue en CI sur un
  clone nu. Pour vérifier vraiment : déplacer le vrai fichier le temps de
  relancer la suite.
- **Le fichier est republié 5 fois par an, en « annule et remplace »** — nouveau
  nom de fichier daté à chaque fois. `ingest.py` retient désormais le millésime
  le plus récent de `data/raw/` et **affiche lequel** au démarrage
  (`sources.trouver_fichier`, issue #47) : lire cette ligne avant
  toute conclusion sur des chiffres. Le millésime est aussi propagé jusqu'au
  dashboard (`metadata.millesime` → `utils/millesime.py`), qui l'affiche en pied
  de barre latérale sur chaque page — **ne pas retirer cet affichage** : c'est
  la seule chose qui distingue à l'écran des chiffres du jour d'un export vieux
  de plusieurs mois. Déposer le nouvel export suffit, mais
  l'ancien reste présent tant qu'on ne le supprime pas.
- **`ingest.py` mappe les colonnes par index, pas par nom** (choix assumé, jugé
  plus fiable que des libellés instables). Ce mapping est **vérifié** contre les
  libellés attendus au démarrage (`schema_source.build_cols`, issue #45) : un
  réordonnancement de la source fait échouer le pipeline avec un message qui
  nomme la position fautive, au lieu de produire des données fausses en silence.
  La comparaison ignore casse, espaces et type d'apostrophe — le fichier source
  mélange déjà `'` et `’`. Si la source change légitimement, mettre à jour le
  schéma de sa période (`schema_source.SCHEMAS`) après avoir vérifié à quoi
  correspond chaque colonne.
- **Le schéma dépend de la période, pas du projet** (issue #12) :
  `schema_source.SCHEMAS` porte une liste de colonnes par période — 23 colonnes
  en 2021-2027, 19 en 2014-2020, dans un ordre différent. Les clés internes sont
  communes quand la colonne l'est, mais **2014-2020 n'a ni objectif stratégique,
  ni taux de cofinancement, ni date de première convention** (sa dimension
  thématique est le `Domaine d'intervention`, et sa date de référence celle de la
  programmation) : tout code aval doit tester la présence d'une clé, jamais la
  supposer. `build_cols(colonnes)` sans schéma reste 2021-2027.
  Les libellés de 2014-2020 sont vérifiés dans les tests contre un **relevé
  indépendant** des colonnes du fichier : les tests dérivant leurs libellés du
  schéma lui-même ne peuvent pas voir une transcription fausse (constaté par
  mutation). Reconduire ce relevé pour toute nouvelle période.
- **`harmonize_region` prend la table programme → région de sa période**
  (`programme_index`, construit une fois par `indexer_programmes`). En 2021-2027
  c'est un repli marginal ; en **2014-2020 c'est la voie principale**, la colonne
  région n'y étant remplie qu'à 16,4 %. Oublier de passer l'index de la période
  ne lève rien : ça rattache 20 821 opérations au Volet national. `ingest.py` le
  passe explicitement, depuis le descripteur de source.
- **2014-2020 n'est pas 2021-2027 en plus vieux** (issue #12). Un seul pipeline,
  paramétré par source — pas un second script. Ce qui change, et qui se paie
  cher si on l'oublie :
  - les données sont sur la **2ᵉ feuille** du fichier Synergie, la feuille 0
    étant une notice (lire l'index 0 par défaut donnerait un DataFrame de
    notice, sans erreur) ;
  - **pas de dimension thématique** : la colonne `Domaine d'intervention` est
    vide à 0,0 %. Les blocs `by_objectif_strategique` / `by_region_objectif` /
    `by_fonds_objectif` sont **absents** de la sortie, et `metadata` porte
    `dimension_thematique: null`. Ne jamais inventer de « Non spécifié » pour
    homogénéiser la forme entre périodes ;
  - **six fonds** — FEDER, FSE, IEJ, FEAD, FEDER REACT-EU, FEDER-FSE — et non
    FEDER/FSE+/FTJ. **Trois d'entre eux échappent aux plafonds de l'article 120**
    (`utils/cofinancement.FONDS_HORS_PLAFOND`), chacun pour une raison écrite
    dans un texte : REACT-EU y déroge (jusqu'à 100 %, règlement 2020/2221
    art. 92 ter §12) ; l'IEJ voit son plafond **relevé** par l'art. 120 §3
    lui-même ; le FEAD n'est pas un Fonds ESI mais un transfert hors enveloppe
    structurelle (art. 94), régi par le règlement 223/2014. Les leur appliquer
    produit un faux positif garanti — c'est ce que l'issue #81 devait éviter ;
  - **un plafond se fixe par axe prioritaire, pas par opération**, et l'art. 120
    §5 le majore de **dix points** quand un axe est entièrement mis en œuvre par
    instruments financiers ou par développement local. Le fichier ne porte pas
    l'axe : un dépassement affiché est un écart à expliquer, jamais un constat ;
  - **le taux de cofinancement affiché est toujours recalculé** (montant UE /
    dépenses éligibles), jamais le taux déclaré par un fichier source, même
    quand la source en porte un en clair (Bretagne, Normandie,
    Nouvelle-Aquitaine) — arbitrage Phase 4 (issue #121, #127) : les deux
    mesures d'une même opération ne concordaient pas systématiquement, et le
    recalculé est seul homogène entre les six sources (Synergie et le PON FSE
    n'ont pas de taux déclaré du tout). Le déclaré est conservé à part
    (`TAUX_COFINANCEMENT_DECLARE`, `dashboard/utils/periodes.py`) et signalé à
    l'écran s'il diverge de plus d'un point — un signal de qualité de source,
    jamais une seconde vérité. La comparaison au plafond applique une
    **tolérance relative de 1e-6** (`utils/stats.TOLERANCE_RELATIVE_PLAFOND`,
    et sa contrepartie écrite en dur dans les marts dbt `cofinancement_*` — les
    deux doivent rester alignées) : de nombreuses opérations sont programmées pile
    au plafond, arrondies à la centime côté source, ce qui laisse un écart
    résiduel de quelques 10⁻⁷ en relatif que ni le flottant ni le calcul
    décimal exact n'absorbent tout seuls (issue #126) ;
  - la colonne région n'est remplie qu'à **16,4 %** : c'est le libellé du
    programme qui rattache le reste ;
  - **le périmètre Synergie est incomplet** (#68) : Bretagne (3 opérations) et
    Nouvelle-Aquitaine (25) n'apparaissent qu'à la marge, leurs autorités de
    gestion n'utilisant pas SynergieCDM. Ne pas lire ces totaux comme la
    réalité de ces régions ;
  - les 5 programmes interrégionaux tombent au Volet national (#77) ;
  - **l'IEJ compte double.** La ligne `IEJ` de l'Accord ne porte que
    l'allocation spécifique (471 474 337 € au national) ; la contrepartie FSE,
    de montant quasi égal (473 185 393 €), est sur la ligne `FSE` du même
    programme (§1.4.2 et table 1.10). Une opération IEJ consomme les deux : le
    dénominateur IEJ les additionne, et le FSE en est diminué d'autant, sinon
    la contrepartie est comptée deux fois et l'IEJ affiche ~200 % ;
  - **le libellé `FEDER REACT-EU` n'existe que dans les DROM** (Guadeloupe,
    La Réunion, Martinique, Mayotte). En métropole les mêmes opérations sont
    rangées sous `FEDER` — le FEDER métropolitain y dépasse sa dotation de 26 à
    87 %, d'un excédent qui vaut à peu près la maquette REACT-EU de la région.
    D'où `periodes.fusionner_enveloppes_sans_libelle` : une enveloppe rejoint le
    fonds qui porte ses opérations, et à défaut son fonds d'origine (#96) ;
  - **deux fonds engagés n'ont aucune enveloppe**, et doivent rester absents de
    tout rapprochement plutôt qu'affichés à zéro : le **FEAD** (transfert hors
    enveloppe structurelle, art. 94) et le **FEDER-FSE**, qui n'est pas un fonds
    mais le libellé des opérations du PNAT Europ'Act.
- **Programmé ≠ engagé.** En 2021-2027 les montants programmés viennent de
  l'Accord de partenariat dans sa version **préliminaire** de juin 2022,
  probablement révisée depuis. Tout taux de consommation est une estimation : la
  réserve méthodologique (`utils.pilotage.RESERVE_METHODO`) doit rester affichée
  à côté, ne jamais la retirer pour gagner de la place.
  En 2014-2020 la provenance est **double et de natures différentes** : dotations
  de l'Accord 14-20 (texte négocié en amont, version 4 d'octobre 2019) pour le
  FEDER, le FSE et l'IEJ, et maquettes REACT-EU relevées par une **évaluation**
  (ANCT, décembre 2024), donc constatées en fin de période après décisions
  modificatives. `periodes.MENTION_PROVENANCE_ENVELOPPES` le dit à l'écran et
  tient le même rôle que `RESERVE_METHODO` : ne pas la retirer.
- **L'allocation Ultrapériphérique (RUP)** est comptée dans le total de la
  catégorie de base des DROM, car les opérations engagées ne disent pas de
  quelle enveloppe elles proviennent. Le détail RUP seul est exposé à part.

## Comment travailler ici

**Langue** : français dans le code (docs, commentaires, noms de variables
métier) comme dans les échanges.

**Terminologie** : **DROM-COM**, jamais « DOM-TOM » (terminologie officielle
depuis 2003) — dans le code, l'interface et les issues.

**Ton sur les écarts et valeurs atypiques** : le vocabulaire visible par
l'utilisateur reste neutre et descriptif — « Analyses & contrôle », « valeurs
atypiques », « écart ». Jamais « fraude », « inspecteur », ni un cadrage qui
suggère une accusation. Un écart de cofinancement est un point à expliquer, pas
un délit. (Les identifiants internes type `render_region_audit` sont
historiques et sans importance : c'est le texte affiché qui compte.)

**Registre des financements** : parler comme les gestionnaires — « fonds »,
« crédits », « montants », « financements ». Pas de terme familier pour désigner
les financements publics, ni dans l'interface, ni dans les commentaires, issues,
commits et docs. Quand on corrige une formulation de ce genre, le message de
commit décrit le registre adopté sans citer le mot retiré.

**Source de recoupement** : le portail open data de la Commission sur la
politique de cohésion, page France
([cohesiondata.ec.europa.eu/countries/FR](https://cohesiondata.ec.europa.eu/countries/FR)),
pour vérifier un total national ou par fonds contre une source indépendante des
fichiers ministériels. Pas encore exploité à ce jour.

**Cohérence visuelle** : les couleurs par fonds et par objectif stratégique
sont centralisées dans `utils/themes.py` (`FONDS_COLORS`,
`OBJECTIF_STRATEGIQUE_COLORS`). Toujours les réutiliser, ne jamais laisser
Plotly choisir ses couleurs par défaut — un même fonds doit avoir la même
couleur sur toutes les pages.

**Conventions d'interface** (établies en août, toujours en usage) :
- widgets natifs Streamlit + Plotly seulement, **pas de CSS sur mesure** ;
- encadré KPI = `st.container(border=True)` avec une ligne markdown
  `**Libellé :** valeur`, pas `st.metric` (tronque, empile sur deux lignes) ;
- **jamais d'agrégat entre fonds quand l'un peut dépasser 100 %** (FSE+) : le
  dépassement masque le reste à engager des autres — détailler par fonds avant
  de sommer (#6) ;
- jauge par fonds = `build_fonds_mini_bar`, pas `st.progress`, qui plafonne à
  100 % et cacherait un dépassement ;
- petites cartes côte à côte (DROM-COM) : **une seule échelle de couleur**,
  calculée sur l'ensemble — sinon un petit territoire paraît aussi financé
  qu'une grande région ;
- deux graphiques appariés sur la même grandeur : calculer une plage Y commune
  et l'appliquer aux deux ;
- champ de recherche sur une page qui porte des graphiques coûteux :
  `st.fragment` avec une clé de widget propre à la dimension qui varie ;
- `ProgressColumn` : garder `max_value` par `if len(df) else 1` (table vide) ;
- découpage métier d'une page qui a son propre sélecteur : `st.tabs` dans la
  page, pas une navigation entre pages ;
- légende ou mention de plus de 60 mots : une `Mention` (`utils/legendes.py`,
  issue #122), une phrase visible et le détail dans un bloc « Méthode » replié,
  affichée par `afficher()`. `tests/test_legendes.py` vérifie les constantes de
  `periodes` et `pilotage` ; les réserves que ce fichier impose d'afficher en
  entier (`RESERVE_METHODO`, `MENTION_PROVENANCE_ENVELOPPES`) ne se plient pas.

**Poste** : après une modification d'un module de `dashboard/utils/`, redémarrer
complètement Streamlit — le rechargement à chaud ne suit que les scripts de page.
Un `curl` qui rend 200 ne prouve pas que la page s'exécute (le script tourne sur
le WebSocket) : c'est `AppTest` qui attrape l'exception.

**Vérification** : le pipeline a des tests (harmonisation des régions,
rapprochement des bénéficiaires, schéma du fichier source) — les lancer et les
étendre.

Le dashboard a des **tests de fumée** (`tests/test_dashboard_pages.py`) : ils
rendent les 4 pages en headless via `streamlit.testing.v1.AppTest` et
n'attrapent que l'exception — import cassé, colonne renommée, fichier manquant.
**Ils ne disent rien de la justesse des chiffres ni de l'allure des pages.**
Toute modification touchant un calcul ou un affichage se vérifie donc toujours
en lançant réellement l'application et en regardant le résultat.

Ce **contrôle visuel**, le demander à l'utilisateur plutôt que de piloter un
navigateur sans tête : les clés dynamiques des composants Streamlit rendent les
sélecteurs fragiles et coûteux à mettre au point.

Un **chiffre soumis à arbitrage** (issue, choix entre options) se calcule par le
même chemin que l'écran — `operations_perimetre_2014_2020` sur les sources
filtrées par les fonds du sélecteur — ou se lit dans un rendu `AppTest`, en
disant sur quel périmètre il porte. Deux arbitrages ont été faussés par un
calcul fait sur une seule source ou sans le filtre des fonds (#166, #169).

**Refactoring d'affichage** : instantané `AppTest` avant/après sur les données
réelles — texte, empreinte des DataFrame et des specs Plotly, clés de widgets —,
lancé depuis `dashboard/`, une instance `AppTest` neuve par périmètre. Il prouve
« mêmes données », pas la mise en page (le contrôle visuel reste nécessaire).
Le déterminisme est établi, ne pas le recontrôler. Par défaut, un **échantillon
qui passe par chaque chemin** (page 2014-2020 : Ensemble national, Volet
national, Interrégional, une région Synergie, une région à fichier propre, un
DROM avec PON FSE — 22 s) ; le balayage complet (26 rendus, ~100 s) seulement
pour un changement de règle de routage ou de calcul. Pour un changement couvert
par des tests unitaires, l'instantané ne vérifie que le câblage.

Sur un changement touchant le pipeline, la vérification qui compte reste de
**régénérer `data.json` et de le comparer au bit près** à une copie prise avant
modification (`aggregates` et `operations`). Les tests couvrent désormais le
calcul d'agrégats, mais sur des cas construits : seule la régénération éprouve
le pipeline sur les 16 625 opérations réelles.

**Issues** : elles servent aussi de backlog de pistes explorées et bloquées
(source manquante, donnée absente) — les documenter comme telles plutôt que de
les abandonner en silence.

**Couverture de test, état** : le pipeline est couvert sur ses points de
rupture silencieuse — schéma du fichier source, harmonisation des régions,
rapprochement des bénéficiaires, et **calcul d'agrégats** depuis son extraction
dans `data-pipeline/agregats.py` (PR #65, issue #60). Ce module est le seul
endroit où se calculent les totaux servis au dashboard : `ingest.py` l'appelle,
et `tests/fixtures/generer_fixture.py` aussi, ce qui rend la fixture de test
auto-cohérente.

**La couche de calcul est couverte** depuis la PR #63 :
`tests/test_stats_calculs.py`, `tests/test_cofinancement_regles.py`,
`tests/test_pilotage_calculs.py` (58 tests sur des cas construits, valeurs
attendues posées à la main). Priorité y est donnée aux invariants documentés et
aux régressions déjà constatées : bornes IQR par fonds, montant manquant devenu
`NaN`, reste à engager calculé par fonds, dépassement d'enveloppe jamais
tronqué. **Chaque test a été vu échouer** sur une mutation du code qu'il
protège, avant d'être livré — un test vert qui ne peut pas rougir ne protège
rien.

Les règles de calcul du pilotage (`reste_a_engager`, `taux_consommation`) sont
sorties du rendu et testées directement (issue #62) ; le test `AppTest` qui reste
ne garde que le câblage jusqu'à l'écran. **Faire de même pour tout calcul qu'on
ajouterait dans une fonction `render_*`** : une règle métier ne se teste pas à
travers une chaîne de caractères affichée.

Restent hors couverture, sciemment : la mise en forme des figures (couleurs,
libellés, survols) hors des cas où elle porte un calcul, et les fonctions de
`stats.py` purement graphiques (histogramme, boîte à moustaches, nuages,
Pareto, Lorenz) — leur justesse se voit à l'écran, pas dans une assertion.

## Pistes écartées

Arbitrées ; ne pas les reproposer sans élément nouveau.

- **Taux REACT-EU du rapport ANCT comme référence par région** (#96) : déclinée,
  la règle de fusion en place et documentée à l'écran suffit.
- **Normaliser `NUMCCI` à l'écriture du JSON** (#91, point 1) : reporté tant
  qu'aucun lecteur ne l'utilise — normaliser sans consommateur serait une
  abstraction prématurée. Aucune autre colonne ne diverge entre périodes au-delà
  de ce qui est connu.
- **Unifier carte, classement et KPI dans `montant_par_region()`** (#110) : non
  nécessaire tant que les trois affichages restent cohérents ; à reprendre si une
  4ᵉ région hors Synergie apparaît.
- **Fond de carte terre/océan** (`showland`, `showocean`) sur les cartes DROM-COM :
  essayé et rejeté, contour transparent seul.
- **Détection des valeurs atypiques au-delà de l'IQR par fonds** (IQR
  log-transformé, boîte à moustaches ajustée par le medcouple) : en attente d'un
  retour des opérateurs métier ; l'analyse est faite, la reprendre sans refaire.
