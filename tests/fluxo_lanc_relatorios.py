"""Lançar antes de pagar + aba Relatórios (PDF e Excel).
Uso: python3 tests/fluxo_lanc_relatorios.py index.html [caminho/xlsx.full.min.js]
Sem o 2º argumento o teste do Excel é pulado.
"""
import sys, json, uuid, pathlib
from urllib.parse import urlparse, parse_qs, unquote
from playwright.sync_api import sync_playwright

D = "DEZEMBRO / 2026"
BANCO = {
 "cortes": [
  {"id": "C1", "numero_corte": "401", "data_corte": "2026-11-20", "colecao": D, "modelo": "3700 - BLUSA TESTE", "referencia_num": "3700", "qtd_cortada": 20, "externo": False, "cortador": "WARLEY", "custo_corte": 40, "status": "Concluído / Ag. Pagamento"},
  {"id": "C2", "numero_corte": "402", "data_corte": "2026-11-21", "colecao": D, "modelo": "3701 - CALÇA TESTE", "referencia_num": "3701", "qtd_cortada": 30, "externo": False, "cortador": "WARLEY", "custo_corte": 60, "status": "Concluído / Ag. Pagamento"}],
 "lotes_faccao": [
  {"id": "L1", "corte_id": "C1", "colecao": D, "modelo": "3700 - BLUSA TESTE", "faccao": "QUEILA", "qtd_enviada": 20, "data_envio": "2026-11-22", "status": "Concluído / Ag. Pagamento"},
  {"id": "L2", "corte_id": "C2", "colecao": D, "modelo": "3701 - CALÇA TESTE", "faccao": "MARTA", "qtd_enviada": 30, "data_envio": "2026-11-22", "status": "Concluído / Pago"}],
 # L1 voltou e NÃO foi pago; L2 voltou e foi pago
 "grupos_peca": [{"id": "G1", "lote_id": "L1", "quantidade": 20, "status": "OK", "valor_liquido": 200, "qtd_perdida": 0},
                 {"id": "G2", "lote_id": "L2", "quantidade": 30, "status": "Pago", "valor_liquido": 450, "qtd_perdida": 0}],
 # L2 foi para o acabamento e ainda não voltou
 "acabamentos": [{"id": "A1", "lote_id": "L2", "modelo": "3701 - CALÇA TESTE", "colecao": D, "acabador": "ROSA", "qtd_pecas": 30, "valor_por_peca": 2, "valor_total": 60, "data_envio": "2026-12-01", "status": "Em Acabamento"}],
 "lotes_pagamento": [{"id": "P1", "data_pgto": "2026-12-03", "valor_total": 450}],
 "itens_pagamento": [{"id": "I1", "lote_pgto_id": "P1", "tipo": "Facção", "grupo_id": "G2", "valor": 450, "cancelado": False}],
 # BLUSA já estava no lançamento com 10 peças (nome curto + REF)
 "lanc_modelos": [{"id": "M1", "modelo": "BLUSA TESTE", "ref": "3700", "colecao_original": D, "colecao_atual": D, "qtd_total": 10}],
 "lanc_eventos": [], "perdas": [], "fretes_lote": [], "fechamentos_mensais": [],
}
def bate(r, k, v):
    v = unquote(v)
    if v.startswith("eq."): return str(r.get(k)).lower() == v[3:].lower() if isinstance(r.get(k), bool) else str(r.get(k)) == v[3:]
    if v.startswith("in.("): return str(r.get(k)) in v[4:-1].split(",")
    return True
def rest(route):
    req = route.request; u = urlparse(req.url); tab = u.path.split("/rest/v1/")[1]; q = parse_qs(u.query)
    linhas = BANCO.setdefault(tab, [])
    alvo = [r for r in linhas if all(bate(r, k, v) for k, vs in q.items() if k not in ("select", "order", "limit") for v in vs)]
    if req.method == "GET": return route.fulfill(json=alvo)
    if req.method == "POST":
        dados = json.loads(req.post_data); dados = dados if isinstance(dados, list) else [dados]; novos = []
        for d in dados:
            novo = {"id": str(uuid.uuid4()), **d}; linhas.append(novo); novos.append(novo)
        return route.fulfill(json=novos)
    if req.method == "PATCH":
        for r in alvo: r.update(json.loads(req.post_data))
        return route.fulfill(json=alvo)
    return route.fulfill(status=204, body="")

erros = []
xlsx = sys.argv[2] if len(sys.argv) > 2 else None
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.route("**/auth/v1/token**", lambda r: r.fulfill(json={"access_token": "x"}))
    pg.route("**/rest/v1/**", rest)
    pg.route("**fonts.g*/**", lambda r: r.abort())
    if xlsx: pg.route("**/npm/xlsx@*/**", lambda r: r.fulfill(path=xlsx, content_type="application/javascript"))
    pg.goto(pathlib.Path(sys.argv[1]).resolve().as_uri())
    pg.fill("#login-email", "t@lv.com"); pg.fill("#login-senha", "x"); pg.click("#btn-login"); pg.wait_for_timeout(300)

    # 1) importar: BLUSA (voltou da facção, sem pagar) aparece para atualizar 10→20; CALÇA está no acabamento e não aparece
    pg.evaluate("P('lancamentos')"); pg.wait_for_timeout(500)
    pg.evaluate("abrirImpLanc()"); pg.wait_for_timeout(500)
    lista = pg.inner_text("#li-lista")
    assert "BLUSA TESTE" in lista and "10→20" in lista, lista
    assert "CALÇA TESTE" not in lista, "calça ainda está no acabamento e apareceu: " + lista
    assert not pg.is_checked("#lic-0"), "atualização veio marcada sozinha"
    pg.check("#lic-0"); pg.evaluate("confirmarImpLanc()"); pg.wait_for_timeout(500)
    m1 = BANCO["lanc_modelos"][0]
    assert m1["qtd_total"] == 20 and len(BANCO["lanc_modelos"]) == 1, BANCO["lanc_modelos"]
    assert BANCO["grupos_peca"][0]["status"] == "OK", "importar mexeu no pagamento"
    # chip "A pagar" (só leitura) na lista
    pg.wait_for_timeout(500)
    assert "A pagar R$ 200,00" in pg.inner_text("#tb-lanc"), pg.inner_text("#tb-lanc")

    # 2) acabamento volta (sem pagar) -> CALÇA libera para lançar
    BANCO["acabamentos"][0].update(status="Concluído / Ag. Pagamento", data_retorno="2026-12-05")
    pg.evaluate("abrirImpLanc()"); pg.wait_for_timeout(500)
    lista = pg.inner_text("#li-lista")
    assert "CALÇA TESTE" in lista and "30 pcs" in lista, lista
    pg.evaluate("impELancar()"); pg.wait_for_timeout(600)
    assert pg.is_visible("#mo-lanc-lote"), "não abriu o lançamento em lote"
    pg.fill("#ll-data", "2026-12-08"); pg.click("#ll-btn"); pg.wait_for_timeout(600)
    assert len(BANCO["lanc_eventos"]) == 1 and BANCO["lanc_eventos"][0]["qtd"] == 30, BANCO["lanc_eventos"]
    assert BANCO["acabamentos"][0]["status"] == "Concluído / Ag. Pagamento", "lançar mexeu no pagamento do acabamento"

    # 3) Pagamentos: aviso de lançado e não pago (calça: acabamento R$ 60)
    pg.evaluate("P('pagamentos')"); pg.wait_for_timeout(800)
    av = pg.inner_text("#rl-aviso-pag")
    assert "já lançado e ainda não pago" in av and "R$ 60,00" in av, av

    # 4) Dashboard não tem mais o relatório solto, só o atalho
    pg.evaluate("P('dash')"); pg.wait_for_timeout(300)
    assert pg.query_selector("#rel-lanc-mes") is None
    pg.click("#pg-dash >> text=Abrir relatórios"); pg.wait_for_timeout(500)
    assert pg.is_visible("#pg-relatorios")

    # 5) Pagamentos por lançamento
    pg.select_option("#rl-tipo", "pagamentos"); pg.select_option("#rl-mes", D)
    pg.click("#pg-relatorios >> button:has-text('Gerar relatório')"); pg.wait_for_timeout(600)
    rel = pg.inner_text("#rl-res")
    assert "CALÇA TESTE" in rel and "03/12/2026 (Facção)" in rel and "R$ 450,00" in rel, rel
    assert "R$ 260,00" in rel, "a pagar total (200 facção + 60 acabamento) não bate: " + rel
    pg.select_option("#rl-det", "pgto"); pg.click("#pg-relatorios >> button:has-text('Gerar relatório')"); pg.wait_for_timeout(500)
    rel = pg.inner_text("#rl-res")
    assert "MARTA" in rel and "03/12/2026" in rel, rel

    # 6) Lançamento (sem coluna de pagamento) e os outros relatórios abrem sem erro
    pg.select_option("#rl-tipo", "lancamento"); pg.select_option("#rl-mes", D)
    pg.click("#pg-relatorios >> button:has-text('Gerar relatório')"); pg.wait_for_timeout(500)
    rel = pg.inner_text("#rl-res")
    assert "CALÇA TESTE" in rel and "08/12/2026 (30)" in rel and "pagar" not in rel.lower(), rel
    for tipo, txt in [("custo", "R$ 810,00"), ("cortes", "WARLEY"), ("faccao", "QUEILA"), ("acabamento", "ROSA")]:
        pg.select_option("#rl-tipo", tipo); pg.click("#pg-relatorios >> button:has-text('Gerar relatório')"); pg.wait_for_timeout(500)
        rel = pg.inner_text("#rl-res"); assert txt in rel, (tipo, rel)

    # 7) imprimir monta a página de impressão
    pg.evaluate("window.print=()=>{}")
    pg.evaluate("RL.imprimir()"); pg.wait_for_timeout(400)
    fr = pg.frame_locator("#rl-print")
    assert "ROSA" in fr.locator("table").inner_text()

    # 8) Excel
    if xlsx:
        with pg.expect_download() as dl:
            pg.click("#rl-b-xls")
        nome = dl.value.suggested_filename
        assert nome.endswith(".xlsx") and "Acabamento" in nome, nome
    b.close()
if erros: print("ERROS JS:", erros); sys.exit(1)
print("OK — lança antes de pagar (facção e acabamento), aviso em Pagamentos e relatórios com PDF/Excel")
