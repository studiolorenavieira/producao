"""Reposição: mesmo modelo em outra coleção vira linha nova em Lançamentos.
Uso: python3 tests/fluxo_reposicao.py index.html
"""
import sys, json, pathlib
from playwright.sync_api import sync_playwright
arq = pathlib.Path(sys.argv[1]).resolve()
LANC = [{"id": "m1", "modelo": "3550 - BLUSA SERENA", "colecao_original": "OUTUBRO / 2026", "colecao_atual": "OUTUBRO / 2026", "qtd_total": 42, "nome_exibicao": None}]
LOTES = [{"id": "l1", "modelo": "3550 - BLUSA SERENA", "colecao": "OUTUBRO / 2026", "qtd_enviada": 42},
         {"id": "l2", "modelo": "3550 - BLUSA SERENA", "colecao": "DEZEMBRO / 2026", "qtd_enviada": 52}]
GRUPOS = [{"lote_id": "l1", "quantidade": 42, "status": "OK"}, {"lote_id": "l2", "quantidade": 50, "status": "OK"}]
CORTES = [{"modelo": "3550 - BLUSA SERENA", "colecao": "OUTUBRO / 2026", "qtd_cortada": 42, "numero_corte": 10},
          {"modelo": "3550 - BLUSA SERENA", "colecao": "DEZEMBRO / 2026", "qtd_cortada": 52, "numero_corte": 20}]
posts = []
def rest(r):
    u, m = r.request.url, r.request.method
    if m == "POST" and "lanc_modelos" in u:
        body = json.loads(r.request.post_data); body = body if isinstance(body, list) else [body]
        for i, b in enumerate(body): b["id"] = f"n{len(LANC)+i}"; b.setdefault("nome_exibicao", None)
        posts.extend(body); LANC.extend(body)
        return r.fulfill(status=201, content_type="application/json", body=json.dumps(body))
    data = []
    if "lanc_modelos" in u:
        data = [x for x in LANC if "colecao_atual=eq." not in u or x["colecao_atual"] == "DEZEMBRO / 2026"]
    elif "lotes_faccao" in u: data = LOTES
    elif "grupos_peca" in u: data = GRUPOS
    elif "rest/v1/cortes" in u: data = CORTES
    r.fulfill(status=200, content_type="application/json", body=json.dumps(data))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1440, "height": 900})
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/auth/v1/token**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"access_token": "x"})))
    pg.route("**/rest/v1/**", rest); pg.route("**fonts.g*/**", lambda r: r.abort())
    pg.goto(arq.as_uri()); pg.fill("#login-email", "a@b.c"); pg.fill("#login-senha", "x"); pg.click("#btn-login"); pg.wait_for_timeout(500)
    pg.evaluate("P('lancamentos')"); pg.wait_for_timeout(300)
    pg.evaluate("abrirImpLanc()"); pg.wait_for_timeout(500)
    lista = pg.inner_text("#li-lista")
    assert "DEZEMBRO / 2026" in lista, "reposição de dezembro não apareceu na importação: " + lista
    pg.evaluate("confirmarImpLanc()"); pg.wait_for_timeout(500)
    assert len(posts) == 1 and posts[0]["colecao_original"] == "DEZEMBRO / 2026" and posts[0]["qtd_total"] == 50, posts
    # aba Relatórios → Custo da coleção separa os cortes por coleção de lançamento
    pg.evaluate("P('relatorios')"); pg.wait_for_timeout(500)
    pg.select_option("#rl-tipo", "custo"); pg.select_option("#rl-mes", "DEZEMBRO / 2026")
    pg.evaluate("RL.gerar()"); pg.wait_for_timeout(500)
    pg.wait_for_timeout(500); rel = pg.inner_text("#rl-res")
    assert "BLUSA SERENA\t52\t50\t" in rel and "94" not in rel and "92" not in rel, rel
    b.close()
if errs: print("ERROS JS:", errs); sys.exit(1)
print("OK — reposição importada como linha nova e relatório separado por coleção")
