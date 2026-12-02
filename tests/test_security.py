"""Tests de non-régression des failles corrigées (TP Jour 3, étape 9)."""
import runpy

import flask

YAML_MALVEILLANT = '!!python/object/apply:os.system ["echo test"]'


def _creer(client, *titres):
    for titre in titres:
        client.post("/tasks", json={"title": titre})


def test_recherche_injection_sql_ne_renvoie_rien(client):
    _creer(client, "Écrire le pipeline", "Relire la PR")
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_normale_fonctionne(client):
    _creer(client, "Écrire le pipeline", "Relire la PR")
    resp = client.get("/tasks/search", query_string={"q": "pipeline"})
    assert [t["title"] for t in resp.get_json()] == ["Écrire le pipeline"]


def test_import_yaml_objet_python_refuse(client):
    resp = client.post("/tasks/import", data=YAML_MALVEILLANT)
    assert resp.status_code == 400
    assert client.get("/tasks").get_json() == []


def test_import_yaml_valide_fonctionne(client):
    resp = client.post("/tasks/import", data="- tâche un\n- tâche deux\n")
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2


def test_serveur_dev_sans_debug_ni_toutes_interfaces(monkeypatch):
    appels = {}

    def faux_run(self, *args, **kwargs):
        appels.update(kwargs)

    monkeypatch.setattr(flask.Flask, "run", faux_run)
    runpy.run_path("wsgi.py", run_name="__main__")
    assert not appels.get("debug")
    assert appels.get("host") != "0.0.0.0"
