# -*- coding: utf-8 -*-
"""Monta o PNG de fundo das páginas secundárias (Energia, Indicadores Químicos, Volumes)
no padrão da Visão Geral v2: a mesma faixa de cabeçalho de 104 px (logos, "Painel
Operacional" e a foto aérea), com o subtítulo da página no lugar de "Indicadores de
processo", e a cor de fundo da v2 no resto.

    python fundo_padrao.py            # regrava os três fundos
    python fundo_padrao.py energia    # só um

O lado direito do cabeçalho (x de 1233 a 1904) fica livre: é onde entram os filtros
nativos e a caixa do período de cada página. Veja PADRAO.md.
"""
import pathlib, sys
from PIL import Image, ImageDraw, ImageFont
from fundo_op import rgb, FAIXA
from estilo_v2 import *

REPO = pathlib.Path(__file__).resolve().parents[2]
RECURSOS = REPO / 'Dashboard - Aquapolo.Report' / 'StaticResources' / 'RegisteredResources'
LARG_ARTE, CORTE_ARTE, ESMAECE = 1280, 1066, 0.82      # os mesmos números de fundo_v2.py
# onde fica, na arte reduzida, o subtítulo original ("Indicadores de processo")
SUB_X0, SUB_X1, SUB_Y0, SUB_Y1 = 328, 634, 52, 92
SUB_POS, SUB_COR, SUB_TAM = (338, 53), '#cfe2f5', 27

# chave: (arquivo, subtítulo)
PAGINAS = {
    'energia':  ('fundo_pagina_energia.png', 'Indicadores de energia'),
    'quimicos': ('fundo_pagina_quimicos.png', 'Indicadores químicos'),
    'volumes':  ('fundo_pagina_volumes.png', 'Indicadores de volume'),
}


def montar(chave):
    nome, subtitulo = PAGINAS[chave]
    pag = Image.new('RGB', (LARG_PAG, ALT_PAG), rgb(PAG))
    d = ImageDraw.Draw(pag)
    d.rectangle([0, 0, LARG_PAG, H_CAB - 1], fill=rgb(CAB))
    arte = Image.open(FAIXA).convert('RGB').resize((LARG_ARTE, H_CAB), Image.LANCZOS).crop((0, 0, CORTE_ARTE, H_CAB - 1))
    # apaga o subtítulo da arte: cada linha é refeita com o degradê entre as duas bordas do trecho
    px = arte.load()
    for y in range(SUB_Y0, SUB_Y1):
        a, b = px[SUB_X0, y], px[SUB_X1, y]
        for x in range(SUB_X0, SUB_X1 + 1):
            t = (x - SUB_X0) / float(SUB_X1 - SUB_X0)
            px[x, y] = tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))
    mascara = Image.new('L', arte.size, 255)
    ini = int(CORTE_ARTE * ESMAECE)
    for x in range(ini, CORTE_ARTE):
        ImageDraw.Draw(mascara).line([x, 0, x, H_CAB], fill=int(255 * (CORTE_ARTE - x) / float(CORTE_ARTE - ini)))
    pag.paste(arte, (0, 0), mascara)
    d.text(SUB_POS, subtitulo, fill=rgb(SUB_COR), font=ImageFont.truetype('segoeui.ttf', SUB_TAM))
    d.line([0, H_CAB - 1, LARG_PAG, H_CAB - 1], fill=rgb(LINHA))
    pag.save(REPO / nome)
    RECURSOS.mkdir(parents=True, exist_ok=True)
    pag.save(RECURSOS / nome)
    return REPO / nome


if __name__ == '__main__':
    for chave in (sys.argv[1:] or PAGINAS):
        print('ESCRITO:', montar(chave).name)
