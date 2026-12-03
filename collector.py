import os, re
from pathlib import Path
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from sqlalchemy import create_engine, text

BASE = "https://blacksheep.voobly.com"
TEAM_ID = "5183550"
MODES = {"RM - 1v1", "RM - Team Games"}
STATE = os.environ.get("VOOBLY_STATE_PATH", "/etc/secrets/voobly_state.json")

def db_url():
    url = os.environ["DATABASE_URL"]
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://") and "+psycopg" not in url:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url

def ensure_schema(engine):
    with engine.begin() as c:
        c.execute(text("""CREATE TABLE IF NOT EXISTS captures (
            id BIGSERIAL PRIMARY KEY, captured_at TIMESTAMPTZ NOT NULL,
            record_count INTEGER NOT NULL, source TEXT NOT NULL DEFAULT 'voobly')"""))
        c.execute(text("""CREATE TABLE IF NOT EXISTS ranking_records (
            id BIGSERIAL PRIMARY KEY, capture_id BIGINT NOT NULL REFERENCES captures(id) ON DELETE CASCADE,
            position INTEGER NOT NULL, player_name TEXT NOT NULL, player_id TEXT NOT NULL,
            ladder TEXT NOT NULL, rating INTEGER NOT NULL, wins INTEGER NOT NULL,
            losses INTEGER NOT NULL, streak INTEGER NOT NULL,
            UNIQUE(capture_id, player_id, ladder))"""))

def extract():
    if not Path(STATE).is_file():
        raise RuntimeError(f"Falta archivo de sesión autorizado: {STATE}")
    output = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(storage_state=STATE)
        page = context.new_page()
        for n in range(7):
            url = BASE + "/teamratings" if n == 0 else f"{BASE}/teamratings/index/games/ratings/team/{TEAM_ID}/{n}"
            response = page.request.get(url, timeout=45000)
            if response.status != 200:
                raise RuntimeError(f"HTTP {response.status} en página {n+1}")
            soup = BeautifulSoup(response.text(), "html.parser")
            table = next((t for t in soup.find_all("table")
                          if "Miembro" in t.get_text() and "Puntaje" in t.get_text()), None)
            if table is None:
                raise RuntimeError(f"No se encontró tabla en página {n+1}; sesión vencida o verificación requerida.")
            for tr in table.find_all("tr"):
                cells = tr.find_all("td")
                if len(cells) < 8:
                    continue
                profile = next((a for a in cells[1].find_all("a", href=True)
                                if re.search(r"profile/view/(\d+)", a["href"])), None)
                if not profile:
                    continue
                ladder = cells[2].get_text(" ", strip=True)
                if ladder not in MODES:
                    continue
                pid = re.search(r"profile/view/(\d+)", profile["href"]).group(1)
                vals = [int(cells[i].get_text(" ", strip=True).replace(",", "")) for i in (3,4,5,6)]
                output.append(dict(position=0, player_name=profile.get_text(" ", strip=True),
                                   player_id=pid, ladder=ladder, rating=vals[0],
                                   wins=vals[1], losses=vals[2], streak=vals[3]))
            print(f"Página {n+1}: extracción completada")
        browser.close()
    if not output:
        raise RuntimeError("Extracción vacía; no se guardará una captura.")
    keys = [(r["player_id"], r["ladder"]) for r in output]
    if len(keys) != len(set(keys)):
        raise RuntimeError("Hay duplicados por jugador/modalidad; captura cancelada.")
    for pos, row in enumerate(output, 1):
        row["position"] = pos
    return output

def save(rows):
    engine = create_engine(db_url(), pool_pre_ping=True)
    ensure_schema(engine)
    stamp = datetime.now(timezone.utc)
    with engine.begin() as c:
        capture_id = c.execute(text("""
            INSERT INTO captures(captured_at, record_count, source)
            VALUES(:stamp, :count, 'voobly') RETURNING id
        """), {"stamp": stamp, "count": len(rows)}).scalar_one()
        for r in rows:
            c.execute(text("""
                INSERT INTO ranking_records
                (capture_id, position, player_name, player_id, ladder, rating, wins, losses, streak)
                VALUES(:capture_id, :position, :player_name, :player_id, :ladder, :rating, :wins, :losses, :streak)
            """), {"capture_id": capture_id, **r})
    print(f"CAPTURA {capture_id}: {len(rows)} registros guardados a {stamp.isoformat()}")

if __name__ == "__main__":
    data = extract()
    print("Total extraído:", len(data))
    save(data)
