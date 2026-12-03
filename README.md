# Black Sheep Ranking History

Starter Flask + HTML/CSS/JavaScript + PostgreSQL + Playwright.

## Arquitectura
- Web: Flask/Gunicorn.
- Recolector: Render Cron Job cada hora UTC.
- Datos: Render PostgreSQL compartido por ambos servicios.
- Voobly: Playwright headless usando un archivo de estado de sesión autorizado.

## Seguridad
No subas contraseñas, cookies ni `voobly_state.json` a GitHub. No pegues credenciales en el chat. Configura el archivo como Secret File del servicio Cron en Render. Cloudflare puede rechazar sesiones o tráfico de centros de datos; este proyecto no intenta eludir verificaciones. Si Voobly solicita una nueva verificación, el recolector falla sin guardar una captura vacía.

## Crear el estado de sesión autorizado

En tu PC, instala dependencias y Chromium:

```bash
pip install -r requirements.txt
playwright install chromium
python bootstrap_session.py
```

Se abrirá un navegador visible. Inicia sesión manualmente con NiLizz, completa las verificaciones legítimas que Voobly solicite y espera a ver el ranking del clan. El script guardará `voobly_state.json`.

Ese archivo contiene credenciales de sesión. No lo compartas por chat, no lo publiques y no lo incluyas en Git. Súbelo únicamente como Secret File al servicio Cron de Render.

## Despliegue
1. Sube estos archivos a un repositorio privado.
2. Crea un Blueprint en Render desde `render.yaml`.
3. Configura el Secret File `voobly_state.json` en el servicio Cron.
4. Ejecuta manualmente el Cron y revisa los logs antes de confiar en el horario automático.
5. El Cron `0 * * * *` se ejecuta al minuto 0 de cada hora UTC.

## Nota sobre la primera captura
La captura SQLite local no se elimina ni se modifica. Su migración a PostgreSQL se hará en un paso separado, después de validar una captura real en Render.
