from app import create_app

app = create_app()

if __name__ == "__main__":
    # Lancement local uniquement : pas de mode debug, pas d'écoute sur toutes les interfaces
    app.run(host="127.0.0.1", port=8000)
