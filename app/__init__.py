"""VinciTasks : API de gestion de tâches (fil rouge du module CI/CD M1)."""
from flask import Flask

from app.config import Config
from app.db import init_db
from app.routes import bp


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    init_db(app)
    app.register_blueprint(bp)

    @app.after_request
    def en_tetes_securite(reponse):
        # Exigés par le DAST (PSSI R9) : appliqués à toutes les réponses, erreurs comprises
        reponse.headers["X-Content-Type-Options"] = "nosniff"
        reponse.headers["Content-Security-Policy"] = "default-src 'none'"
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    return app
