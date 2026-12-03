
import re
import sqlite3
from pathlib import Path
from datetime import datetime

from playwright.sync_api import sync_playwright


# ============================================================
# CONFIGURACIÓN
# ============================================================

BASE = "https://blacksheep.voobly.com"
TEAM_ID = "5183550"

MODOS = {
    "RM - 1v1",
    "RM - Team Games"
}

TOTAL_PAGINAS = 7

DB_PATH = (
    Path(__file__).resolve().parent
    / "data"
    / "blacksheep.db"
)

CHROME_DEBUG_URL = "http://127.0.0.1:9222"


# ============================================================
# EXTRAER UNA PÁGINA
# ============================================================

def extraer_pagina(page, numero):
    tabla = page.locator("table").first
    filas = tabla.locator("tr")

    resultados = []

    for indice in range(1, filas.count()):
        fila = filas.nth(indice)
        celdas = fila.locator("td")

        if celdas.count() < 7:
            continue

        textos = [
            celdas.nth(i).inner_text().strip()
            for i in range(celdas.count())
        ]

        modo = textos[2]

        if modo not in MODOS:
            continue

        jugador = None
        jugador_id = None

        for enlace in fila.locator("a").all():
            href = enlace.get_attribute("href") or ""

            coincidencia = re.search(
                r"/profile/view/(\d+)$",
                href
            )

            if coincidencia:
                jugador = enlace.inner_text().strip()
                jugador_id = coincidencia.group(1)
                break

        if not jugador or not jugador_id:
            raise RuntimeError(
                f"No se pudo identificar un jugador "
                f"en la página {numero}."
            )

        try:
            rating = int(textos[3].replace(",", ""))
            wins = int(textos[4].replace(",", ""))
            losses = int(textos[5].replace(",", ""))
            streak = int(textos[6].replace(",", ""))

        except (ValueError, IndexError):
            raise RuntimeError(
                f"Estadísticas inválidas para {jugador} "
                f"en la página {numero}."
            )

        resultados.append({
            "position": (numero - 1) * 10 + indice,
            "player_name": jugador,
            "player_id": jugador_id,
            "ladder": modo,
            "rating": rating,
            "wins": wins,
            "losses": losses,
            "streak": streak
        })

    return resultados


# ============================================================
# NAVEGACIÓN Y EXTRACCIÓN COMPLETA
# ============================================================

def extraer():
    todos = []

    with sync_playwright() as p:

        print("\nConectando con Chrome...")

        browser = p.chromium.connect_over_cdp(
            CHROME_DEBUG_URL,
            timeout=30000
        )

        if not browser.contexts:
            raise RuntimeError(
                "No se encontró un contexto de Chrome."
            )

        context = browser.contexts[0]

        page = next(
            (
                tab for tab in context.pages
                if "teamratings" in tab.url
            ),
            None
        )

        if page is None:
            raise RuntimeError(
                "No se encontró la pestaña del ranking "
                "en Chrome."
            )

        print("Conexión establecida.")

        # Comenzar siempre desde la página 1.
        print("\nAbriendo primera página...")

        page.goto(
            f"{BASE}/teamratings",
            wait_until="domcontentloaded",
            timeout=45000
        )

        page.wait_for_timeout(4000)

        if "teamratings" not in page.url:
            raise RuntimeError(
                "Voobly redirigió fuera del ranking."
            )

        for numero in range(1, TOTAL_PAGINAS + 1):

            print(f"\n{'=' * 50}")
            print(f"LEYENDO PÁGINA {numero}")
            print("URL:", page.url)

            contenido = page.locator("body").inner_text()

            if "Ladder Statistics" not in contenido:
                raise RuntimeError(
                    f"No se detectó el ranking en la página "
                    f"{numero}. Comprueba Cloudflare."
                )

            registros = extraer_pagina(page, numero)

            if not registros:
                raise RuntimeError(
                    f"La página {numero} no devolvió "
                    "registros RM."
                )

            print("Registros RM:", len(registros))

            for r in registros:
                print(
                    f"  {r['player_name']:<22} "
                    f"| {r['ladder']:<18} "
                    f"| Rating: {r['rating']} "
                    f"| ID: {r['player_id']}"
                )

            todos.extend(registros)

            # Ir a la siguiente página.
            if numero < TOTAL_PAGINAS:

                siguiente_url = (
                    f"{BASE}/teamratings/index/games/"
                    f"ratings/team/{TEAM_ID}/{numero}"
                )

                print("\nNavegando a:", siguiente_url)

                page.goto(
                    siguiente_url,
                    wait_until="domcontentloaded",
                    timeout=45000
                )

                page.wait_for_timeout(2500)

                if "Ladder Statistics" not in (
                    page.locator("body").inner_text()
                ):
                    raise RuntimeError(
                        f"No se pudo cargar la página "
                        f"{numero + 1}. Comprueba Cloudflare."
                    )

        # No cerrar Chrome: pertenece al usuario.

    print("\nExtracción finalizada.")

    # ========================================================
    # VALIDACIONES
    # ========================================================

    claves = [
        (r["player_id"], r["ladder"])
        for r in todos
    ]

    if not todos:
        raise RuntimeError(
            "No se encontraron registros."
        )

    if len(claves) != len(set(claves)):
        duplicados = sorted({
            clave for clave in claves
            if claves.count(clave) > 1
        })

        raise RuntimeError(
            f"Se encontraron registros duplicados: "
            f"{duplicados}. No se guardará la captura."
        )

    print("\nVALIDACIÓN CORRECTA")
    print("Registros únicos:", len(todos))

    return todos


# ============================================================
# GUARDAR CAPTURA EN SQLITE
# ============================================================

def guardar(registros):

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"No existe la base de datos: {DB_PATH}"
        )

    fecha = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    with sqlite3.connect(DB_PATH) as conn:

        cursor = conn.cursor()

        # Crear captura.
        cursor.execute("""
            INSERT INTO captures (
                captured_at,
                record_count,
                source
            )
            VALUES (?, ?, ?)
        """, (
            fecha,
            len(registros),
            "voobly"
        ))

        capture_id = cursor.lastrowid

        # Guardar todos los registros.
        cursor.executemany("""
            INSERT INTO ranking_records (
                capture_id,
                position,
                player_name,
                player_id,
                ladder,
                rating,
                wins,
                losses,
                streak
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            (
                capture_id,
                r["position"],
                r["player_name"],
                r["player_id"],
                r["ladder"],
                r["rating"],
                r["wins"],
                r["losses"],
                r["streak"]
            )
            for r in registros
        ])

    print("\n" + "=" * 50)
    print("CAPTURA GUARDADA CORRECTAMENTE")
    print("=" * 50)
    print("ID:", capture_id)
    print("Fecha:", fecha)
    print("Registros:", len(registros))


# ============================================================
# EJECUCIÓN PRINCIPAL
# ============================================================

if __name__ == "__main__":

    print("=" * 50)
    print("BLACK SHEEP - RECOLECTOR LOCAL")
    print("=" * 50)

    print("Base de datos:", DB_PATH)

    try:

        datos = extraer()

        cantidad_1v1 = sum(
            r["ladder"] == "RM - 1v1"
            for r in datos
        )

        cantidad_team = sum(
            r["ladder"] == "RM - Team Games"
            for r in datos
        )

        print("\nRESUMEN DE EXTRACCIÓN")
        print("-" * 40)
        print("Total:", len(datos))
        print("RM 1v1:", cantidad_1v1)
        print("RM Team Games:", cantidad_team)

        guardar(datos)

    except Exception as error:

        print("\n" + "=" * 50)
        print("ERROR: NO SE GUARDÓ LA CAPTURA")
        print("=" * 50)
        print(error)
        raise
