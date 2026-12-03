
from playwright.sync_api import sync_playwright
from urllib.parse import urljoin

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    context = browser.contexts[0]

    # Elegir una sola pestaña del ranking
    page = next(
        (tab for tab in context.pages if "teamratings" in tab.url),
        None
    )

    if page is None:
        print("No se encontró la pestaña del ranking.")
    else:
        print("PAGINA ACTUAL:", page.url)

        # Comprobar que estamos viendo el ranking
        contenido = page.locator("body").inner_text()

        if "Ladder Statistics" not in contenido:
            print("La página no muestra el ranking.")
        else:
            # Obtener el enlace real a la página 2
            enlace = page.locator(
                'a[href*="/teamratings/index/games/ratings/team/5183550/1"]'
            ).first

            destino = urljoin(
                page.url,
                enlace.get_attribute("href")
            )

            print("\nENLACE PAGINA 2:", destino)
            print("\nAccediendo mediante el enlace real...")

            enlace.click()
            page.wait_for_load_state("domcontentloaded")
            page.wait_for_timeout(3000)

            print("\nTITULO:", page.title())
            print("URL ACTUAL:", page.url)

            contenido = page.locator("body").inner_text()

            if "Ladder Statistics" in contenido:
                print("\nPAGINA 2 DETECTADA CORRECTAMENTE")
                print(contenido[:3500])
            else:
                print("\nNO SE DETECTO EL RANKING EN PAGINA 2")
                print(contenido[:1500])

    input("\nPresiona ENTER para terminar...")
