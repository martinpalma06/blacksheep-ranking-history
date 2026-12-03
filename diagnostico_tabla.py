
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    context = browser.contexts[0]

    page = next(
        (tab for tab in context.pages if "teamratings" in tab.url),
        None
    )

    if page is None:
        print("No se encontró la pestaña del ranking.")
    else:
        print("URL:", page.url)
        print("TÍTULO:", page.title())

        tablas = page.locator("table")
        print("\nTABLAS ENCONTRADAS:", tablas.count())

        for t in range(tablas.count()):
            tabla = tablas.nth(t)
            filas = tabla.locator("tr")

            print(f"\n--- TABLA {t + 1}: {filas.count()} FILAS ---")

            for i in range(min(filas.count(), 5)):
                fila = filas.nth(i)

                print(f"\nFILA {i + 1}")
                print("TEXTO:", fila.inner_text())

                enlaces = fila.locator("a")
                for j in range(enlaces.count()):
                    a = enlaces.nth(j)
                    print(
                        "ENLACE:",
                        a.inner_text().strip(),
                        "|",
                        a.get_attribute("href")
                    )

        print("\n--- ENLACES DE PAGINACIÓN ---")

        enlaces = page.locator(
            'a[href*="/teamratings/index/games/ratings/team/5183550/"]'
        )

        for a in enlaces.all():
            print(a.inner_text().strip(), "|", a.get_attribute("href"))

    input("\nPresiona ENTER para terminar...")
