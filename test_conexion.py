
from playwright.sync_api import sync_playwright

print("Conectando con Chrome...")

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp(
        "http://127.0.0.1:9222",
        timeout=30000
    )

    print("CONEXION ESTABLECIDA")

    context = browser.contexts[0]

    print("Pestañas:", len(context.pages))

    for i, page in enumerate(context.pages):
        print("\nPESTAÑA:", i)
        print("TITULO:", page.title())
        print("URL:", page.url)

    print("\nPRUEBA FINALIZADA")

    # No usar browser.close()
    # Al terminar el bloque, Playwright se detiene.
