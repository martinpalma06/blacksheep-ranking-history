from pathlib import Path
from playwright.sync_api import sync_playwright

OUTPUT = Path("voobly_state.json")
URL = "https://blacksheep.voobly.com/teamratings"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto(URL, wait_until="domcontentloaded")

    print("\nInicia sesión manualmente con NiLizz.")
    print("Completa cualquier verificación que Voobly solicite.")
    print("Confirma que puedes ver el ranking del clan.")
    input("\nCuando el ranking esté visible, vuelve aquí y presiona ENTER... ")

    body = page.locator("body").inner_text()
    if "Estadisticas del Ranking" not in body and "Estídisticas del Ranking" not in body:
        print("No se detectó claramente la tabla del ranking.")
        print("No se guardará el estado. Revisa la página e inténtalo nuevamente.")
        browser.close()
        raise SystemExit(1)

    context.storage_state(path=str(OUTPUT))
    print(f"Estado de sesión guardado en: {OUTPUT.resolve()}")
    print("TRÁTALO COMO UNA CONTRASEÑA: no lo compartas ni lo subas a GitHub.")
    browser.close()
