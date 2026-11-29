import logging
import os
import re
from pathlib import Path

from flask import Flask, jsonify, render_template
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .models import Student, db
from .routes import student_bp

# Codes couleur ANSI ajoutés par le serveur de développement dans le journal
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


def create_app():
    # Journalisation : dans le fichier logs/log.txt (bind mount ./logs)
    # ET dans la console (visible avec `docker compose logs flask_api`).
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(message)s",
        handlers=[
            logging.FileHandler("logs/log.txt", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    app = Flask(__name__)

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@postgres_db:5432/{os.getenv('POSTGRES_DB')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    # Délais courts : si PostgreSQL devient injoignable (test d'isolation de la
    # partie 7), le tableau de bord affiche « Indisponible » au bout de quelques
    # secondes au lieu de rester bloqué sur une connexion TCP morte.
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "connect_args": {"connect_timeout": 3, "tcp_user_timeout": 3000},
    }

    db.init_app(app)
    app.register_blueprint(student_bp)

    @app.route("/")
    def home():
        database_status = "Connecté"
        try:
            db.session.execute(text("SELECT 1"))
            students = Student.query.order_by(Student.id).all()
        except SQLAlchemyError:
            database_status = "Indisponible"
            students = []
            db.session.rollback()

        logging.info("Tableau de bord consulté")
        log_path = Path("logs/log.txt")
        log_lines = (
            log_path.read_text(encoding="utf-8", errors="replace").splitlines()
            if log_path.exists()
            else []
        )
        log_lines = [ANSI_ESCAPE.sub("", line) for line in log_lines[-10:]]

        return render_template(
            "index.html",
            service_status="Application Flask en ligne",
            database_status=database_status,
            students=students,
            log_lines=log_lines
        )

    @app.route("/api/status")
    def status():
        return jsonify({"status": "OK"})

    @app.route("/api/student-status")
    def student_status():
        return jsonify({"status": "ok", "message": "API Student Running"})

    @app.route("/api/user/<name>")
    def user(name):
        return jsonify({"name": name, "role": "student"})

    with app.app_context():
        db.create_all()

    return app
