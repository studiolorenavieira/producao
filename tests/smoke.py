"""Smoke test: abre a página com o Supabase simulado e passa por todas as abas.
Uso: python3 tests/smoke.py novo/index.html
"""
import sys, json, pathlib
from playwright.sync_api import sync_playwright

PAGES = ["dash", "cortes", "faccoes", "acabamentos", "pagamentos", "relatorios", "lancamentos", "kanban", "pilotos", "consertos", "perdas"]
arq = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path("/tmp/shots"); out.mkdir(exist_ok=True)
erros = []

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, vp in [("desk", {"width": 1440, "height": 900}), ("cel", {"width": 390, "height": 844})]:
        pg = b.new_page(viewport=vp)
        pg.on("pageerror", lambda e: erros.append(f"{nome}: {e}"))
        pg.route("**/auth/v1/token**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"access_token": "x"})))
        pg.route("**/rest/v1/**", lambda r: r.fulfill(status=200, content_type="application/json", body="[]"))
        pg.route("**fonts.g*/**", lambda r: r.abort())
        pg.goto(arq.as_uri())
        pg.fill("#login-email", "teste@lv.com"); pg.fill("#login-senha", "x")
        pg.click("#btn-login"); pg.wait_for_timeout(500)
        assert not pg.is_visible("#login-screen"), "login não fechou"
        for page in PAGES:
            pg.evaluate(f"P('{page}')"); pg.wait_for_timeout(250)
            assert pg.is_visible(f"#pg-{page}"), f"{page} não abriu"
            if nome == "desk":
                n = pg.locator(".side .nb.active").count()
                assert n == 1, f"{page}: {n} itens ativos no menu"
            largura = pg.evaluate("document.documentElement.scrollWidth")
            assert largura <= vp["width"] + 1, f"{nome}/{page}: rolagem lateral ({largura}px)"
            pg.screenshot(path=str(out / f"{nome}-{page}.png"))
        if nome == "desk":
            pg.evaluate("toggleMenu()"); pg.wait_for_timeout(300)
            pg.screenshot(path=str(out / "desk-recolhido.png"))
        pg.close()
    b.close()

if erros:
    print("ERROS JS:\n" + "\n".join(erros)); sys.exit(1)
print("OK — todas as abas abriram sem erro")
