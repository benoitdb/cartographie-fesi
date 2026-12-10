"""Ce qui change d'une période de programmation à l'autre, côté dashboard (issue #83).

Le dashboard a été écrit contre les libellés de colonnes du fichier 2021-2027 :
« Montant UE », « Total des dépenses éligibles », « Fonds » y sont écrits en
clair dans ~140 endroits. Le fichier Synergie 2014-2020 porte les mêmes notions
sous d'autres libellés (« Montant UE programmé »…), et n'en porte pas d'autres
du tout.

Plutôt que de propager la période jusqu'à chacun de ces endroits, on **adapte au
chargement** : `normaliser_operations` renomme les colonnes équivalentes vers le
libellé canonique du dashboard, et `CAPACITES` dit ce que la période **n'a pas**,
pour que la page en retire les blocs correspondants au lieu de les afficher vides.

Depuis l'issue #95, la normalisation se fait **par source et non par période** :
Normandie et Nouvelle-Aquitaine sont de la période 2014-2020 mais chacune son
propre fichier hors-Synergie, aux libellés qui n'ont rien à voir ni avec Synergie
ni entre eux (l'un est franco-anglais bilingue, l'autre tout en anglais). Une table
indexée par période aurait donc dû choisir entre les trois jeux de libellés pour
une seule clé `"2014-2020"` ; `RENOMMAGES` est donc indexé par une clé de **source**
— celle du schéma correspondant dans `data-pipeline/schema_source.SCHEMAS`, que ce
module ne peut pas importer (voir plus bas) mais dont les tests vérifient
l'alignement. `CAPACITES`, elle, reste indexée par **période** : ce qu'une période
permet d'afficher (dimension thématique, plafonds…) ne dépend pas de la source
choisie pour un périmètre donné. Ce que la source ne porte pas *en plus* de ce que
la période ne porte pas (pas de date de programmation ni de code postal pour ces
deux fichiers) est déclaré à part, dans `CAPACITES_SOURCE`.

Deux pièges que ce module ne masque pas, et ne doit pas masquer :

1. **Renommer n'est pas rendre équivalent.** En 2014-2020 le montant est celui
   *programmé* ; en 2021-2027 celui *conventionné*. Ce sont deux stades
   différents du cycle de vie d'une opération. La colonne interne porte le même
   nom pour que le code aval fonctionne, mais le libellé **affiché** reste celui
   de la période (`libelle_montant`), et `MENTION_MONTANTS_PROGRAMMES` doit
   rester visible partout où des montants 2014-2020 sont présentés.
2. **Le périmètre 2014-2020 est incomplet** (issue #68) : quatre autorités de
   gestion n'utilisaient pas SynergieCDM, leurs opérations vivent dans des
   fichiers séparés, non fusionnés à `data_2014-2020.json`. Toute lecture par
   région, et toute comparaison entre régions ou entre périodes, doit porter
   `AVERTISSEMENT_PERIMETRE`.

La table `COLONNES_PAR_SOURCE` duplique une information qui vit déjà dans
`data-pipeline/schema_source.py` — le dashboard n'importe pas le pipeline. C'est
`tests/test_periodes.py` qui garde les deux alignées : un renommage de colonne
dans le schéma sans report ici fait rougir la suite, au lieu de produire une
page vide en silence.
"""

from collections import defaultdict

import pandas as pd

from utils.legendes import Mention

PERIODE_2021_2027 = "2021-2027"
PERIODE_2014_2020 = "2014-2020"

# Clés de source, alignées sur celles de `data-pipeline/schema_source.SCHEMAS` —
# une source peut avoir plusieurs fichiers par période (issue #68), le schéma
# comme la normalisation des libellés se font donc à cette maille, pas à celle
# de la période.
SOURCE_2021_2027 = "2021-2027"
SOURCE_SYNERGIE_2014_2020 = "2014-2020"
SOURCE_NORMANDIE_2014_2020 = "2014-2020-normandie"
SOURCE_NOUVELLE_AQUITAINE_2014_2020 = "2014-2020-nouvelle-aquitaine"
SOURCE_BRETAGNE_2014_2020 = "2014-2020-bretagne-officiel"
SOURCE_PON_FSE_2014_2020 = "2014-2020-pon-fse"

# Les trois régions qui SE SUBSTITUENT à Synergie sur leur périmètre, chacune
# ayant son propre fichier régional complet (issue #95) : Normandie n'apparaît
# même pas dans `aggregates.by_region` de Synergie, Nouvelle-Aquitaine n'y figure
# qu'à la marge (25 opérations), et Bretagne (3 opérations) en est sortie à son
# tour depuis l'export officiel data.bretagne.bzh. Le PON FSE reste hors de cette
# table : ses opérations couvrent sept programmes distincts à ventiler, pas un
# seul périmètre régional (#95, point 3, cf. REGIONS_PON_FSE_2014_2020).
#
# Ici et non dans la page qui l'utilise : c'est une RÈGLE MÉTIER de la période,
# pas un détail d'écran, et d'autres consommateurs que Streamlit en ont besoin —
# les vues SQL de `metabase/init/` la réécrivent aujourd'hui à la main (issue
# #125), et le codegen dbt (#135) ne pouvait pas l'importer tant qu'elle vivait
# dans un module Streamlit. Un module `utils` s'importe depuis un script ; une
# page, non.
REGIONS_SUBSTITUEES_2014_2020 = {
    "Normandie": SOURCE_NORMANDIE_2014_2020,
    "Nouvelle-Aquitaine": SOURCE_NOUVELLE_AQUITAINE_2014_2020,
    "Bretagne": SOURCE_BRETAGNE_2014_2020,
}

# clé sémantique -> libellé **canonique** du dashboard, celui de 2021-2027 — non
# parce qu'il serait meilleur, mais parce que c'est celui que le code existant lit
# déjà. Toutes les sources s'y ramènent.
COLONNES_CANONIQUES = {
    "libelle_prog": "Libellé Programme",
    # Aucun code du dashboard ne lit le numéro CCI à ce jour : déclaré quand même,
    # parce qu'une divergence de casse non normalisée ne se manifeste que le jour
    # où quelqu'un l'utilise, et par une colonne vide plutôt que par une erreur.
    "numcci": "NUMCCI",
    "numero_op": "Numéro Opération",
    "depenses": "Total des dépenses éligibles",
    "montant_ue": "Montant UE",
    "nom_benef": "Nom du bénéficiaire",
    "intitule_proj": "Intitulé du projet",
    "fonds": "Fonds",
    "taux_cofinance": "Taux de cofinancement",
    "cp_beneficiaire": "Code postal du bénéficiaire",
    "date_debut": "Date de début de l'opération",
    "date_fin": "Date de fin de l'opération",
    "region": "Région de l'opération",
    "pays": "Pays",
}

# clé sémantique -> libellé réel de la source, pour les seules clés dont le
# libellé **diverge** du canonique — une source qui le partage déjà n'a rien à
# renommer (cas de Synergie sur nom_benef/intitule_proj/fonds/dates : mêmes
# libellés qu'en 2021-2027).
COLONNES_PAR_SOURCE = {
    SOURCE_2021_2027: {},
    SOURCE_SYNERGIE_2014_2020: {
        "libelle_prog": "Libellé programme",
        "numcci": "NumCCI",
        "depenses": "Total des dépenses éligibles programmées",
        "montant_ue": "Montant UE programmé",
    },
    # Fichier bilingue franco-anglais (issue #68) : seuls num CCI et taux de
    # cofinancement n'ont pas d'équivalent — ce dernier existe déjà en clair,
    # contrairement à Synergie qui ne le porte pas (voir normaliser_operations).
    SOURCE_NORMANDIE_2014_2020: {
        "libelle_prog": "Libellé programme",
        "numero_op": "n° Dossier",
        "intitule_proj": "Intitulé du projet - Operation name",
        "nom_benef": "Nom du bénéficiaire - Beneficiary name",
        "cp_beneficiaire": "CP / zip code",
        "depenses": "Total des dépenses éligibles - Total eligible costs",
        "montant_ue": "Montant UE programmé",
        "taux_cofinance": "taux de cofinancement UE - EU co-financing rate",
        "date_debut": "date début op. / start",
        "date_fin": "date fin d'op. / end",
        "fonds": "Fond",
        "region": "Région",
    },
    # Export officiel data.bretagne.bzh (2026-08, issue #95), qui remplace la liste
    # europe.bzh de 2022 pour le pilotage — voir data-pipeline/sources.py pour le
    # détail des deux fichiers. `cp_beneficiaire` est un alias de commodité : la
    # colonne réelle (`Code Postal`) est celle de l'**opération**, pas du siège du
    # bénéficiaire comme pour Normandie/Nouvelle-Aquitaine — probablement plus
    # fiable pour le rattachement départemental que l'approximation utilisée
    # ailleurs, mais ce n'est pas la même chose et la règle de rattachement
    # (`data-pipeline/departements.py`) ne fait pas
    # la différence entre les deux à l'écran (source affichée : « approximé »).
    SOURCE_BRETAGNE_2014_2020: {
        "libelle_prog": "Libellé programme",
        "numero_op": "No Dossier",
        "nom_benef": "Bénéficiaire",
        "intitule_proj": "Nom de l'opération",
        "depenses": "Cout total de l'opération",
        "taux_cofinance": "Taux de cofinancement par l'UE",
        "cp_beneficiaire": "Code Postal",
        "region": "Région",
    },
    # Fichier tout en anglais (issue #68). `libelle_prog` y est un code CCI, pas
    # un libellé — voir `appliquer_libelles_programmes` pour sa traduction, faite
    # à part de la normalisation des colonnes.
    SOURCE_NOUVELLE_AQUITAINE_2014_2020: {
        "libelle_prog": "Colonne à masquer lors de la diffusion",
        "numero_op": "Operation number",
        "nom_benef": "Beneficiary name",
        "intitule_proj": "Operation name",
        "fonds": "Funds",
        "date_debut": "Operation start date",
        "date_fin": "Operation end date",
        "depenses": "Total amount programmed",
        "montant_ue": "Amount co-financing European Union",
        "taux_cofinance": "Union co-financing rate (%)",
        "region": "Région",
        "pays": "Country",
    },
    # Fichier PON FSE (issue #68) : ni code postal, ni NUMCCI, ni date de programmation —
    # seules `Date début/fin réalisation` existent, et ne datent pas la même chose (voir
    # CAPACITES_SOURCE). `region` porte `Region_adm`, remplie à 100 % ; le programme
    # (`Libellé_po`) sert à router chaque opération, voir REGIONS_PON_FSE_2014_2020.
    SOURCE_PON_FSE_2014_2020: {
        "numero_op": "num_dossier",
        "libelle_prog": "Libellé_po",
        "region": "Region_adm",
        "nom_benef": "Lib_org",
        "intitule_proj": "Lib_opé",
        "depenses": "Dépenses totales",
        "montant_ue": "Mont_UE",
        "date_debut": "Date début réalisation",
        "date_fin": "Date fin réalisation",
    },
}

RENOMMAGES = {
    source: {libelle_source: COLONNES_CANONIQUES[cle] for cle, libelle_source in cols.items()}
    for source, cols in COLONNES_PAR_SOURCE.items()
}

# Ce qu'une **source** 2014-2020 ne porte pas, en plus de ce que la **période** ne
# porte pas (#95). Contrairement à `CAPACITES`, ceci ne retire pas un bloc de la
# page mais un onglet/sous-bloc précis, câblé à la main page par page — trop peu
# de cas pour justifier le mécanisme générique d'`absences_expliquees`.
CAPACITES_SOURCE = {
    SOURCE_SYNERGIE_2014_2020: {"trajectoire": True, "departement": True},
    # Pas de `Date de programmation` : `pilotage_disponible` reste vrai (l'engagé
    # est bien comparable à l'enveloppe, cf. PERIMETRES_SANS_PILOTAGE), seule la
    # trajectoire dans le temps disparaît. Ne surtout pas la reconstruire depuis
    # la date de **début** de l'opération, qui date autre chose (voir la mise en
    # garde de MENTION_DEPASSEMENT_2014_2020 et du module pilotage).
    SOURCE_NORMANDIE_2014_2020: {"trajectoire": False, "departement": True},
    # Ni code postal ni département dans ce fichier (voir COLONNES_PAR_SOURCE) :
    # aucun rattachement possible, même approché, à un département.
    SOURCE_NOUVELLE_AQUITAINE_2014_2020: {"trajectoire": False, "departement": False},
    # Pas de `Date de programmation` transposable ici non plus (`Date de première
    # CRPE` daterait autre chose, même mise en garde que pour Synergie) :
    # trajectoire non câblée. Département disponible depuis ce fichier (issue #95),
    # à la différence du premier fichier Bretagne qui n'avait ni code postal ni
    # numéro de dossier.
    SOURCE_BRETAGNE_2014_2020: {"trajectoire": False, "departement": True},
    # Ni code postal ni NUMCCI dans ce fichier : aucun rattachement départemental. `Date
    # début/fin réalisation` existe mais date l'exécution, pas la programmation — même
    # réserve que Synergie/Normandie, trajectoire non câblée plutôt que reconstruite dessus.
    SOURCE_PON_FSE_2014_2020: {"trajectoire": False, "departement": False},
}


def capacites_source(source):
    """Ce qu'une source 2014-2020 hors période permet d'afficher, ou tout permet
    si la source n'est pas déclarée (Synergie via PERIODE_2014_2020, 2021-2027) —
    ces sources n'ont pas de restriction propre au-delà de `CAPACITES`."""
    return CAPACITES_SOURCE.get(source, {"trajectoire": True, "departement": True})


def appliquer_libelles_programmes(df, libelles_programmes):
    """Remplace un code CCI de programme par son libellé humain (issue #95, étape 1).

    Nouvelle-Aquitaine ne nomme ses programmes que par ce code — `libelles_programmes`
    vient de `programme_detail_2014_2020.json` (clé `libelles_programmes`). Une opération
    dont le code n'y figure pas garde son code tel quel plutôt que de disparaître."""
    return df.assign(
        **{"Libellé Programme": df["Libellé Programme"].map(
            lambda x: libelles_programmes.get(x, x)
        )}
    )

MONTANT_UE = "Montant UE"
DEPENSES = "Total des dépenses éligibles"
TAUX_COFINANCEMENT = "Taux de cofinancement"
TAUX_COFINANCEMENT_DECLARE = "Taux de cofinancement déclaré"
TAUX_COFINANCEMENT_DIVERGENT = "Taux de cofinancement divergent"

# Écart entre le taux déclaré par une source régionale 2014-2020 et le taux
# recalculé (montant / dépenses) à partir duquel l'écart est signalé plutôt
# qu'ignoré (arbitrage Phase 4, #127) — même seuil, écrit en dur, que
# `taux_divergent` dans les marts dbt `cofinancement_2014_2020` et
# `cofinancement_2021_2027`, à faire évoluer ensemble.
SEUIL_ECART_TAUX_DECLARE = 0.01

# Le libellé affiché du montant, lui, ne se normalise pas : cf. piège 1 de la
# docstring.
LIBELLES_MONTANT = {
    PERIODE_2021_2027: "Montant UE",
    PERIODE_2014_2020: "Montant UE programmé",
}

# Ce que chaque période permet d'afficher. Une capacité absente retire un bloc de
# la page ; elle ne le remplit pas de zéros ni de « Non spécifié » (cf. #12 : une
# dimension absente de la source ne doit pas ressembler à une dimension mesurée
# et vide).
CAPACITES = {
    PERIODE_2021_2027: {
        # Objectifs stratégiques renseignés -> treemaps, pilotage par OS, couleurs par OS.
        "dimension_thematique": True,
        # Enveloppes programmées de l'Accord de partenariat -> % consommé, reste
        # à engager, trajectoire.
        "montants_programmes": True,
        # Plafonds réglementaires de cofinancement par catégorie de région.
        "plafonds_cofinancement": True,
        # Le fichier couvre l'ensemble des autorités de gestion.
        "perimetre_complet": True,
    },
    PERIODE_2014_2020: {
        # `Domaine d'intervention` vide à 100 % dans le fichier Synergie (#82).
        "dimension_thematique": False,
        # Dotations de l'Accord de partenariat 14-20 (section 1.6) et maquettes
        # REACT-EU (rapport d'évaluation ANCT 2024) transcrites — issue #93. La
        # capacité est vraie pour la période, mais pas pour tous ses périmètres :
        # voir `pilotage_disponible()` — Normandie, Nouvelle-Aquitaine et Bretagne
        # en restent privées quand leur fichier régional n'a pas pu être chargé
        # (#95), faute d'un engagé comparable à l'enveloppe sans lui.
        "montants_programmes": True,
        # Règle de la période (1303/2013 art. 120 §3) et rattachement région →
        # catégorie de l'époque (décision 2014/99, via
        # data/processed/categories_ue_2014_2020.json) désormais tous deux
        # disponibles — issue #81. Deux différences avec 2021-2027 restent
        # portées à l'écran, elles ne disparaissent pas avec la capacité : six
        # régions modernes sur treize sont mixtes (plafond affiché en fourchette,
        # pas en moyenne pondérée faute de dotations — #93), et REACT-EU déroge
        # aux plafonds (2020/2221 art. 92 ter §12, voir FONDS_HORS_PLAFOND).
        "plafonds_cofinancement": True,
        # Quatre autorités de gestion hors Synergie (#68).
        "perimetre_complet": False,
    },
}

MENTION_MONTANTS_PROGRAMMES = (
    "Les montants 2014-2020 sont des montants **programmés** (à l'engagement de "
    "l'opération), là où ceux de 2021-2027 sont **conventionnés**. Les deux ne se "
    "comparent pas terme à terme."
)

AVERTISSEMENT_PERIMETRE = Mention(
    resume=(
        "**Périmètre incomplet.** Quatre autorités de gestion n'utilisaient pas "
        "SynergieCDM et sont sous-comptées ici : programme opérationnel national FSE, "
        "Nouvelle-Aquitaine, Bretagne, Normandie."
    ),
    detail=(
        "Ce fichier est l'extraction Synergie : quatre autorités de gestion n'utilisaient"
        " pas SynergieCDM et n'y figurent qu'à la marge — programme opérationnel national"
        " FSE, Nouvelle-Aquitaine, Bretagne, Normandie. Leurs données sont publiées à "
        "part et consultables sur la page « Validation de la source », mais ne sont pas "
        "fusionnées ici. Les totaux par région, et toute comparaison entre régions ou "
        "entre périodes, sous-comptent donc ces quatre périmètres."
    ),
)

# Contrairement à `AVERTISSEMENT_PERIMETRE` ci-dessus (qui vaut pour une région ou un
# périmètre non fusionné), « Ensemble national » fusionne bien les quatre sources
# hors-Synergie depuis l'arbitrage Phase 4 (issue #121) — ce message dit ce qui l'est,
# et les deux réserves qui restent malgré tout (décision explicite du 2 sept. 2026, pas
# masquées pour un risque non quantifié, cf. issue #121) : un total fiable, deux nuances
# à lire avant de s'appuyer sur les métriques par opération ou sur une lecture instantanée.
MENTION_ENSEMBLE_NATIONAL_FUSIONNE = Mention(
    resume=(
        "**Périmètre fusionné, deux réserves à connaître.** Les six sources sont "
        "additionnées sans double-comptage ; Bretagne y compte des marchés regroupés, et "
        "les extractions datent de 2023 à 2026."
    ),
    detail=(
        "Contrairement au reste de cette page, les quatre sources hors-Synergie sont ici "
        "additionnées à Synergie : le montant total et l'engagé par fonds ci-dessous "
        "couvrent les six sources sans double-comptage (vérifié). Deux nuances subsistent"
        " : Bretagne compte ses opérations en marchés de formation regroupés plutôt qu'en"
        " dossiers individuels (le nombre de projets et le montant moyen y sont donc "
        "moins comparables aux autres régions — même granularité que sur le FSE breton en"
        " Pilotage) ; les six sources ont été extraites à des dates différentes (2023 à "
        "2026), donc ce total mélange des photos prises à des moments différents. La "
        "carte et le classement par région plus bas restent sur le même périmètre que le "
        "reste de la page (substitution des trois régions, sans le PON FSE)."
    ),
)

# À afficher **à la place** d'AVERTISSEMENT_PERIMETRE sur Normandie et Nouvelle-Aquitaine
# (issue #95) : ces deux périmètres ne lisent plus l'extraction Synergie, qui les
# sous-comptait fortement (Normandie en est même absente), mais leur propre fichier
# régional hors-Synergie — complet sur leur périmètre, incomparable au reste de la page.
MENTION_SOURCE_REGIONALE = (
    "**Ce périmètre est lu depuis son propre fichier régional**, et non depuis l'extraction "
    "Synergie qui le sous-comptait fortement. Son millésime, affiché en pied de "
    "barre latérale, est donc propre à ce fichier et distinct de celui de Synergie affiché "
    "sur les autres périmètres de cette page. Le détail des deux sources reste consultable "
    "sur la page « Validation de la source »."
)

# Pourquoi chaque capacité manque, à afficher à l'utilisateur. La page dérive
# cette liste de `CAPACITES` plutôt que de la réécrire à la main : une capacité
# retirée d'un côté sans l'autre produirait soit un bloc masqué sans explication,
# soit une explication pour un bloc pourtant affiché.
#
# `perimetre_complet` n'y figure pas : son absence n'est pas un bloc manquant
# mais une réserve sur les chiffres affichés, portée en haut de page par
# AVERTISSEMENT_PERIMETRE.
#
# Une capacité qu'aucune période n'a en défaut n'y figure pas non plus : son
# explication ne pourrait plus s'afficher, et resterait à contredire l'écran au
# premier changement de règle. C'est ce qui est arrivé à `plafonds_cofinancement`
# quand #81 l'a livrée — son texte disait « ce qui manque est le rattachement
# région → catégorie », devenu faux le jour où ce rattachement est arrivé.
EXPLICATIONS_ABSENCES = {
    "dimension_thematique": (
        "**Objectifs stratégiques et spécifiques** (treemaps, répartition thématique) : la "
        "dimension thématique de cette source est le « Domaine d'intervention », vide à "
        "100 % dans le fichier Synergie."
    ),
}

# Réserve permanente sur les plafonds 2014-2020, à afficher partout où ils servent de
# référence. Ce n'est pas une capacité manquante — les plafonds sont bien appliqués depuis
# #81 — mais deux propriétés de la période qui ne disparaîtront pas : le découpage des
# régions n'est plus celui d'aujourd'hui, et REACT-EU a son propre régime.
MENTION_PLAFONDS_PERIODE = Mention(
    resume=(
        "Plafonds de la période : 85 %, 60 % ou 50 % selon la catégorie de la région à "
        "l'époque ; le FEDER REACT-EU, l'IEJ et le FEAD en sont exclus."
    ),
    detail=(
        "Les plafonds affichés sont ceux de la période (règlement 1303/2013, art. 120 §3 "
        ": 85 % en région moins développée, 60 % en transition, 50 % en région plus "
        "développée), rattachés à la catégorie **de l'époque** de chaque région (décision"
        " d'exécution 2014/99/UE), et non à celle de 2021-2027 qui n'est pas "
        "transposable.\n\n"
        "Trois fonds en sont **exclus**, chacun relevant d'un autre régime : **FEDER "
        "REACT-EU** (jusqu'à 100 % par dérogation, règlement 2020/2221 art. 92 ter §12), "
        "**IEJ** (l'art. 120 §3 relève lui-même le plafond des axes mettant en œuvre "
        "l'Initiative pour l'emploi des jeunes) et **FEAD**, qui n'est pas un Fonds ESI "
        "mais un transfert hors enveloppe structurelle (art. 94), régi par le règlement "
        "223/2014."
    ),
)

MENTION_TAUX_DECLARE_DIVERGENT = (
    "Le taux affiché est **recalculé** (montant UE / dépenses éligibles), pour rester "
    "comparable aux autres sources de la période — Synergie et le PON FSE ne portent aucun "
    "taux déclaré. Sur {n} opération(s) ({montant}), le taux déclaré par le fichier source "
    "diverge de plus d'un point du taux recalculé : signalé comme un point de qualité de "
    "source à vérifier, pas comme un dépassement."
)

# Pourquoi un taux au-dessus du plafond n'est pas, en soi, une irrégularité. À afficher avec
# tout décompte de dépassements : le plafond se fixe par axe prioritaire, pas par opération,
# et le fichier ne porte pas l'axe.
MENTION_PLAFOND_PAR_AXE = Mention(
    resume=(
        "Un taux supérieur au plafond de la catégorie ne signale pas une irrégularité : "
        "le plafond se fixe par axe prioritaire, que le fichier ne porte pas."
    ),
    detail=(
        "Un taux supérieur au plafond de la catégorie ne signale pas une irrégularité : "
        "l'article 120 fixe le plafond **par axe prioritaire**, pas par opération, et le "
        "majore de **dix points** quand un axe est entièrement mis en œuvre par "
        "instruments financiers ou par développement local (§5). Le fichier ne portant "
        "pas l'axe prioritaire, l'écart est un point à expliquer, pas un constat."
    ),
)

# --- Pilotage 2014-2020 (issue #93) -------------------------------------------

# D'où viennent les enveloppes rapprochées de l'engagé, à afficher avec tout taux de
# consommation de la période. Deux provenances, et elles ne sont pas de même nature :
# l'Accord est un texte négocié en amont, le rapport d'évaluation un constat de fin de
# période. Les confondre ferait passer une maquette révisée pour une dotation initiale.
MENTION_PROVENANCE_ENVELOPPES = (
    "Les enveloppes proviennent de deux sources distinctes : les **dotations de l'Accord "
    "de partenariat 2014-2020** (version 4 du 16/10/2019, section 1.6, par programme, fonds "
    "et année) pour le FEDER, le FSE et l'IEJ ; et les **maquettes REACT-EU** relevées par "
    "l'évaluation de l'initiative REACT-EU en France (ANCT, 20/12/2024) — l'Accord, antérieur "
    "à REACT-EU, n'en porte aucune trace. Les premières sont des dotations arrêtées en amont, "
    "les secondes des maquettes constatées en fin de période, après décisions modificatives."
)

# Trois particularités de fonds, à porter là où les cards par fonds s'affichent : sans
# elles, un fonds absent du bloc se lit comme un oubli et l'IEJ comme une anomalie.
MENTION_FONDS_HORS_RAPPROCHEMENT = Mention(
    resume=(
        "**Deux fonds engagés n'ont pas d'enveloppe en face** (FEAD, FEDER-FSE) et sont "
        "absents de ce bloc ; l'IEJ est compté pour sa ressource entière."
    ),
    detail=(
        "**Deux fonds engagés n'ont pas d'enveloppe en face** et sont donc absents de ce "
        "bloc, plutôt qu'affichés à zéro : le **FEAD**, qui n'est pas un Fonds ESI mais "
        "un transfert hors enveloppe structurelle (art. 94, règlement 223/2014), absent "
        "de l'Accord ; et le **FEDER-FSE**, qui n'est pas un fonds mais le libellé porté "
        "par les opérations du programme national d'assistance technique Europ'Act.\n\n"
        "L'**IEJ**, lui, est compté pour sa ressource entière : l'Accord n'inscrit sur sa"
        " ligne que l'allocation spécifique (471,5 M€ au national), la contrepartie FSE "
        "de montant équivalent (473,2 M€) étant portée par la ligne FSE. Une opération "
        "IEJ consomme les deux ; l'enveloppe FSE est donc diminuée d'autant, pour ne rien"
        " compter deux fois."
    ),
)

# Pourquoi un dépassement ne se lit pas ici comme en 2021-2027 : la période est close, et
# ses maquettes ont été révisées en cours de route.
MENTION_DEPASSEMENT_2014_2020 = Mention(
    resume=(
        "Un taux au-delà de 100 % ne signale pas une surconsommation : la programmation "
        "est close, et ses maquettes ont été révisées en cours de période."
    ),
    detail=(
        "Un taux au-delà de 100 % ne signale pas une surconsommation : la programmation "
        "est close et les maquettes ont été révisées en cours de période, quand les "
        "dotations affichées ici sont celles de l'Accord de 2019 pour tout ce qui n'est "
        "pas REACT-EU. Le rapport d'évaluation ANCT relève d'ailleurs 16 programmes sur "
        "25 dont les montants REACT-EU FEDER certifiés atteignent ou dépassent leur "
        "maquette."
    ),
)

# Bretagne en est sortie à son tour (issue #95) : depuis l'export officiel
# data.bretagne.bzh, son engagé vient de son propre fichier régional, complet sur
# son périmètre, comme Normandie et Nouvelle-Aquitaine avant elle (#95 pour les
# deux, ici pour Bretagne). Ne reste masqué que ce qu'aucun fichier régional ne
# comble : le programme opérationnel national FSE (4,1 Md€ d'engagements absents
# de Synergie), et les deux périmètres agrégés, via `est_national` plutôt que
# cette liste.
#
# Ce masquage est une mesure d'attente, pas une propriété de la période — d'où une
# constante ici plutôt qu'une capacité dans CAPACITES : ce qui manque n'est pas la donnée
# de référence (elle est transcrite) mais un engagé comparable. Reprise suivie en #95.
PERIMETRES_SANS_PILOTAGE = frozenset()

MENTION_PILOTAGE_MASQUE = Mention(
    resume=(
        "**Pas de taux de consommation sur ce périmètre.** Son fichier régional n'a pas "
        "pu être chargé : un taux sur le seul sous-comptage Synergie ferait lire une "
        "donnée manquante comme une sous-consommation."
    ),
    detail=(
        "Son enveloppe programmée est connue, mais l'engagé qu'on lui opposerait vient de"
        " l'extraction Synergie, qui ne couvre pas cette région — son fichier régional "
        "propre n'a pas pu être chargé sur ce poste (repli, pas une donnée absente) : un "
        "taux calculé sur le seul sous-comptage Synergie afficherait une donnée manquante"
        " comme une sous-consommation. Les deux périmètres agrégés de la page (« Ensemble"
        " national », « Volet national ») ne dépendent plus de cette seule région : ils "
        "restent pilotables même quand elle manque, en repli sur son sous-comptage "
        "Synergie comme partout ailleurs sur cette page."
    ),
)

# Bretagne FSE affiche un taux au-dessus de 100 % (111 % au 12/02/2024) qui n'est pas une
# surconsommation : ses sept lignes sont des marchés de formation du Conseil régional
# (« Programme Bretagne Formation », « QUALIF Emploi »…), pas des opérations unitaires, à
# une granularité très différente du reste du fichier — constat de l'issue #95 (point 2),
# non résolu par le changement de source (seul le millésime l'a été, cf. #95 et #93).
MENTION_BRETAGNE_FSE_GRANULARITE = (
    "**Le FSE breton dépasse son enveloppe (111 % au 12/02/2024)** sans que ce soit une "
    "surconsommation : ses sept lignes sont des marchés de formation du Conseil régional "
    "(« Programme Bretagne Formation », « QUALIF Emploi »…), pas des opérations unitaires — "
    "une granularité de fichier très différente du reste, qui gonfle le taux affiché vers le "
    "haut."
)

# Martinique affiche 0 % de taux de consommation IEJ alors que l'axe existe et est
# programmé (issue #106). Preuve trouvée dans le texte du programme opérationnel
# (Tableau 18b) : l'opération Synergie MQ0014333 « Dispositif Atout Inclusion »
# (5 023 390 € étiquetés FSE) correspond à l'euro près au total combiné FSE
# (2 511 695 €) + IEJ (2 511 695 €) de l'axe prioritaire 8(1) — Synergie fusionne les
# deux fonds sous un seul libellé pour cette opération, au moins. Contrairement à
# fusionner_enveloppes_sans_libelle (#96), impossible de séparer les deux moitiés dans
# l'engagé : la ventilation ne vit que côté maquette. Documenté, pas corrigé — une
# répartition 50/50 par opération serait une hypothèse non vérifiable depuis Synergie.
MENTION_MARTINIQUE_IEJ_FONDU = Mention(
    resume=(
        "**L'IEJ martiniquais affiche 0 % de consommation, mais ce n'est pas un fait "
        "réel.** Sa part est étiquetée FSE dans Synergie."
    ),
    detail=(
        "Le programme opérationnel confirme que l'axe dédié (Tableau 18b) est bien "
        "programmé (5,0 M€ combinés FSE + IEJ), et une opération Synergie (« Dispositif "
        "Atout Inclusion », 5 023 390 €) correspond à l'euro près à ce montant — mais "
        "elle est étiquetée `FSE` en totalité, sans distinguer la part IEJ. Impossible de"
        " séparer les deux moitiés depuis les seules données engagées."
    ),
)

# Où router chaque programme du fichier PON FSE (issue #95, point 3) : région pour les cinq
# PO FSE État des DROM, None pour PON FSE et PO IEJ national — agrégés au Volet national,
# **pas** ventilés par région malgré une opération sur deux géo-rattachée (`Region_adm`
# rempli à 97 % pour ces deux programmes) : leur dotation dans l'Accord de partenariat
# (`2014FR05SFOP001`, `2014FR05M9OP001`) est une ligne **nationale unique**, distincte des
# dotations IEJ *régionales* que portent déjà les programmes FEDER-FSE gérés par les
# Conseils régionaux (ex. Nouvelle-Aquitaine, IEJ 10,1 M€ en propre) — deux enveloppes
# légalement différentes, à ne pas confondre en comparant l'engagé régional de l'une à
# l'enveloppe nationale de l'autre. Arbitrage utilisateur du 2026-08-26 (commentaire #95) :
# la vue par région du PON/IEJ (carte, engagé sans taux) reste une évolution possible, pas
# faite ici — la donnée est prête (`regions_modernes`), pas câblée à l'écran.
#
# Mayotte (`PO Mayotte`) n'a pas de PO FSE État séparé dans l'Accord (contrairement à
# Guyane/Martinique/Réunion, chacune avec son propre `SFOP00x`) : son engagé PON FSE se
# compare à la ligne FSE du programme combiné `2014FR16M2OP012`, seule dotation FSE que
# porte Mayotte dans `reference/programmes_2014_2020.py` — vérifié dans l'Accord p.171
# (table 1.6), aucune autre ligne « Mayotte Etat » n'existe.
REGIONS_PON_FSE_2014_2020 = {
    "Programme Opérationnel National FSE": None,
    "Programme Opérationnel IEJ": None,
    "PO réunion": "La Réunion",
    "PO Guadeloupe": "Guadeloupe",
    "PO Martinique": "Martinique",
    "PO Guyane": "Guyane",
    "PO Mayotte": "Mayotte",
}

MENTION_PON_FSE_REGIONAL = Mention(
    resume=(
        "**Le FSE État de ce territoire vient d'un second fichier**, le programme "
        "opérationnel national FSE : compté dans les totaux et le taux, pas dans la "
        "courbe de trajectoire."
    ),
    detail=(
        "**Le FSE État de ce territoire vient d'un second fichier**, le programme "
        "opérationnel national FSE (hors Synergie) : son PO FSE État propre à ce "
        "territoire, fusionné aux opérations Synergie affichées ici. Ce fichier ne porte "
        "pas de date de programmation : ses opérations comptent dans les totaux et le "
        "taux de consommation ci-dessous, mais **pas** dans la courbe de trajectoire, qui"
        " n'affiche donc que la part Synergie de l'engagé."
    ),
)

MENTION_PON_FSE_NATIONAL = Mention(
    resume=(
        "**Ce périmètre inclut le programme opérationnel national FSE et le PO IEJ "
        "national**, comparés à leur dotation nationale unique ; ils ne figurent pas dans"
        " la courbe de trajectoire."
    ),
    detail=(
        "**Ce périmètre inclut le programme opérationnel national FSE et le PO IEJ "
        "national** (hors Synergie) : leur dotation dans l'Accord de partenariat est une "
        "ligne nationale unique, comparée ici à l'ensemble de leur engagé plutôt qu'à une"
        " part par région — même si beaucoup de leurs opérations ont, individuellement, "
        "une région d'exécution connue. Ce fichier ne porte pas de date de programmation "
        ": ses opérations comptent dans les totaux et le taux de consommation ci-dessous,"
        " mais **pas** dans la courbe de trajectoire."
    ),
)


# Enveloppe -> fonds qui l'absorbe quand aucune opération du périmètre ne porte son
# libellé. Constaté sur l'extraction Synergie : **seuls les quatre DROM** (Guadeloupe,
# La Réunion, Martinique, Mayotte) étiquettent leurs opérations `FEDER REACT-EU` ; en
# métropole les mêmes opérations sont rangées sous `FEDER`.
#
# La lecture des chiffres ne laisse guère de doute : en métropole le FEDER engagé dépasse
# son enveloppe de 30 à 90 % (Île-de-France 187 %, Hauts-de-France 134 %) et l'excédent
# vaut à peu près la maquette REACT-EU de la région (Occitanie : 204 M€ d'excédent pour
# 199 M€ de maquette) ; dans les DROM il colle à son enveloppe (103 à 120 %) pendant que
# le libellé REACT-EU en porte 100 à 106 %.
#
# Garder les deux enveloppes séparées afficherait donc, en métropole, une carte REACT-EU
# à 0 % — que le rapport d'évaluation ANCT dément (86,5 % de taux de certification moyen)
# — et un FEDER mécaniquement gonflé. La règle appliquée est donc la même que pour le
# REACT-EU FSE, qui n'a de libellé nulle part : **une enveloppe rejoint le fonds qui porte
# ses opérations ; sans libellé pour la porter, elle rejoint son fonds d'origine.**
FUSIONS_ENVELOPPES_SANS_LIBELLE = {"FEDER REACT-EU": "FEDER"}

MENTION_REACT_EU_FONDU = (
    "Sur ce périmètre, les opérations **FEDER REACT-EU** ne portent pas de libellé de fonds "
    "distinct dans l'extraction Synergie — seuls les DROM en ont un. Sa maquette est donc "
    "comptée avec l'enveloppe FEDER, puisque c'est là que se trouvent les opérations "
    "correspondantes. Les distinguer afficherait un REACT-EU à 0 % et un FEDER gonflé "
    "d'autant."
)

# Taux de consommation REACT-EU indépendant des opérations Synergie (issue #96) : quand le
# fonds est fondu (mention ci-dessus), c'est la seule source qui donne un taux REACT-EU sur
# ce périmètre. Le dire à côté du taux calculé, jamais à sa place — la provenance et la date
# d'arrêté diffèrent (voir MENTION_PROVENANCE_ENVELOPPES).
MENTION_REACT_EU_TAUX_REFERENCE = (
    "Taux de référence ANCT, indépendant des opérations Synergie (rapport d'évaluation "
    "REACT-EU, certification au 24/09/2024) : {detail}."
)


def fusionner_enveloppes_sans_libelle(enveloppes, fonds_engages):
    """Regroupe les enveloppes dont aucun libellé de fonds ne porte d'opération ici.

    `enveloppes` : {fonds: montant}. `fonds_engages` : les libellés de fonds réellement
    présents dans les opérations du périmètre. Renvoie (enveloppes, fonds_fusionnés) —
    le second pour pouvoir dire à l'écran ce qui a été regroupé, plutôt que de le faire
    en silence.

    Ne fusionne que si le fonds d'accueil existe côté enveloppes : sinon la maquette
    disparaîtrait dans un fonds qui n'a pas de dotation, au lieu d'être visible.
    """
    resultat = dict(enveloppes)
    fusionnes = []
    for fonds, accueil in FUSIONS_ENVELOPPES_SANS_LIBELLE.items():
        if fonds in resultat and fonds not in fonds_engages and accueil in resultat:
            resultat[accueil] += resultat.pop(fonds)
            fusionnes.append(fonds)
    return resultat, fusionnes


PERIMETRE_FUSION = "_perimetre_fusion"


def fusionner_ensemble_national_2014_2020(ops_synergie, ops_hors_synergie_par_region, ops_pon_fse):
    """Fusion des six sources 2014-2020 en un seul DataFrame, chaque opération taguée de
    son périmètre final (`PERIMETRE_FUSION` : une région, ou `'national'`) — jumeau Python de
    la vue SQL `v_perimetre_2014_2020` (`metabase/init/04_periode_2014_2020.sql`), pour le
    périmètre agrégé « Ensemble national » de cette page (arbitrage Phase 4, issue #121).

    Reproduit les deux mêmes règles que la fusion SQL :
      - **substitution** : Bretagne, Normandie et Nouvelle-Aquitaine lisent leur fichier
        régional propre (`ops_hors_synergie_par_region`, dict {région: DataFrame}, déjà
        normalisé et filtré par fonds par l'appelant) et ignorent leurs quelques lignes
        Synergie marginales — une région dont le fichier n'a pas pu être chargé (gitignoré,
        CI) n'est PAS dans ce dict : ses lignes Synergie restent alors incluses, en repli,
        plutôt que silencieusement perdues ;
      - **addition** : le PON FSE (`ops_pon_fse`, DataFrame déjà filtré par fonds) s'ajoute,
        routé par `REGIONS_PON_FSE_2014_2020` (programme, pas la région portée par chaque
        ligne).

    Les opérations **interrégionales** de Synergie n'y figurent pas — même choix que la vue
    SQL, pour rester concordant avec elle (Phase 4) : ni région ni volet national à proprement
    parler, leur total reste affiché séparément (page 5, section KPI) plutôt qu'assimilé à
    l'un ou l'autre.
    """
    regions_substituees = set(ops_hors_synergie_par_region)
    synergie_filtre = ops_synergie[~ops_synergie["is_interregional"]].copy()
    perimetre = pd.Series("", index=synergie_filtre.index)
    perimetre[synergie_filtre["is_national"]] = "national"
    mono = synergie_filtre["regions_modernes"].apply(
        lambda r: isinstance(r, list) and len(r) == 1
    )
    mono_region = synergie_filtre["regions_modernes"].apply(
        lambda r: r[0] if isinstance(r, list) and len(r) == 1 else ""
    )
    non_substitue = mono & ~mono_region.isin(regions_substituees) & ~synergie_filtre["is_national"]
    perimetre[non_substitue] = mono_region[non_substitue]
    synergie_filtre = synergie_filtre[perimetre != ""]
    synergie_filtre = synergie_filtre.assign(**{PERIMETRE_FUSION: perimetre[perimetre != ""]})

    parts = [synergie_filtre]
    for region, df_region in ops_hors_synergie_par_region.items():
        if not df_region.empty:
            parts.append(df_region.assign(**{PERIMETRE_FUSION: region}))

    if not ops_pon_fse.empty:
        perimetre_pon = ops_pon_fse["Libellé Programme"].map(REGIONS_PON_FSE_2014_2020).fillna("national")
        parts.append(ops_pon_fse.assign(**{PERIMETRE_FUSION: perimetre_pon}))

    if not parts:
        return pd.DataFrame()
    return pd.concat(parts, ignore_index=True)


# Périmètres agrégés du sélecteur de la page 2014-2020 ; les autres valeurs du sélecteur
# sont des régions.
ENSEMBLE_NATIONAL = "Ensemble national"
VOLET_NATIONAL = "Volet national"
INTERREGIONAL = "Interrégional"

# Fichiers régionaux qui ne nomment leurs programmes que par code CCI (issue #95, étape 1) :
# seuls ceux-là passent par `appliquer_libelles_programmes`. Un ensemble explicite plutôt
# qu'une traduction appliquée à tous : un libellé d'une autre source qui coïnciderait avec
# une clé de la table serait réécrit sans raison.
REGIONS_PROGRAMMES_EN_CODE_CCI = frozenset({"Nouvelle-Aquitaine"})


def normaliser_fichiers_hors_synergie(fichiers, libelles_programmes):
    """{région: opérations normalisées, tous fonds} pour les fichiers régionaux chargés.

    `fichiers` : {région: données chargées, ou None si le fichier est absent du poste}
    (gitignoré, CI sur clone nu). Une région sans fichier n'a **pas de clé** dans le
    résultat : c'est cette absence qui la fait retomber sur Synergie, dans la page comme
    dans `fusionner_ensemble_national_2014_2020`. Tous fonds confondus : la page a besoin
    aussi des dossiers sans fonds renseigné, que le filtre Fonds écarterait.

    Une seule normalisation par fichier — la page en faisait trois (#157, D2)."""
    normalises = {}
    for region, source in REGIONS_SUBSTITUEES_2014_2020.items():
        fichier = fichiers.get(region)
        if fichier is None:
            continue
        ops = normaliser_operations(fichier["operations"], source)
        if region in REGIONS_PROGRAMMES_EN_CODE_CCI:
            ops = appliquer_libelles_programmes(ops, libelles_programmes)
        normalises[region] = ops
    return normalises


def router_pon_fse(ops_pon_fse, perimetre):
    """Opérations du fichier PON FSE qui reviennent à ce périmètre, par programme
    (`REGIONS_PON_FSE_2014_2020`) et non par la région portée par chaque ligne : les
    programmes nationaux au Volet national, chaque PO FSE État à sa région DROM, rien
    ailleurs (#95, point 3)."""
    if ops_pon_fse.empty:
        return ops_pon_fse
    region_du_programme = ops_pon_fse["Libellé Programme"].map(REGIONS_PON_FSE_2014_2020.get)
    if perimetre == VOLET_NATIONAL:
        return ops_pon_fse[region_du_programme.isna()]
    return ops_pon_fse[region_du_programme == perimetre]


def operations_perimetre_2014_2020(perimetre, ops_synergie, ops_hors_synergie_par_region, ops_pon_fse):
    """Opérations d'un périmètre du sélecteur de la page 2014-2020 (sortie de la page, #157).

    Les trois sources d'opérations sont déjà normalisées et filtrées par fonds par
    l'appelant ; `ops_hors_synergie_par_region` n'a de clé que pour les fichiers chargés
    (voir `normaliser_fichiers_hors_synergie`).

    - « Ensemble national » : fusion des six sources (`fusionner_ensemble_national_2014_2020`).
    - « Volet national » : lignes nationales de Synergie + programmes nationaux du PON FSE.
    - « Interrégional » : lignes flaguées interrégionales de Synergie — champ région
      multi-valué ou l'un des cinq programmes interrégionaux, sortis du Volet national
      depuis #77. Le PON FSE n'y va jamais.
    - une région à fichier propre (#68) : ce fichier seul, qui ne couvre que ce périmètre
      par construction ; ses lignes Synergie marginales sont ignorées.
    - toute autre région : même découpage que la Vue Régionale 2021-2027 — lignes
      mono-région, hors interrégional et national, sinon une opération serait comptée dans
      plusieurs totaux censés s'additionner —, plus son PO FSE État pour les cinq DROM."""
    if perimetre == ENSEMBLE_NATIONAL:
        return fusionner_ensemble_national_2014_2020(ops_synergie, ops_hors_synergie_par_region, ops_pon_fse)
    if perimetre == INTERREGIONAL:
        return ops_synergie[ops_synergie["is_interregional"]]
    if perimetre in ops_hors_synergie_par_region:
        return ops_hors_synergie_par_region[perimetre]

    if perimetre == VOLET_NATIONAL:
        ops = ops_synergie[ops_synergie["is_national"]]
    else:
        ops = ops_synergie[
            ops_synergie["regions_modernes"].apply(lambda r: r == [perimetre])
            & ~ops_synergie["is_interregional"]
            & ~ops_synergie["is_national"]
        ]
    ops_pon_fse_perimetre = router_pon_fse(ops_pon_fse, perimetre)
    # Le Volet national est toujours réindexé, une région seulement si le PON FSE y ajoute
    # des lignes : comportement de la page avant extraction, conservé tel quel.
    if ops_pon_fse_perimetre.empty and perimetre != VOLET_NATIONAL:
        return ops
    return pd.concat([ops, ops_pon_fse_perimetre], ignore_index=True)


def ventiler_par_region_d_execution(ops, montant_col=MONTANT_UE):
    """Montant et nombre d'opérations par région d'exécution (`regions_modernes`), et nombre
    d'opérations sans région — pour la ventilation régionale du PON FSE et de l'IEJ national,
    rattachés au Volet national mais dont chaque opération porte sa région (#102).

    Une opération multi-régions compte dans chacune. `count` ne compte que les montants
    renseignés, un montant manquant vaut 0 dans la somme : comportement de la page avant
    extraction (#157), conservé tel quel."""
    par_region = (
        # dropna=True : une liste vide ou absente explose en NaN, écarté ici et compté à part.
        ops.explode("regions_modernes")
        .groupby("regions_modernes", dropna=True)
        .agg(montant_ue_total=(montant_col, lambda x: x.fillna(0).sum()), count=(montant_col, "count"))
        .to_dict("index")
    )
    nb_sans_region = int(ops["regions_modernes"].apply(lambda r: not isinstance(r, list) or len(r) == 0).sum())
    return par_region, nb_sans_region


def taux_reference_react_eu(detail_programmes, cle_enveloppe, fonds_selectionnes):
    """Part justifiée des maquettes REACT-EU (évaluation ANCT), par fonds : un taux de
    référence indépendant des opérations Synergie (#96).

    Filtré sur les fonds **sélectionnés** et non sur les fonds rapprochables : c'est pour le
    FEDER REACT-EU fondu en métropole (MENTION_REACT_EU_FONDU) que la référence compte le
    plus. `detail_programmes` : programme_detail_2014_2020.json ; un périmètre sans maquette
    transcrite donne {}."""
    brut = detail_programmes["react_eu"].get(cle_enveloppe, {})
    justifie = detail_programmes["react_eu_justifie"].get(cle_enveloppe, {})
    return {f: justifie[f] / brut[f] for f in brut if f in justifie and f in fonds_selectionnes}


def regions_couvertes_par_programme(ops, table_reference):
    """{libellé de programme: régions couvertes} pour le périmètre Interrégional.

    D'abord la table de référence des cinq massifs et bassins (`regions_interregional` de
    programme_detail_2014_2020.json) ; à défaut, l'union triée des `regions_modernes` des
    opérations — cas d'une opération dont le champ région liste plusieurs régions sous un
    autre programme (#71, #77 : même flag `is_interregional` pour deux causes)."""
    par_operations = ops.groupby("Libellé Programme")["regions_modernes"].agg(
        lambda listes: sorted({r for regions in listes for r in (regions or [])})
    )
    return {libelle: table_reference.get(libelle) or regions for libelle, regions in par_operations.items()}


def enveloppes_ensemble_national_2014_2020(fonds_engages_par_perimetre, totaux_2014_2020):
    """Enveloppes programmées agrégées au national — jumeau Python du mart dbt `enveloppes_2014_2020`,
    pour le pilotage du périmètre « Ensemble national » (arbitrage Phase 4, issue #121).

    `totaux_2014_2020` : sortie de `load_programme_totals_2014_2020()`, `{périmètre: {fonds:
    montant}}` (une région, ou `'national'`). `fonds_engages_par_perimetre` : `{périmètre:
    {fonds engagés sur ce périmètre}}`, typiquement dérivé de
    `fusionner_ensemble_national_2014_2020` (`PERIMETRE_FUSION`).

    La fusion FEDER REACT-EU -> FEDER (`fusionner_enveloppes_sans_libelle`) se décide
    **périmètre par périmètre**, avant de sommer — pas l'inverse : les DROM gardent leurs deux
    lignes (#96) parce que CE périmètre porte des opérations `FEDER REACT-EU`, une information
    qui disparaîtrait si l'enveloppe nationale était sommée d'abord et fusionnée ensuite.

    Retourne `(enveloppes, fonds_fusionnes)` — même forme que `fusionner_enveloppes_sans_libelle`,
    pour que l'appelant affiche `MENTION_REACT_EU_FONDU` sur le même test qu'un périmètre
    simple. `fonds_fusionnes` porte ici les fonds fusionnés sur **au moins un** périmètre : la
    métropole fusionne, les DROM ne fusionnent pas (ils portent des opérations `FEDER REACT-EU`
    en propre), et l'agrégat nnational doit signaler qu'une fusion a bien eu lieu quelque part.
    """
    enveloppes = defaultdict(float)
    fonds_fusionnes = set()
    for perimetre, enveloppe in totaux_2014_2020.items():
        fusionnee, fusionnes_ici = fusionner_enveloppes_sans_libelle(
            enveloppe, fonds_engages_par_perimetre.get(perimetre, set())
        )
        fonds_fusionnes.update(fusionnes_ici)
        for fonds, montant in fusionnee.items():
            enveloppes[fonds] += montant
    return dict(enveloppes), sorted(fonds_fusionnes)


def pilotage_disponible(perimetre):
    """Le pilotage a-t-il un sens sur ce périmètre ?

    Jusqu'à #95 (point 3), les deux périmètres agrégés de la page (« Ensemble national » et
    « Volet national ») en étaient exclus par construction — aucun n'avait d'engagé fusionné
    à opposer à une enveloppe. PON FSE (Volet national) puis la fusion des trois régions
    hors-Synergie et de PON FSE (Ensemble national, `fusionner_ensemble_national_2014_2020`,
    arbitrage Phase 4, #121) ont comblé la pièce qui manquait à chacun : aucun périmètre
    agrégé n'en est plus exclu par construction. `PERIMETRES_SANS_PILOTAGE` reste le seul
    levier (vide aujourd'hui) pour une future exclusion, région ou agrégat.
    """
    return perimetre not in PERIMETRES_SANS_PILOTAGE


MENTION_REGION_MIXTE = (
    "Cette région réunit des anciennes régions de **catégories différentes**. Les "
    "programmes 2014-2020 étaient bâtis par ancienne région, chacun d'une seule catégorie : "
    "le plafond dépend donc de l'ancienne région dont relève l'opération, information que le "
    "fichier ne porte pas. D'où une **fourchette** plutôt qu'un plafond unique — une moyenne "
    "pondérée supposerait les dotations par programme, non transcrites à ce jour."
)


def capacites(periode):
    """Ce que la période permet d'afficher. Lève sur une période inconnue plutôt
    que de renvoyer un dictionnaire vide : tout serait masqué en silence, et la
    page paraîtrait simplement pauvre au lieu de signaler l'erreur."""
    if periode not in CAPACITES:
        raise KeyError(f"Période inconnue : {periode!r} (connues : {sorted(CAPACITES)})")
    return CAPACITES[periode]


def libelle_montant(periode):
    """Libellé à afficher pour le montant UE, propre à la période."""
    return LIBELLES_MONTANT.get(periode, MONTANT_UE)


def absences_expliquees(periode):
    """Explications des blocs retirés de la page, dans l'ordre de
    `EXPLICATIONS_ABSENCES`, pour les seules capacités que la période n'a pas."""
    capa = capacites(periode)
    return [texte for capacite, texte in EXPLICATIONS_ABSENCES.items() if not capa[capacite]]


def _taux(montant_ue, depenses):
    """Part du financement UE dans les dépenses éligibles, ou None.

    None plutôt que 0 quand les dépenses sont absentes ou nulles : un taux de 0
    se lirait comme une opération financée à 0 % par l'UE, ce qui est une
    information, alors qu'on n'en a aucune. Les fonctions aval (`compute_*`,
    `detect_*`) écartent déjà les valeurs manquantes."""
    if not isinstance(montant_ue, (int, float)) or not isinstance(depenses, (int, float)):
        return None
    if not depenses or depenses != depenses:  # 0, ou NaN
        return None
    return montant_ue / depenses


def normaliser_operations(df, source):
    """Opérations aux libellés canoniques du dashboard.

    `source` est une clé de `RENOMMAGES` (`SOURCE_2021_2027`, `SOURCE_SYNERGIE_2014_2020`,
    `SOURCE_NORMANDIE_2014_2020`, `SOURCE_NOUVELLE_AQUITAINE_2014_2020`) — pas une période :
    plusieurs fichiers d'une même période peuvent avoir des libellés différents (#68, #95).
    `PERIODE_2014_2020` vaut la même chaîne que `SOURCE_SYNERGIE_2014_2020` : le fichier
    Synergie reste utilisable indifféremment sous l'un ou l'autre nom.

    Trois transformations, et rien d'autre — aucune valeur n'est inventée :

    - les colonnes équivalentes sont **renommées** (`RENOMMAGES`) ;
    - le taux de cofinancement est **toujours recalculé** (montant / dépenses),
      sauf pour 2021-2027 qui ne porte que le taux déclaré par le fichier (pas de
      colonne dépenses à comparer sur cette période, hors périmètre de #127) ;
    - pour les trois sources 2014-2020 qui déclarent aussi un taux dans leur
      fichier (Bretagne, Normandie, Nouvelle-Aquitaine), ce taux déclaré est
      conservé à part (`TAUX_COFINANCEMENT_DECLARE`) et comparé au taux
      recalculé : un écart de plus d'un point (`SEUIL_ECART_TAUX_DECLARE`) est
      signalé (`TAUX_COFINANCEMENT_DIVERGENT`), sans jamais faire foi à la place
      du taux recalculé — arbitrage Phase 4 (#127) : les deux mesures de la même
      opération ne concordaient pas systématiquement (8 opérations, 23,8 M€),
      et aucune des deux sources n'est plus légitime que l'autre a priori. Le
      taux recalculé reste la référence unique affichée et comparée aux
      plafonds réglementaires (homogène sur les six sources de la période, y
      compris Synergie et PON FSE qui n'ont pas de taux déclaré du tout) ; le
      déclaré n'est qu'un signal de qualité de source.

    Les colonnes qui n'ont pas d'équivalent (objectif stratégique, objectif
    spécifique, type d'intervention) ne sont **pas** créées : c'est `CAPACITES`
    qui dit à la page de ne pas les demander.
    """
    renommage = RENOMMAGES.get(source, {})
    if renommage:
        df = df.rename(columns=renommage)
    if TAUX_COFINANCEMENT not in df.columns:
        montant = pd.to_numeric(df.get(MONTANT_UE), errors="coerce")
        depenses = pd.to_numeric(df.get(DEPENSES), errors="coerce")
        df = df.assign(**{TAUX_COFINANCEMENT: montant / depenses.replace(0, float("nan"))})
    elif source == SOURCE_2021_2027:
        df = df.assign(**{TAUX_COFINANCEMENT: pd.to_numeric(df[TAUX_COFINANCEMENT], errors="coerce")})
    else:
        declare = pd.to_numeric(df[TAUX_COFINANCEMENT], errors="coerce")
        montant = pd.to_numeric(df.get(MONTANT_UE), errors="coerce")
        depenses = pd.to_numeric(df.get(DEPENSES), errors="coerce")
        recalcule = montant / depenses.replace(0, float("nan"))
        df = df.assign(**{
            TAUX_COFINANCEMENT: recalcule,
            TAUX_COFINANCEMENT_DECLARE: declare,
            TAUX_COFINANCEMENT_DIVERGENT: (
                declare.notna() & recalcule.notna()
                & ((declare - recalcule).abs() > SEUIL_ECART_TAUX_DECLARE)
            ),
        })
    return df
