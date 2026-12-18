# -*- coding: utf-8 -*-
"""Escreve a página Volumes no formato PBIR, no padrão da Visão Geral v2 (PADRAO.md).

Doze visuais HTML sobre o fundo com o cabeçalho (fundo_pagina_volumes.png): a caixa do
período, os três cartões, o resumo, o histórico, o diagnóstico, o Blend e as Perdas por mês,
a faixa de situação, o estado dos dados (o mesmo da Visão Geral v2, medida [HTML v2 Dados])
e a legenda. Mais uma segmentação nativa, o seletor de mês, no cabeçalho.
As posições saem de estilo.py, as mesmas que o preview usa.

A pasta de visuais da página é refeita do zero: tudo o que está nela vem desta lista.
"""
import copy, json, shutil
import pagina_op as PO
import gerar as G
from estilo import *

PAGE_ID = 'f41c7b2d9a6e05384cb1'
IMAGEM = 'fundo_pagina_volumes.png'           # já registrada em report.json (fundo_padrao.py)
DADOS = ('Medidas HTML v2', 'HTML v2 Dados')  # o estado dos dados é o da Visão Geral v2
# nome de cada visual (a pasta dele): os que já existiam mantêm o nome
VISUAL = {'meta': 'card_meta', 'volume': 'card_volume', 'situacao': 'card_situacao', 'resumo': 'resumo',
          'historico': 'historico', 'diagnostico': 'diagnostico', 'blend': 'html_blend', 'perdas': 'html_perdas',
          'periodo': 'html_periodo', 'faixa': 'html_faixa', 'dados': 'html_dados', 'legenda': 'html_legenda'}


def painel(chave):
    x, y, w, h, z = POS[chave]
    tabela, medida = DADOS if chave == 'dados' else (G.TABELA, G.NOME[chave])
    v = PO.painel(VISUAL[chave], medida, x, y, w, h, z, z)
    proj = v['visual']['query']['queryState']['content']['projections'][0]
    proj['field']['Measure']['Expression']['SourceRef']['Entity'] = tabela      # o mesmo objeto serve à ordenação
    proj['queryRef'] = tabela + '.' + medida
    return v


def seletor_mes():
    """A lista suspensa do mês, no estilo dos seletores da Visão Geral. Fica sem nada marcado:
    nesse estado as medidas usam o último mês completo, e a caixa do período diz qual é."""
    v = PO.seletor('slicer_mesano', 'Meses Volumes', 'Mês/Ano', '', X_SEL, Y_SEL, W_SEL, H_SEL, 2000, 2000)
    obj = v['visual']['objects']
    del obj['general']                                   # sem mês marcado de saída
    del obj['selection'][0]['properties']['strictSingleSelect']      # dá para desmarcar e voltar ao mês padrão
    obj['items'][0]['properties']['textSize'] = PO.L('20D')          # letra de TV (os seletores da Visão Geral usam 16)
    return v


VISUAIS = {VISUAL[k]: painel(k) for k in POS}
VISUAIS['slicer_mesano'] = seletor_mes()

page = copy.deepcopy(PO.page)
page['name'], page['displayName'] = PAGE_ID, 'Volumes'
fundo = page['objects']['background'][0]['properties']
fundo['color'] = PO.cor(PAG)
fundo['image']['image']['name'] = PO.L("'" + IMAGEM + "'")
fundo['image']['image']['url']['expr']['ResourcePackageItem']['ItemName'] = IMAGEM

if __name__ == '__main__':
    destino = PO.PAGES / PAGE_ID
    if (destino / 'visuals').exists():
        shutil.rmtree(destino / 'visuals')
    for nome, v in VISUAIS.items():
        d = destino / 'visuals' / nome
        d.mkdir(parents=True)
        (d / 'visual.json').write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding='utf-8')
    (destino / 'page.json').write_text(json.dumps(page, indent=2, ensure_ascii=False), encoding='utf-8')
    print('OK:', len(VISUAIS), 'visuais escritos em', PAGE_ID)
    for nome, v in VISUAIS.items():
        p = v['position']
        print('   %-18s x=%4d y=%4d  %4dx%-4d z=%d' % (nome, p['x'], p['y'], p['width'], p['height'], p['z']))
