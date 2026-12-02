"""Gera index.html (visual Grafite + Pilotos + Consertos) a partir de tools/base/index.html.
Para mudar algo do sistema antigo, edite tools/base/index.html e rode este script.
Só mexe em aparência: CSS, menu e emojis. Uso: python3 tools/aplicar_grafite.py
"""
import re, pathlib

raiz = pathlib.Path(__file__).resolve().parent.parent
t = (raiz / "tools" / "base" / "index.html").read_text(encoding="utf8")

def troca(velho, novo, conta=None):
    global t
    n = t.count(velho)
    assert n and (conta is None or n == conta), f"esperado {conta}, achei {n}: {velho[:60]}"
    t = t.replace(velho, novo)

# ---------- fontes e paleta ----------
t = re.sub(r'<link href="https://fonts.googleapis.com/css2\?family=Inter[^"]*" rel="stylesheet">',
           '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">', t)
t = re.sub(r":root\{[^}]*\}",
    ":root{--bg:#111113;--s1:#18181B;--s2:#1F1F23;--s3:#27272A;--bd:rgba(255,255,255,.08);--tx:#EDEDEF;--t2:#A1A1AA;--t3:#8B8B94;"
    "--yw:#D4B24C;--gn:#6BA383;--rd:#E07A6B;--bl:#7FA6D9;--pu:#A99BD6;--or:#D99A5C;--sw:240px;--mono:'Geist Mono',ui-monospace,monospace}", t, count=1)
t = t.replace("'Inter',sans-serif", "'Geist',system-ui,sans-serif")
t = t.replace("font-weight:800", "font-weight:600").replace("font-weight:700", "font-weight:600")
t = t.replace("font-weight: 800", "font-weight: 600").replace("font-weight: 700", "font-weight: 600")

# rótulos sem MAIÚSCULAS espaçadas (os inputs continuam em maiúsculas, isso é regra de dado)
for sel in [".fi label{", ".sl{", ".gh-t{", "th{"]:
    i = t.index(sel); j = t.index("}", i)
    bloco = t[i:j].replace("text-transform:uppercase;", "").replace("letter-spacing:.5px;", "")
    t = t[:i] + bloco + t[j:]
t = t.replace("th{font-size:10px;color:var(--t3);", "th{font-size:12px;color:var(--t2);", 1)
t = t.replace(".sl{font-size:10px;color:var(--t3);", ".sl{font-size:12px;color:var(--t2);", 1)
t = t.replace(".fi label{font-size:10px;", ".fi label{font-size:12px;", 1)
t = t.replace(".gh-t{font-size:11px;", ".gh-t{font-size:12px;", 1)

# botão principal: branco-gelo; amarelo fica só para destaque
troca(".by{background:var(--yw);color:#000;}.by:hover{background:#f0d060;}",
      ".by{background:#EDEDEF;color:#111113;}.by:hover{background:#FFFFFF;}", 1)

# kanban: cores de coluna da paleta
for velho, novo in {"#9b59b6": "var(--pu)", "#3498db": "var(--bl)", "#e67e22": "var(--or)", "#1abc9c": "var(--gn)",
                    "#2ecc71": "var(--gn)", "#c0392b": "rgba(224,122,107,.18)", "rgba(39,174,96,.2)": "rgba(107,163,131,.14)",
                    "rgba(39,174,96,.3)": "rgba(107,163,131,.3)", "rgba(230,126,34,.2)": "rgba(217,154,92,.14)",
                    "rgba(230,126,34,.3)": "rgba(217,154,92,.3)"}.items():
    t = t.replace(velho, novo)
t = t.replace(".kb-badge-atrasado{display:inline-block;background:rgba(224,122,107,.18);color:#fff;",
              ".kb-badge-atrasado{display:inline-block;background:rgba(224,122,107,.18);color:var(--rd);")
t = t.replace(".kb-card-modelo{font-weight:600;font-size:13px;margin-bottom:6px;color:var(--tx);}",
              ".kb-card-modelo{font-weight:500;font-size:14px;margin-bottom:6px;color:#FFFFFF;}")
t = t.replace(".kb-empty{color:var(--t2);font-size:12px;text-align:center;padding:14px 0;font-style:italic;}",
              ".kb-empty{color:var(--t3);font-size:12px;text-align:center;padding:14px 0;}")

# ---------- menu lateral ----------
ICO = {
 "dash": "M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7H3z",
 "cortes": "M6 3a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM6 15a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM20 4 8.12 15.88M14.47 14.48 20 20M8.12 8.12 12 12",
 "faccoes": "M2 20V8l6 4V8l6 4V4h8v16zM17 16h1M12 16h1M7 16h1",
 "acabamentos": "M18 6 7 17l-5-5M22 10l-7.5 7.5L13 16",
 "kanban": "M3 3h18v18H3zM9 3v18M15 3v18",
 "pagamentos": "M2 5h20v14H2zM2 10h20",
 "relatorios": "M3 3v18h18M7 16v-4M12 16V8M17 16v-7",
 "lancamentos": "M3 5h18v16H3zM16 3v4M8 3v4M3 10h18",
 "pilotos": "M20.38 3.46 16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z",
 "consertos": "M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z",
}
NOMES = {"dash": "Dashboard", "cortes": "Cortes", "faccoes": "Facções", "acabamentos": "Acabamento", "kanban": "Kanban",
         "pagamentos": "Pagamentos", "relatorios": "Relatórios", "lancamentos": "Lançamentos", "pilotos": "Pilotos", "consertos": "Consertos"}
svg = lambda d: f'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{d}"/></svg>'
def item(p, ativo=False):
    return f'<button class="nb{" active" if ativo else ""}" onclick="P(\'{p}\')" title="{NOMES[p]}">{svg(ICO[p])}<span>{NOMES[p]}</span></button>'
grupos = [("Produção", ["dash", "pilotos", "cortes", "faccoes", "acabamentos", "kanban"]), ("Gestão", ["pagamentos", "relatorios", "lancamentos", "consertos"])]
lado = ['<aside class="side" id="side">',
        '  <div class="side-top"><div class="brand">Lorena Vieira <span>· produção</span></div>'
        f'<button class="side-tg" onclick="toggleMenu()" aria-label="Recolher ou abrir menu" title="Recolher ou abrir menu">{svg("M3 3h18v18H3zM9 3v18")}</button></div>']
for g, itens in grupos:
    lado.append(f'  <div class="side-g">{g}</div>\n  <nav class="side-nav">' + "".join(item(p, p == "dash") for p in itens) + "</nav>")
lado.append('  <div class="side-foot"><span class="user-email" id="user-email"></span>'
            f'<button class="nb" onclick="fazerLogout()" title="Sair">{svg("M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9")}<span>Sair</span></button></div>')
lado.append("</aside>")
mn = '<div class="mn">' + "".join(item(p, p == "dash") for _, its in grupos for p in its) + '<button class="nb" onclick="fazerLogout()">Sair</button></div>'
i = t.index('<div class="topbar">'); j = t.index('<div class="ct">')
t = t[:i] + "\n".join(lado) + "\n" + mn + "\n" + t[j:]

CSS_MENU = """
/* ===== MENU LATERAL (Grafite) ===== */
.side{position:fixed;left:0;top:0;bottom:0;width:var(--sw);background:#141416;border-right:1px solid var(--bd);padding:16px 12px;box-sizing:border-box;display:flex;flex-direction:column;z-index:90;overflow:hidden;transition:width .2s ease}
.side-top{display:flex;align-items:center;justify-content:space-between;gap:8px;height:36px;margin-bottom:20px}
.side .brand{padding-left:8px;font-weight:600;font-size:15px;color:var(--tx);white-space:nowrap}
.side .brand span{color:var(--t3);font-weight:400;font-size:15px;margin-left:0}
.side-tg{flex:0 0 40px;width:40px;height:36px;border:0;border-radius:8px;background:transparent;color:var(--t2);display:flex;align-items:center;justify-content:center;cursor:pointer;transition:background-color .15s,color .15s}
.side-tg:hover{background:#1C1C20;color:var(--tx)}
.side-g{font-size:12px;color:var(--t3);padding:0 8px 8px;white-space:nowrap}
.side-nav{display:flex;flex-direction:column;gap:2px;margin-bottom:20px}
.side .nb,.mn .nb{display:flex;align-items:center;gap:10px;height:36px;padding:0 10px;border-radius:8px;font-size:13px;color:var(--t2);background:transparent;border:0;cursor:pointer;white-space:nowrap;text-align:left;font-family:'Geist',system-ui,sans-serif;transition:background-color .15s,color .15s}
.side .nb svg,.mn .nb svg{flex:0 0 18px}
.side .nb:hover{background:#1C1C20;color:var(--tx)}
.side .nb.active{background:#232327;color:var(--tx)}
.side-foot{margin-top:auto;border-top:1px solid var(--bd);padding-top:12px;display:flex;flex-direction:column;gap:4px}
.side-foot .user-email{font-size:12px;color:var(--t3);padding:0 10px;max-width:none}
body.menu-mini{--sw:64px}
body.menu-mini .side .brand,body.menu-mini .side-g,body.menu-mini .side .nb span,body.menu-mini .side-foot .user-email{display:none}
body.menu-mini .side-top{justify-content:center}
.ct{margin-left:var(--sw);max-width:none;padding:32px;transition:margin-left .2s ease}
.ct>div{max-width:1440px;margin-left:auto;margin-right:auto}
.mn{display:none}
.mn .nb span{display:inline}
.st{font-size:24px;font-weight:500;letter-spacing:-.01em}
.ss{font-size:13px;color:var(--t3);margin-top:4px}
.card,.card0{border-radius:12px}
.stat{background:var(--s1);border-radius:12px;padding:20px}
.sv{font-weight:500}
.chip{border-radius:6px}
.login-err:empty{display:none}
/* login: painel branco com a logo preta */
.login-screen.show{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);padding:0;align-items:stretch;justify-content:stretch}
.login-marca{background:#FFFFFF;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:20px;padding:32px}
.login-marca img{width:min(320px,70%);height:auto}
.login-marca span{font-size:13px;color:#6B6B70}
.login-lado{display:flex;align-items:center;justify-content:center;padding:32px}
.login-lado .login-box{background:transparent;border:0;padding:0;max-width:340px}
.login-titulo{font-size:24px;font-weight:500;letter-spacing:-.01em;margin-bottom:6px}
.login-sub{font-size:13px;color:var(--t3);margin-bottom:28px}
.side .brand img{display:block;width:148px;height:auto}
@media(max-width:720px){.login-screen.show{grid-template-columns:1fr;grid-template-rows:180px 1fr}.login-lado{align-items:flex-start}}
.md-t{color:var(--tx);font-weight:500;font-size:17px}
.login-box,.md{border-radius:16px}
.fi input,.fi select,.fi textarea{background:var(--s2);border:1px solid var(--bd);border-radius:8px;color:var(--tx);font-family:'Geist',system-ui,sans-serif;font-size:13px;height:36px;padding:0 10px;outline:none;box-sizing:border-box;width:100%}
.fi textarea{height:auto;min-height:72px;padding:8px 10px}
.flt input,.flt select{height:36px;border-radius:8px;font-size:13px}
td,.num{font-variant-numeric:tabular-nums}
:focus-visible{outline:2px solid var(--yw);outline-offset:2px}
@media(max-width:640px){.side{display:none}.ct{margin-left:0;padding:16px}.mn{display:flex;position:sticky;top:0;z-index:90;background:#141416;border-bottom:1px solid var(--bd)}.mn .nb svg{display:none}}
"""
t = t.replace("</style>", CSS_MENU + "</style>", 1)

JS_MENU = """
// ===== MENU LATERAL: lembra aberto/recolhido =====
function toggleMenu(){const m=document.body.classList.toggle('menu-mini');try{localStorage.setItem('lv_menu',m?'mini':'aberto')}catch(e){}}
try{if(localStorage.getItem('lv_menu')==='mini')document.body.classList.add('menu-mini')}catch(e){}
"""
k = t.rindex("</script>")
t = t[:k] + JS_MENU + t[k:]

# login: painel branco com a logo preta + formulário no escuro
troca('<div class="login-brand">PRODUÇÃO</div>', '<div class="login-titulo">Entrar</div>', 1)
troca('<div class="login-sub">gestão de confecção — Lorena Vieira</div>', '<div class="login-sub">Use seu e-mail e senha da produção</div>', 1)
troca('<div class="login-screen show" id="login-screen">\n  <div class="login-box">',
      '<div class="login-screen show" id="login-screen">\n  <div class="login-marca"><img src="assets/logo-preta.png" alt="Lorena Vieira"><span>Gestão de produção</span></div>\n  <div class="login-lado"><div class="login-box">', 1)
troca('\n  </div>\n</div>\n<aside class="side"', '\n  </div></div>\n</div>\n<aside class="side"', 1)
troca('<div class="brand">Lorena Vieira <span>· produção</span></div>', '<div class="brand"><img src="assets/logo-branca.png" alt="Lorena Vieira"></div>', 1)

# ---------- emojis ----------
IC = lambda d: f'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="vertical-align:-2px"><path d="{d}"/></svg>'
OLHO = IC("M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z")
LAPIS = IC("M17 3a2.85 2.85 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5z")
XIS = IC("M18 6 6 18M6 6l12 12")
t = t.replace(">📋</button>", f' aria-label="Ver detalhe">{OLHO}</button>')
t = t.replace(">✎</button>", f' aria-label="Editar">{LAPIS}</button>')
t = t.replace(">✕</button>", f' aria-label="Excluir">{XIS}</button>')
t = t.replace("${emProducao}⚙️", "${emProducao}")
t = t.replace('placeholder="🔍 MODELO..."', 'placeholder="Buscar modelo"')
t = re.sub("[\U0001F300-\U0001FAFF☀-⛿✅❌✂⚙⌛⏳]️?\\s?", "", t)

# ---------- módulos novos (Pilotos, Consertos) ----------
for nome in ["pilotos", "consertos"]:
    src = (raiz / "tools" / "modulos" / f"{nome}.html").read_text(encoding="utf8")
    partes = dict(re.findall(r"<!--(CSS|PAGE|MODALS|SCRIPT)-->\n(.*?)(?=<!--(?:CSS|PAGE|MODALS|SCRIPT)-->|\Z)", src, re.S))
    t = t.replace("</style>", partes["CSS"] + "</style>", 1)
    troca("<!-- KANBAN -->", partes["PAGE"] + "<!-- KANBAN -->", 1)
    troca('<div class="toast" id="toast"></div>', partes["MODALS"] + '<div class="toast" id="toast"></div>', 1)
    k = t.rindex("</script>"); t = t[:k] + partes["SCRIPT"] + t[k:]
troca("kanban:loadKanban", "kanban:loadKanban,pilotos:()=>PL.carregar(),consertos:()=>CS.carregar()", 1)

(raiz / "index.html").write_text(t, encoding="utf8")
print("index.html gerado")
