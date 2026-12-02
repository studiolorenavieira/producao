"""Teste do fluxo da piloto com um banco simulado em memória.
Uso: python3 tests/fluxo_pilotos.py novo/index.html
"""
import sys, json, uuid, pathlib, re
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright

BANCO = {"pilotos": [], "piloto_eventos": [], "consertos_ordens": [
    {"id": "o1", "numero_ordem": 51, "nome_cliente": "Ana Souza", "telefone": "62999990000", "peca": "Calça Monique 38", "descricao": "Barra 2 cm",
     "data_entrada": "2026-11-28", "data_retorno_previsto": "2026-12-05", "etapa": "pronto", "status": "retornada", "tem_custo": False, "valor": 0, "created_at": "2026-11-28"},
    {"id": "o2", "numero_ordem": 52, "nome_cliente": "Bia Lima", "telefone": "", "peca": "Vestido Maya M", "descricao": "Ajuste de cintura",
     "data_entrada": "2026-11-20", "data_retorno_previsto": "2026-11-27", "etapa": "no_conserto", "status": "aberta", "tem_custo": True, "valor": 25, "costureira_id": "c1", "created_at": "2026-11-20"}],
    "consertos_costureiras": [{"id": "c1", "nome": "Dona Rosa", "ativo": True, "chave_pix": "rosa@pix"}], "consertos_pagamentos": []}

def rest(route):
    req = route.request; u = urlparse(req.url); tab = u.path.split("/rest/v1/")[1]; q = parse_qs(u.query)
    linhas = BANCO.setdefault(tab, [])
    alvo = [r for r in linhas if "id" not in q or r["id"] == q["id"][0].replace("eq.", "")]
    if req.method == "GET":
        return route.fulfill(json=alvo)
    if req.method == "POST":
        novo = {"id": str(uuid.uuid4()), "created_at": "2026-12-02T12:00:%02d" % len(linhas), **json.loads(req.post_data)}
        linhas.append(novo); return route.fulfill(json=[novo])
    if req.method == "PATCH":
        for r in alvo: r.update(json.loads(req.post_data))
        return route.fulfill(json=alvo)
    if req.method == "DELETE":
        BANCO[tab] = [r for r in linhas if r not in alvo]
        if tab == "pilotos":
            BANCO["piloto_eventos"] = [e for e in BANCO["piloto_eventos"] if e["piloto_id"] not in [a["id"] for a in alvo]]
        return route.fulfill(status=204, body="")

erros = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1440, "height": 900})
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.route("**/auth/v1/token**", lambda r: r.fulfill(json={"access_token": "x"}))
    pg.route("**/rest/v1/**", rest)
    pg.goto(pathlib.Path(sys.argv[1]).resolve().as_uri())
    pg.fill("#login-email", "t@lv.com"); pg.fill("#login-senha", "x"); pg.click("#btn-login"); pg.wait_for_timeout(300)
    pg.evaluate("P('pilotos')"); pg.wait_for_timeout(300)

    # novo modelo, com data retroativa (lançado atrasado)
    pg.click("text=+ Novo modelo")
    pg.fill("#pl-n-ref", "3745"); pg.fill("#pl-n-nome", "vestido luna"); pg.fill("#pl-n-pilotista", "Marta")
    pg.fill("#pl-n-data", "2026-11-20"); pg.click("#pl-n-btn"); pg.wait_for_timeout(300)
    assert pg.locator("#pl-quadro .kb-card").count() == 1
    assert "parada" in pg.inner_text("#pl-quadro"), "devia acender alerta (12 dias na pilotista)"

    def passo(botao, data, obs=""):
        pg.click(f"#pl-quadro >> text={botao}"); pg.fill("#pl-a-data", data)
        if obs: pg.fill("#pl-a-obs", obs)
        pg.click("#pl-a-btn"); pg.wait_for_timeout(300)

    passo("Enviar para prova", "2026-11-24")
    # ajuste sem descrição é bloqueado
    pg.click("#pl-quadro >> text=Ajuste"); pg.fill("#pl-a-data", "2026-11-25"); pg.click("#pl-a-btn"); pg.wait_for_timeout(200)
    assert pg.is_visible("#mo-pl-acao"), "ajuste sem descrição não devia salvar"
    pg.fill("#pl-a-obs", "alça 1 cm"); pg.click("#pl-a-btn"); pg.wait_for_timeout(300)
    assert BANCO["pilotos"][0]["rodada"] == 2 and BANCO["pilotos"][0]["status"] == "pilotista"
    # data antes do início da etapa é bloqueada
    pg.click("#pl-quadro >> text=Enviar para prova"); pg.fill("#pl-a-data", "2026-11-22"); pg.click("#pl-a-btn"); pg.wait_for_timeout(200)
    assert pg.is_visible("#mo-pl-acao"), "data anterior à etapa não devia salvar"
    pg.fill("#pl-a-data", "2026-11-28"); pg.click("#pl-a-btn"); pg.wait_for_timeout(300)
    passo("Aprovar", "2026-11-30")
    m = BANCO["pilotos"][0]
    assert m["status"] == "aprovado" and m["data_fim"] == "2026-11-30" and m["nome"] == "VESTIDO LUNA"
    st = pg.inner_text("#pl-stats")
    assert "0%" in st and "100%" in st and "10 dias" in st, st   # 0% de primeira, 100% com ajuste, 10 dias até aprovar
    pg.screenshot(path="/tmp/shots/pilotos-quadro.png", full_page=True)

    # detalhe: corrigir data e desfazer
    pg.click("#pl-quadro .pl-nome"); pg.wait_for_timeout(200)
    pg.screenshot(path="/tmp/shots/pilotos-detalhe.png")
    pg.click("#pl-d-desf"); pg.wait_for_timeout(300)
    assert BANCO["pilotos"][0]["status"] == "prova" and BANCO["pilotos"][0]["data_fim"] is None
    pg.click("#mo-pl-det >> text=Fechar")

    # segundo modelo em andamento para a linha do tempo
    pg.click("text=+ Novo modelo"); pg.fill("#pl-n-ref", "3746"); pg.fill("#pl-n-nome", "saia bia"); pg.click("#pl-n-btn"); pg.wait_for_timeout(300)
    pg.click("#pl-v-linha"); pg.wait_for_timeout(200)
    assert pg.locator("#pl-linha .pl-linha:not(.hd)").count() == 2
    pg.screenshot(path="/tmp/shots/pilotos-linha.png", full_page=True)

    # consertos
    pg.evaluate("P('consertos')"); pg.wait_for_timeout(300)
    txt = pg.inner_text("#pg-consertos")
    assert "Ana Souza" in txt and "Bia Lima" in txt and "atrasado" in txt
    pg.screenshot(path="/tmp/shots/consertos.png", full_page=True)
    pg.click("#pg-consertos >> text=Ficou pronto"); pg.wait_for_timeout(300)
    assert BANCO["consertos_ordens"][1]["etapa"] == "pronto"
    pg.click("#cs-t-pag"); pg.wait_for_timeout(200)
    assert "Dona Rosa" in pg.inner_text("#cs-l-apagar")
    pg.screenshot(path="/tmp/shots/consertos-pag.png", full_page=True)
    b.close()

if erros: print("ERROS JS:", erros); sys.exit(1)
print("OK — fluxo da piloto e consertos funcionando")
