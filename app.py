
import os
from pathlib import Path

from flask import Flask, render_template, jsonify

from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    Column,
    Integer,
    Text,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    select,
    func,
)

from sqlalchemy.engine import URL


# ============================================================
# CONFIGURACIÓN
# ============================================================

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "blacksheep.db"


def db_url():
    """
    LOCAL:
        Utiliza data/blacksheep.db

    RENDER:
        Utiliza DATABASE_URL de PostgreSQL (Neon).
    """

    url = os.environ.get("DATABASE_URL")

    # SQLITE LOCAL
    if not url:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)

        return URL.create(
            "sqlite",
            database=str(DB_PATH)
        )

    # NORMALIZAR POSTGRESQL
    if url.startswith("postgres://"):
        url = url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )

    elif url.startswith("postgresql://"):
        url = url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    return url


DATABASE_URL = db_url()

es_sqlite = (
    isinstance(DATABASE_URL, URL)
    and DATABASE_URL.drivername == "sqlite"
) or (
    isinstance(DATABASE_URL, str)
    and DATABASE_URL.startswith("sqlite")
)


# ============================================================
# MOTOR DE BASE DE DATOS
# ============================================================

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args=(
        {"check_same_thread": False}
        if es_sqlite
        else {}
    )
)


# ============================================================
# ESTRUCTURA DE BASE DE DATOS
# ============================================================

metadata = MetaData()


captures = Table(
    "captures",
    metadata,

    Column(
        "id",
        Integer,
        primary_key=True,
        autoincrement=True
    ),

    Column(
        "captured_at",
        DateTime(timezone=True),
        nullable=False
    ),

    Column(
        "record_count",
        Integer,
        nullable=False
    ),

    Column(
        "source",
        Text,
        nullable=False,
        server_default="voobly"
    )
)


ranking_records = Table(
    "ranking_records",
    metadata,

    Column(
        "id",
        Integer,
        primary_key=True,
        autoincrement=True
    ),

    Column(
        "capture_id",
        Integer,
        ForeignKey(
            "captures.id",
            ondelete="CASCADE"
        ),
        nullable=False
    ),

    Column(
        "position",
        Integer,
        nullable=False
    ),

    Column(
        "player_name",
        Text,
        nullable=False
    ),

    Column(
        "player_id",
        Text,
        nullable=False
    ),

    Column(
        "ladder",
        Text,
        nullable=False
    ),

    Column(
        "rating",
        Integer,
        nullable=False
    ),

    Column(
        "wins",
        Integer,
        nullable=False
    ),

    Column(
        "losses",
        Integer,
        nullable=False
    ),

    Column(
        "streak",
        Integer,
        nullable=False
    ),

    UniqueConstraint(
        "capture_id",
        "player_id",
        "ladder",
        name="uq_capture_player_ladder"
    )
)


# ============================================================
# INICIALIZAR BASE DE DATOS
# ============================================================

def init_db():

    metadata.create_all(engine)

    print("Base de datos preparada.")
    print("Motor:", engine.dialect.name)

    if engine.dialect.name == "sqlite":
        print("Archivo:", DB_PATH)


# ============================================================
# CONSULTA COMPARTIDA DEL RANKING
# ============================================================

def get_ranking_data():

    with engine.connect() as conn:

        latest = conn.execute(
            select(
                captures.c.id,
                captures.c.captured_at,
                captures.c.record_count
            )
            .order_by(
                captures.c.captured_at.desc()
            )
            .limit(1)
        ).mappings().first()

        records = []

        if latest:

            records = conn.execute(
                select(
                    ranking_records.c.position,
                    ranking_records.c.player_name,
                    ranking_records.c.player_id,
                    ranking_records.c.ladder,
                    ranking_records.c.rating,
                    ranking_records.c.wins,
                    ranking_records.c.losses,
                    ranking_records.c.streak
                )
                .where(
                    ranking_records.c.capture_id == latest["id"]
                )
                .order_by(
                    ranking_records.c.position
                )
            ).mappings().all()

        total_captures = conn.execute(
            select(
                func.count()
            ).select_from(captures)
        ).scalar_one()

    return latest, records, total_captures


# ============================================================
# PÁGINA PRINCIPAL
# ============================================================

@app.route("/")
def index():

    latest, records, total_captures = get_ranking_data()

    return render_template(
        "index.html",
        latest=latest,
        records=records,
        total_captures=total_captures
    )


# ============================================================
# PÁGINA RANKING
# ============================================================

@app.route("/ranking")
def ranking():

    latest, records, total_captures = get_ranking_data()

    return render_template(
        "ranking.html",
        latest=latest,
        records=records,
        total_captures=total_captures,
        export_mode=None
    )


# ============================================================
# VISTAS DE EXPORTACION: MISMAS TABLAS DEL PORTAL
# ============================================================

@app.route("/ranking/imagen/<mode_slug>")
def ranking_image(mode_slug):

    modes = {
        "rm-1v1": "RM - 1v1",
        "team-games": "RM - Team Games"
    }

    export_mode = modes.get(mode_slug)

    if not export_mode:
        return "Modalidad no encontrada", 404

    latest, records, total_captures = get_ranking_data()

    if not latest or not records:
        return "Todavia no hay una captura disponible", 404

    return render_template(
        "ranking.html",
        latest=latest,
        records=records,
        total_captures=total_captures,
        export_mode=export_mode
    )


# ============================================================
# SECCIONES DEL PORTAL
# ============================================================

SECTIONS = {
    "torneos": {
        "title": "Torneos",
        "subtitle": "COMPETITION",
        "description": "Torneos, enfrentamientos y competencias de Black Sheep.",
        "number": "02"
    },

    "miembros": {
        "title": "Miembros",
        "subtitle": "THE BROTHERHOOD",
        "description": "Conoce a los integrantes de nuestra comunidad.",
        "number": "03"
    },

    "capitanes": {
        "title": "Capitanes",
        "subtitle": "LEADERSHIP",
        "description": "Organización y liderazgo de nuestro clan.",
        "number": "04"
    },

    "descargas": {
        "title": "Descargas",
        "subtitle": "RESOURCES",
        "description": "Archivos, herramientas y recursos para nuestros miembros.",
        "number": "05"
    },

    "noticias": {
        "title": "Noticias",
        "subtitle": "LATEST UPDATES",
        "description": "Novedades, anuncios y acontecimientos de Black Sheep.",
        "number": "06"
    }
}


@app.route("/<section>")
def portal_section(section):

    page = SECTIONS.get(section)

    if not page:
        return "Página no encontrada", 404

    return render_template(
        "section.html",
        page=page,
        current_section=section
    )


# ============================================================
# API: ÚLTIMA CAPTURA
# ============================================================

@app.route("/api/latest")
def api_latest():

    with engine.connect() as conn:

        latest = conn.execute(
            select(
                captures.c.id,
                captures.c.captured_at,
                captures.c.record_count
            )
            .order_by(
                captures.c.captured_at.desc()
            )
            .limit(1)
        ).mappings().first()

        if not latest:

            return jsonify({
                "capture": None,
                "records": []
            })

        rows = conn.execute(
            select(
                ranking_records.c.position,
                ranking_records.c.player_name,
                ranking_records.c.player_id,
                ranking_records.c.ladder,
                ranking_records.c.rating,
                ranking_records.c.wins,
                ranking_records.c.losses,
                ranking_records.c.streak
            )
            .where(
                ranking_records.c.capture_id == latest["id"]
            )
            .order_by(
                ranking_records.c.position
            )
        ).mappings().all()

    return jsonify({
        "capture": dict(latest),
        "records": [
            dict(row)
            for row in rows
        ]
    })


# ============================================================
# API: HISTORIAL DE UN JUGADOR
# ============================================================

@app.route("/api/history/<player_id>")
def player_history(player_id):

    with engine.connect() as conn:

        rows = conn.execute(
            select(
                captures.c.captured_at,
                ranking_records.c.ladder,
                ranking_records.c.rating,
                ranking_records.c.wins,
                ranking_records.c.losses,
                ranking_records.c.streak,
                ranking_records.c.position
            )
            .select_from(
                ranking_records.join(
                    captures,
                    ranking_records.c.capture_id == captures.c.id
                )
            )
            .where(
                ranking_records.c.player_id == player_id
            )
            .order_by(
                captures.c.captured_at
            )
        ).mappings().all()

    return jsonify([
        dict(row)
        for row in rows
    ])


# ============================================================
# INICIO
# ============================================================

init_db()


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(
            os.environ.get("PORT", 10000)
        ),
        debug=False
    )
