# -*- coding: utf-8 -*-
"""Monta a página Volumes inteira e tira um print. Cada visual vira um iframe, igual a um
visual HTML do Power BI, sobre a imagem de fundo da página.

    python preview.py                                            # planilha do G:, mês padrão
    python preview.py "C:\\caminho\\Dados BI - Copia.xlsx" 2026-11  # outra planilha e outro mês
    python preview.py - 2026-07 saida.png                        # "-" = planilha do G:

O seletor de mês aparece como uma caixa aproximada: no Power BI ele é uma segmentação nativa,
por cima do cabeçalho. O estado dos dados é o mesmo bloco da Visão Geral v2 (prep_v2.dados).
"""
import html, io, pathlib, sys
import dados, prep
from estilo import *

AQUI = pathlib.Path(__file__).parent
REPO = AQUI.parents[1]
FUNDO = REPO / 'fundo_pagina_volumes.png'

arq = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '-' else dados.ARQUIVO
esc = None
if len(sys.argv) > 2:                      # AAAA-MM
    a, mm = sys.argv[2].split('-')
    esc = int(a) * 12 + int(mm)
saida = pathlib.Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else AQUI / 'preview.png'
c = dados.calcular(arq, esc)
P = prep.paineis(c)
try:                                       # o estado dos dados lê a planilha inteira, como a Visão Geral
    import dados_op, prep_v2
    P['dados'] = prep_v2.dados(dados_op.atualizacao(dados_op.calcular(arquivo=arq), arquivo=arq))
except (Exception, SystemExit) as erro:
    print('estado dos dados fora do preview:', erro)


def visual(conteudo, x, y, w, h, z):
    # O visual HTML do Power BI injeta o conteúdo num <div> sem altura definida.
    miolo = "<div class='pbi-host'>" + conteudo + "</div>"
    return ("<iframe scrolling='no' style='position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;border:0;"
            "z-index:%d' srcdoc=\"%s\"></iframe>" % (x, y, w, h, z, html.escape(miolo, quote=True)))


def controle(txt, x, y, w, h):
    """Aproximação da segmentação nativa, só para julgar o espaço."""
    return ("<div style='position:absolute;z-index:2000;left:%dpx;top:%dpx;width:%dpx;height:%dpx;box-sizing:border-box;"
            "display:flex;align-items:center;justify-content:space-between;padding:0 12px;background:%s;border:1px solid %s;"
            "border-radius:3px;font:600 16px Segoe UI;color:%s'>%s<span>&#9662;</span></div>"
            % (x, y, w, h, BOTAO, BOTAO_B, TEXTO, txt))


partes = ["<img src='%s' style='position:absolute;left:0;top:0;width:%dpx;height:%dpx'>" % (FUNDO.as_uri(), LARG_PAG, ALT_PAG)]
partes += [visual(P[k], *POS[k]) for k in POS if k in P]
partes.append(controle(c['rot'] if c['escolhido'] else 'Tudo', X_SEL, Y_SEL, W_SEL, H_SEL))
pagina = ("<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;width:%dpx;height:%dpx;"
          "background:%s}</style></head><body>%s</body></html>" % (LARG_PAG, ALT_PAG, PAG, ''.join(partes)))
arq_html = saida.with_suffix('.html')
io.open(arq_html, 'w', encoding='utf-8').write(pagina)

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
if sync_playwright:
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': LARG_PAG, 'height': ALT_PAG}, device_scale_factor=1)
        pg.goto(arq_html.as_uri())
        pg.wait_for_timeout(600)
        pg.screenshot(path=str(saida))
        b.close()
else:       # sem o Playwright instalado: o Edge do Windows tira o mesmo print
    import os, subprocess, tempfile, time
    if saida.exists():
        saida.unlink()
    edge = next(e for e in (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
                            r'C:\Program Files\Microsoft\Edge\Application\msedge.exe') if os.path.exists(e))
    subprocess.run([edge, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
                    '--user-data-dir=' + tempfile.mkdtemp(), '--force-device-scale-factor=1',
                    '--window-size=%d,%d' % (LARG_PAG, ALT_PAG), '--virtual-time-budget=4000',
                    '--screenshot=' + str(saida), arq_html.as_uri()], check=True, capture_output=True)
    for _ in range(40):         # o Edge devolve o controle antes de terminar de gravar
        if saida.exists():
            break
        time.sleep(0.5)
print(saida.name, 'gerado')
