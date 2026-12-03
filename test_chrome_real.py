
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")

    context = browser.contexts[0]

    # Usar la pestaña actual de Chrome
    page = context.pages[0]

    print("Abriendo ranking...")
    page.goto(
        "https://blacksheep.voobly.com/teamratings",
        wait_until="domcontentloaded"
    )

    print("\nCompleta la verificación de Cloudflare en Chrome.")
    input("Cuando veas el ranking de los jugadores, presiona ENTER aquí...")

    contenido = page.locator("body").inner_text()

    print("\nTITULO:", page.title())
    print("URL:", page.url)

    if "Ladder Statistics" in contenido or "Estadisticas del Ranking" in contenido:
        print("\nEXITO: RANKING DETECTADO")
        print(contenido[:5000])
    else:
        print("\nTODAVIA NO SE DETECTA EL RANKING")
        print(contenido[:2000])

    input("\nPresiona ENTER para terminar...")
