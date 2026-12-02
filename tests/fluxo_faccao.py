"""Teste: facção com retorno parcial pode ser paga várias vezes; fechamento mensal em mês de 30 dias.
Uso: python3 tests/fluxo_faccao.py index.html
"""
import sys, json, uuid, pathlib
from urllib.parse import urlparse, parse_qs, unquote
from playwright.sync_api import sync_playwright

BANCO = {
 "lotes_faccao": [{"id": "L1", "corte_id": "C9", "numero_corte": "300", "colecao": "DEZEMBRO / 2026", "modelo": "3700 - BLUSA TESTE", "tipo_peca": "Blusa",
   "qtd_cortada": 20, "qtd_enviada": 20, "faccao": "QUEILA", "valor_peca": 10, "prazo_dias": 10, "data_envio": "2026-11-20", "status": "Em Produção", "created_at": "2026-11-20"}],
 "grupos_peca": [], "fretes_lote": [], "lotes_pagamento": [], "itens_pagamento": [], "fechamentos_mensais": [],
 "cortes": [{"id": "C9", "numero_corte": "300", "data_corte": "2026-11-30", "colecao": "DEZEMBRO / 2026", "modelo": "3700 - BLUSA TESTE", "qtd_cortada": 20,
   "externo": False, "status": "Ag. Fechamento Mensal", "created_at": "2026-11-30"}],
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
    pg.goto(pathlib.Path(sys.argv[1]).resolve().as_uri())
    pg.fill("#login-email", "t@lv.com"); pg.fill("#login-senha", "x"); pg.click("#btn-login"); pg.wait_for_timeout(300)
    lote = BANCO["lotes_faccao"][0]

    def retorno(qtd):
        pg.evaluate("P('faccoes')"); pg.wait_for_timeout(400)
        pg.click("#tb-faccoes >> text=Retorno"); pg.wait_for_timeout(300)
        pg.fill("#rf-qtd-ok", str(qtd)); pg.dispatch_event("#rf-qtd-ok", "input"); pg.wait_for_timeout(100)
        pg.click("text=Salvar Retorno"); pg.wait_for_timeout(400)
    def pagar():
        pg.evaluate("P('pagamentos')"); pg.wait_for_timeout(400)
        pg.evaluate("loadPagamentos()"); pg.wait_for_timeout(400); pg.evaluate("payItems.forEach(i=>selPay.add(i.key));updatePayTotal()"); pg.wait_for_timeout(100)
        pg.evaluate("gerarLotePgto()"); pg.wait_for_timeout(800)

    retorno(10)
    assert lote["status"] == "Em Produção", lote["status"]
    pagar()
    assert lote["status"] == "Em Produção / Pag. Parcial", "depois de pagar 10 de 20 o lote devia continuar com a facção: " + lote["status"]
    retorno(10)
    assert lote["status"] == "Concluído / Pag. Parcial", lote["status"]
    pagar()
    assert lote["status"] == "Concluído / Pago", (lote["status"], BANCO["grupos_peca"])
    pagos = [g for g in BANCO["grupos_peca"] if g["status"] == "Pago"]
    assert len(pagos) == 2 and sum(g["valor_liquido"] for g in pagos) == 200, pagos

    # fechamento mensal de novembro (30 dias)
    pg.evaluate("P('relatorios')"); pg.wait_for_timeout(300)
    pg.fill("#fech-mes", "2026-11"); pg.fill("#fech-salario", "2355"); pg.click("text=Fechar Mês"); pg.wait_for_timeout(600)
    c = BANCO["cortes"][0]
    assert c["status"] == "Concluído / Ag. Pagamento" and c["custo_corte"] == 2355, c
    assert BANCO["fechamentos_mensais"], "fechamento não registrado"
    b.close()
assert not erros, erros
print("OK — facção paga em duas vezes e fechamento de novembro funcionando")
