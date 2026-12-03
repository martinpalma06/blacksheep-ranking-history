
from playwright.sync_api import sync_playwright
from urllib.parse import urljoin
import re
import json
import time

BASE = "https://blacksheep.voobly.com"
TEAM_ID = "5183550"

MODOS = {"RM - 1v1", "RM - Team Games"}


def extraer_pagina(page, numero_pagina):
    tablas = page.locator("table")

    if tablas.count() == 0:
        return []

    # La primera tabla contiene el ranking
    filas = tablas.nth(0).locator("tr")
    resultados = []

    for fila in filas.all():
        enlaces = fila.locator("a").all()

        jugador = None
        jugador_id = None
        modo = None

        for enlace in enlaces:
            texto = enlace.inner_text().strip()
            href = enlace.get_attribute("href") or ""

            # Identificar jugador por su perfil
            coincidencia = re.search(
                r"/profile/view/(\d+)$",
                href
            )

            if coincidencia and jugador is None:
                jugador = texto
                jugador_id = coincidencia.group(1)

            # Identificar modalidad por su enlace
            if texto in MODOS:
                modo = texto

        if not jugador or not jugador_id or not modo:
            continue

        # Extraer estadísticas de las celdas
        celdas = fila.locator("td")
        textos = [
            celdas.nth(i).inner_text().strip()
            for i in range(celdas.count())
        ]

        numeros = [
            texto for texto in textos
            if re.fullmatch(r"-?\d+", texto)
        ]

        if len(numeros) < 4:
            print("Fila incompleta:", jugador)
            continue

        resultados.append({
            "pagina": numero_pagina,
            "jugador": jugador,
            "id": jugador_id,
            "modo": modo,
            "puntaje": int(numeros[0]),
            "ganadas": int(numeros[1]),
            "perdidas": int(numeros[2]),
            "racha": int(numeros[3])
        })

    return resultados


with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp(
        "http://127.0.0.1:9222"
    )

    context = browser.contexts[0]

    page = next(
        (tab for tab in context.pages if "teamratings" in tab.url),
        None
    )

    if page is None:
        raise Exception("No se encontró la pestaña de Voobly.")

    todos = []

    for numero in range(7):
        print(f"\n{'=' * 35}")
        print(f"LEYENDO PÁGINA {numero + 1}")
        print("=" * 35)

        if numero == 0:
            url = BASE + "/teamratings"
        else:
            url = (
                f"{BASE}/teamratings/index/games/"
                f"ratings/team/{TEAM_ID}/{numero}"
            )

        if page.url.split("#")[0].rstrip("/") != url.rstrip("/"):
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(2000)

        contenido = page.locator("body").inner_text()

        if "Ladder Statistics" not in contenido:
            print("No se detectó el ranking.")
            print("Puede ser necesaria una verificación de Cloudflare.")
            break

        registros = extraer_pagina(page, numero + 1)

        print("Registros encontrados:", len(registros))

        for registro in registros:
            print(
                registro["jugador"],
                "|",
                registro["modo"],
                "|",
                registro["puntaje"]
            )

        todos.extend(registros)

        time.sleep(1)

    # Comprobar duplicados sin eliminarlos silenciosamente
    claves = [(r["id"], r["modo"]) for r in todos]
    duplicados = len(claves) - len(set(claves))

    print("\n" + "=" * 45)
    print("RESUMEN")
    print("=" * 45)

    print("Registros extraídos:", len(todos))
    print("RM 1v1:", sum(r["modo"] == "RM - 1v1" for r in todos))
    print("RM Team Games:", sum(r["modo"] == "RM - Team Games" for r in todos))
    print("Duplicados:", duplicados)

    with open(
        "ranking_extraido.json",
        "w",
        encoding="utf-8"
    ) as archivo:
        json.dump(todos, archivo, ensure_ascii=False, indent=4)

    print("\nArchivo generado: ranking_extraido.json")

    input("\nPresiona ENTER para terminar...")
