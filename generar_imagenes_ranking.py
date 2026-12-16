"""
Genera imágenes PNG usando las mismas tablas HTML/CSS del portal Black Sheep.
Chrome debe estar abierto con depuración remota en el puerto 9222.
"""

import os
from pathlib import Path
from datetime import datetime

from playwright.sync_api import sync_playwright


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "compartir"
PORTAL_URL = os.environ.get(
    "BLACKSHEEP_PORTAL_URL",
    "https://blacksheep-ranking.onrender.com"
).rstrip("/")
CHROME_DEBUG_URL = os.environ.get(
    "CHROME_DEBUG_URL",
    "http://127.0.0.1:9222"
)

EXPORTS = {
    "rm-1v1": "ranking_rm_1v1.png",
    "team-games": "ranking_team_games.png",
}


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("BLACK SHEEP - GENERADOR DE IMAGENES DEL RANKING")
    print("=" * 55)
    print("Portal:", PORTAL_URL)

    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(
            CHROME_DEBUG_URL,
            timeout=60000
        )

        if not browser.contexts:
            raise RuntimeError("Chrome no tiene un contexto disponible.")

        context = browser.contexts[0]
        page = context.new_page()
        page.set_viewport_size({
            "width": 1500,
            "height": 1100
        })

        try:
            for slug, filename in EXPORTS.items():
                url = f"{PORTAL_URL}/ranking/imagen/{slug}"
                print(f"\nGenerando {filename}...")

                response = page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=90000
                )

                if response is None or not response.ok:
                    status = response.status if response else "sin respuesta"
                    raise RuntimeError(
                        f"No se pudo abrir {url} (HTTP {status})."
                    )

                page.locator(".ranking-card").wait_for(
                    state="visible",
                    timeout=30000
                )

                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(800)

                card = page.locator(".ranking-card")
                destino = OUTPUT_DIR / filename
                card.screenshot(
                    path=str(destino),
                    animations="disabled"
                )

                print("Imagen creada:", destino)

        finally:
            page.close()
            # No cerrar Chrome: es el navegador del usuario.

    print("\n" + "=" * 55)
    print("IMAGENES GENERADAS CORRECTAMENTE")
    print("Carpeta:", OUTPUT_DIR)
    print("=" * 55)


if __name__ == "__main__":
    main()
