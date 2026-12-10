"""Légendes méthodologiques : une phrase visible, le détail dans un bloc repliable (issue #122).

Une légende longue se déclare comme une `Mention` : son résumé s'affiche à l'endroit
habituel (légende, encadré d'information ou d'avertissement), son détail dans un bloc
« Méthode » replié juste en dessous. Rien n'est retiré de l'écran, seulement replié.
Un texte court reste une simple chaîne, affichée telle quelle.
"""

import re
from typing import NamedTuple

TITRE_DETAIL = "Méthode"

# Au-delà, un texte affiché devient une Mention (relevé de #122 : 23 blocs de plus de
# 60 mots). Le résumé d'une Mention, lui, tient en une phrase.
SEUIL_TEXTE_LONG = 60
SEUIL_RESUME = 40


class Mention(NamedTuple):
    resume: str
    detail: str


def nombre_de_mots(texte):
    """Mots d'un texte affiché, gras Markdown et ponctuation exclus (mesure des seuils ci-dessus)."""
    return len(re.findall(r"[\w'’-]+", texte))


def afficher(texte, rendu=None):
    """Affiche une chaîne avec `rendu` (st.caption par défaut), ou une Mention en deux temps."""
    # Import local : `utils.periodes` déclare ses Mention et est importé par dbt/generer.py
    # et metabase/, dont les environnements n'ont pas Streamlit.
    import streamlit as st

    rendu = rendu or st.caption
    if isinstance(texte, Mention):
        rendu(texte.resume)
        with st.expander(TITRE_DETAIL):
            st.caption(texte.detail)
    else:
        rendu(texte)
