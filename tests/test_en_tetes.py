"""Non-régression du DAST : les en-têtes de sécurité sont présents sur toutes les réponses."""

import pytest

ATTENDUS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'",
    "Cache-Control": "no-store",
}


@pytest.mark.parametrize(
    "methode, url",
    [
        ("get", "/health"),
        ("get", "/tasks"),
        ("get", "/tasks/search?q=a"),
        ("get", "/tasks/9999"),  # réponse d'erreur 404
        ("post", "/tasks"),  # réponse d'erreur 400 (titre manquant)
    ],
)
def test_en_tetes_de_securite(client, methode, url):
    reponse = getattr(client, methode)(url)
    for nom, valeur in ATTENDUS.items():
        assert reponse.headers.get(nom) == valeur, f"{nom} absent ou incorrect sur {url}"
