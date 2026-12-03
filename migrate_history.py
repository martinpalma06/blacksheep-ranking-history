
import sqlite3
from pathlib import Path

DB_PATH = Path("data") / "blacksheep.db"

if not DB_PATH.exists():
    raise FileNotFoundError(
        f"No se encontró la base de datos: {DB_PATH}"
    )

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

try:
    with conn:
        # Nuevo esquema compatible con SQLite
        conn.execute("""
            CREATE TABLE IF NOT EXISTS captures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                captured_at TEXT NOT NULL,
                record_count INTEGER NOT NULL,
                source TEXT NOT NULL DEFAULT 'voobly'
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ranking_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                capture_id INTEGER NOT NULL,
                position INTEGER NOT NULL,
                player_name TEXT NOT NULL,
                player_id TEXT NOT NULL,
                ladder TEXT NOT NULL,
                rating INTEGER NOT NULL,
                wins INTEGER NOT NULL,
                losses INTEGER NOT NULL,
                streak INTEGER NOT NULL,
                FOREIGN KEY(capture_id)
                    REFERENCES captures(id) ON DELETE CASCADE,
                UNIQUE(capture_id, player_id, ladder)
            )
        """)

        # Evitar migrar dos veces la misma captura
        existente = conn.execute("""
            SELECT id FROM captures
            WHERE source = 'legacy_sqlite_capture_1'
        """).fetchone()

        if existente:
            print("La captura original ya estaba migrada.")
        else:
            captura = conn.execute("""
                SELECT id, fecha, cantidad_registros
                FROM capturas
                ORDER BY id
                LIMIT 1
            """).fetchone()

            if not captura:
                raise RuntimeError(
                    "No se encontró la captura histórica original."
                )

            old_id, fecha, cantidad = captura

            nueva_id = conn.execute("""
                INSERT INTO captures
                (captured_at, record_count, source)
                VALUES (?, ?, ?)
            """, (
                fecha,
                cantidad,
                "legacy_sqlite_capture_1"
            )).lastrowid

            registros = conn.execute("""
                SELECT posicion, jugador, jugador_id,
                       modalidad, puntaje, ganadas,
                       perdidas, racha
                FROM rankings
                WHERE captura_id = ?
                ORDER BY posicion
            """, (old_id,)).fetchall()

            if len(registros) != cantidad:
                raise RuntimeError(
                    f"Se esperaban {cantidad} registros, "
                    f"pero se encontraron {len(registros)}."
                )

            conn.executemany("""
                INSERT INTO ranking_records (
                    capture_id, position, player_name,
                    player_id, ladder, rating,
                    wins, losses, streak
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                (nueva_id, *registro)
                for registro in registros
            ])

            print("CAPTURA HISTÓRICA MIGRADA")
            print("ID nuevo:", nueva_id)
            print("Fecha original:", fecha)
            print("Registros:", len(registros))

    # Verificación final
    total = conn.execute("""
        SELECT COUNT(*)
        FROM ranking_records
        WHERE capture_id = (
            SELECT id FROM captures
            WHERE source = 'legacy_sqlite_capture_1'
        )
    """).fetchone()[0]

    print("\nVERIFICACIÓN:")
    print("Registros migrados:", total)

    if total != 38:
        raise RuntimeError("La verificación de los 38 registros falló.")

    print("MIGRACIÓN CORRECTA.")

finally:
    conn.close()
