"""Légendes repliables (issue #122) : une phrase visible, le détail dans un bloc « Méthode ».

Deux choses à tenir :
- `afficher` rend une chaîne telle quelle, et une Mention en deux temps, sans rien perdre ;
- un texte affiché déclaré en constante ne redevient pas long sans être plié : au-delà de
  `SEUIL_TEXTE_LONG` mots, c'est une Mention, dont le résumé tient sous `SEUIL_RESUME`.
  Les exceptions forment une liste fermée, chacune avec sa raison.
"""

import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "dashboard"))

pytest.importorskip("streamlit", reason="dépendances du dashboard non installées")

from streamlit.testing.v1 import AppTest  # noqa: E402

from utils import periodes, pilotage  # noqa: E402
from utils.legendes import (  # noqa: E402
    SEUIL_RESUME,
    SEUIL_TEXTE_LONG,
    TITRE_DETAIL,
    Mention,
    nombre_de_mots,
)

EXCEPTIONS = {
    "MENTION_PROVENANCE_ENVELOPPES": "réserve à afficher en entier à côté du taux (AGENTS.md ; arbitrage #122 du 2026-12-11)",
    "MENTION_TAUX_DECLARE_DIVERGENT": "jamais affichée seule : toujours ajoutée au détail de MENTION_PLAFONDS_PERIODE",
}


def _rendre_info(texte):
    def script(texte):
        import streamlit as st

        from utils.legendes import afficher

        afficher(texte, st.info)

    return AppTest.from_function(script, args=(texte,)).run()


def test_une_chaine_s_affiche_telle_quelle_sans_bloc_replie():
    at = _rendre_info("Texte court.")
    assert [el.value for el in at.info] == ["Texte court."]
    assert len(at.expander) == 0


def test_une_mention_montre_son_resume_et_replie_son_detail():
    at = _rendre_info(Mention(resume="Résumé visible.", detail="Détail complet."))
    assert [el.value for el in at.info] == ["Résumé visible."]
    assert len(at.expander) == 1
    assert at.expander[0].label == TITRE_DETAIL
    assert [el.value for el in at.expander[0].caption] == ["Détail complet."]


def _textes_affiches_declares():
    for module in (periodes, pilotage):
        for nom, valeur in vars(module).items():
            if nom.isupper() and isinstance(valeur, str | Mention):
                yield f"{module.__name__}.{nom}", nom, valeur


def test_un_texte_affiche_long_est_plie():
    trop_longs = [
        (chemin, nombre_de_mots(valeur))
        for chemin, nom, valeur in _textes_affiches_declares()
        if not isinstance(valeur, Mention) and nom not in EXCEPTIONS and nombre_de_mots(valeur) > SEUIL_TEXTE_LONG
    ]
    assert not trop_longs, f"au-delà de {SEUIL_TEXTE_LONG} mots, déclarer une Mention : {trop_longs}"


def test_le_resume_d_une_mention_tient_en_une_phrase_courte():
    trop_longs = [
        (chemin, nombre_de_mots(valeur.resume))
        for chemin, _, valeur in _textes_affiches_declares()
        if isinstance(valeur, Mention) and nombre_de_mots(valeur.resume) > SEUIL_RESUME
    ]
    assert not trop_longs, f"résumé de plus de {SEUIL_RESUME} mots : {trop_longs}"


def test_les_exceptions_existent_encore():
    """Une exception dont la constante a disparu ou est devenue une Mention se retire."""
    declares = {nom: valeur for _, nom, valeur in _textes_affiches_declares()}
    for nom in EXCEPTIONS:
        assert nom in declares, nom
        assert not isinstance(declares[nom], Mention), nom
