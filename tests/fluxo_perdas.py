"""Teste: perdas nas três etapas (corte→facção, facção, lançamento) e aba Perdas.
Uso: python3 tests/fluxo_perdas.py index.html
"""
import sys, json, uuid, pathlib
from urllib.parse import urlparse, parse_qs, unquote
from playwright.sync_api import sync_playwright

BANCO = {
 "lotes_faccao": [{"id": "L1", "corte_id": "C9", "numero_corte": "300", "colecao": "DEZEMBRO / 2026", "modelo": "3700 - BLUSA TESTE", "tipo_peca": "Blusa",
   "qtd_cortada": 20, "status": "Aguardando Facção", "created_at": "2026-11-20"}],
 "grupos_peca": [], "perdas": [], "lanc_modelos": [{"id": "M1", "modelo": "3700 - BLUSA TESTE", "colecao_atual": "DEZEMBRO / 2026", "qtd_total": 17}], "lanc_eventos": [{"id": "E1", "modelo_id": "M1", "data": "2026-11-01", "qtd": 15}], "fretes_lote": [], "lotes_pagamento": [], "itens_pagamento": [], "fechamentos_mensais": [],
 "cortes": [{"id": "C9", "numero_corte": "300", "data_corte": "2026-11-30", "colecao": "DEZEMBRO / 2026", "modelo": "3700 - BLUSA TESTE", "qtd_cortada": 20,
   "externo": False, "cortador": "WARLEY", "custo_corte": 40, "status": "Ag. Fechamento Mensal", "created_at": "2026-11-30"}],
}
def bate(r, k, v):
    v = unquote(v)
    if v.startswith("eq."): return str(r.get(k)).lower() == v[3:].lower() if isinstance(r.get(k), bool) else str(r.get(k)) == v[3:]
    if v.startswith("in.("): return str(r.get(k)) in v[4:-1].split(",")
    if v.startswith("gte."): return str(r.get(k) or "") >= v[4:]
    if v.startswith("lte."): return str(r.get(k) or "") <= v[4:]
    return True
def rest(route):
    req = route.request; u = urlparse(req.url); tab = u.path.split("/rest/v1/")[1]; q = parse_qs(u.query)
    linhas = BANCO.setdefault(tab, [])
    alvo = [r for r in linhas if all(bate(r, k, v) for k, vs in q.items() if k not in ("select", "order", "limit") for v in vs)]
    if req.method == "GET": return route.fulfill(json=alvo)
    if req.method == "POST":
        dados = json.loads(req.post_data); dados = dados if isinstance(dados, list) else [dados]; novos = []
        for d in dados:
            novo = {"id": str(uuid.uuid4()), "created_at": "2026-12-02", **d}; linhas.append(novo); novos.append(novo)
        return route.fulfill(json=novos)
    if req.method == "PATCH":
        for r in alvo: r.update(json.loads(req.post_data))
        return route.fulfill(json=alvo)
    return route.fulfill(status=204, body="")

erros = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1440, "height": 900})
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.route("**/auth/v1/token**", lambda r: r.fulfill(json={"access_token": "x"}))
    pg.route("**/rest/v1/**", rest)
    pg.route("**fonts.g*/**", lambda r: r.abort())
    pg.goto(pathlib.Path(sys.argv[1]).resolve().as_uri())
    pg.fill("#login-email", "t@lv.com"); pg.fill("#login-senha", "x"); pg.click("#btn-login"); pg.wait_for_timeout(300)
    lote = BANCO["lotes_faccao"][0]

    # 1) cortou 20, manda 19: sem motivo não deixa enviar
    pg.evaluate("P('faccoes')"); pg.wait_for_timeout(400)
    pg.click("#tb-faccoes >> text=Enviar"); pg.wait_for_timeout(300)
    pg.fill("#ef-fac", "QUEILA"); pg.fill("#ef-vlr", "10"); pg.fill("#ef-qtd", "19"); pg.dispatch_event("#ef-qtd", "input")
    assert pg.is_visible("#ef-perda-wrap"), "bloco de perda do corte não apareceu"
    pg.click("#mo-envfac button.by"); pg.wait_for_timeout(300)
    assert lote["status"] == "Aguardando Facção", "enviou sem motivo"
    pg.select_option("#ef-pd-mot", "Erro de corte"); pg.select_option("#ef-pd-dest", "Descarte")
    pg.click("#mo-envfac button.by"); pg.wait_for_timeout(500)
    assert lote["status"] == "Em Produção" and lote["qtd_enviada"] == 19, lote
    pc = [x for x in BANCO["perdas"] if x["etapa"] == "Corte"]
    assert len(pc) == 1 and pc[0]["qtd"] == 1 and pc[0]["destino"] == "Descarte", pc

    # 2) facção devolve 18 e perde 1 -> motivo em lista, contagem não tem destino
    pg.evaluate("P('faccoes')"); pg.wait_for_timeout(400)
    pg.click("#tb-faccoes >> text=Retorno"); pg.wait_for_timeout(300)
    pg.fill("#rf-qtd-ok", "18"); pg.dispatch_event("#rf-qtd-ok", "input")
    pg.fill("#rf-qtd-perd", "1"); pg.dispatch_event("#rf-qtd-perd", "input"); pg.wait_for_timeout(100)
    assert pg.is_visible("#rf-pd-mot")
    pg.click("text=Salvar Retorno"); pg.wait_for_timeout(300)
    assert not BANCO["grupos_peca"], "salvou retorno com perda sem motivo"
    pg.select_option("#rf-pd-mot", "Mancha / sujeira"); pg.select_option("#rf-pd-dest", "Bazar")
    pg.click("text=Salvar Retorno"); pg.wait_for_timeout(600)
    assert lote["status"] == "Concluído / Ag. Pagamento", lote["status"]
    pf = [x for x in BANCO["perdas"] if x["etapa"] == "Facção"]
    assert len(pf) == 1 and pf[0]["qtd"] == 1 and pf[0]["responsavel"] == "QUEILA" and pf[0]["grupo_id"], pf
    gp = [g for g in BANCO["grupos_peca"] if g["status"] == "Perda"][0]
    assert gp["obs_perda"] == "MANCHA / SUJEIRA", gp

    # 3) lançamento: total 17, lançado 15 -> registra 2 como perda e o modelo fecha
    pg.evaluate("P('lancamentos')"); pg.wait_for_timeout(500)
    pg.click("#tb-lanc >> text=Perda"); pg.wait_for_timeout(300)
    assert pg.input_value("#pd-l-qtd") == "2"
    pg.select_option("#pdl-pd-mot", "Erro de contagem no corte")
    assert pg.input_value("#pdl-pd-dest") == "Não se aplica"
    pg.click("#pd-l-btn"); pg.wait_for_timeout(600)
    pl = [x for x in BANCO["perdas"] if x["etapa"] == "Lançamento"]
    assert len(pl) == 1 and pl[0]["qtd"] == 2 and pl[0]["lanc_modelo_id"] == "M1", pl
    assert pg.evaluate("getLancStatus(lancMods[0])") == "Completo"

    # 4) aba Perdas
    pg.evaluate("P('perdas')"); pg.wait_for_timeout(600)
    assert pg.inner_text("#pd-k-tot") == "4", pg.inner_text("#pd-k-tot")
    assert pg.inner_text("#pd-k-bazar") == "1" and pg.inner_text("#pd-k-desc") == "1"
    assert "20%" in pg.inner_text("#pd-k-pct"), pg.inner_text("#pd-k-pct")
    assert "Nada pendente" in pg.inner_text("#pd-pend"), pg.inner_text("#pd-pend")
    assert "QUEILA" in pg.inner_text("#pd-b-fac") and "WARLEY" in pg.inner_text("#pd-b-cort")
    pg.screenshot(path="/tmp/shots/perdas.png", full_page=True)
    # destino pendente aparece como pendência
    BANCO["perdas"][0]["destino"] = "Pendente"; pg.evaluate("PD.carregar()"); pg.wait_for_timeout(400)
    assert "sem destino" in pg.inner_text("#pd-pend")
    b.close()
assert not erros, erros
print("OK — perdas no corte, na facção e no lançamento, e aba Perdas")
