# -*- coding: utf-8 -*-
"""Escreve a página "Indicadores Químicos" no formato PBIR, na moldura de PADRAO.md.

Oito visuais sobre o fundo com o cabeçalho: os cartões, os dois blocos (consumo e
autonomia), o resumo, a legenda e a caixa do mês exibido (HTML, medidas 'HTML Qui ...'
de gerar_qui.py), o estado dos dados (a medida [HTML v2 Dados], a mesma da Visão Geral
v2) e a lista suspensa Mês, nativa.

Só grava os visuais desta lista, na pasta desta página. Não apaga nada: se um visual sair
da lista, apague a pasta dele à mão em definition/pages/<página>/visuals.
"""
import copy, json
import pagina_op as PO
import gerar_qui as GQ
import fundo_padrao

PAGE_ID = 'c4e1a7f3b9d20e6a5f81'
NOME_PAGINA = 'Indicadores Químicos'
IMAGEM = fundo_padrao.PAGINAS['quimicos'][0]          # fundo_pagina_quimicos.png, já registrada em report.json
# A opção que já vem marcada (tabela Meses). "Último mês" acompanha a planilha sozinho. Com None, a lista
# fica sem nada marcado (mostra "Tudo") e as medidas usam o último mês com leitura do mesmo jeito.
MES_PADRAO = 'Último mês'


def painel(nome, tabela, medida, pos):
    x, y, w, h, z = pos
    v = PO.painel(nome, medida, x, y, w, h, z, z)
    proj = v['visual']['query']['queryState']['content']['projections'][0]
    proj['field']['Measure']['Expression']['SourceRef']['Entity'] = tabela        # o mesmo objeto serve à ordenação
    proj['queryRef'] = tabela + '.' + medida
    return v


def seletor_mes():
    x, y, w, h = GQ.SELETOR
    v = PO.seletor('qui_seletor_mes', 'Meses', 'Período', MES_PADRAO or '', x, y, w, h, 2000, 2000)
    # letra de 20 pt (o padrão de pagina_op é 16): a página é vista de longe, na TV
    v['visual']['objects']['items'][0]['properties']['textSize'] = PO.L('20D')
    if MES_PADRAO is None:          # sem seleção salva: escolha única, mas não obrigatória
        del v['visual']['objects']['general']
        del v['visual']['objects']['selection'][0]['properties']['strictSingleSelect']
    campo = v['visual']['query']['queryState']['Values']['projections'][0]['field']
    # do mês mais recente para o mais antigo: "Último mês" fica no alto da lista
    v['visual']['query']['sortDefinition'] = {'sort': [{'field': campo, 'direction': 'Descending'}]}
    return v


VISUAIS = {'qui_' + k: painel('qui_' + k, GQ.TABELA, GQ.NOME[k], GQ.POS[k]) for k in GQ.POS}
VISUAIS['qui_dados'] = painel('qui_dados', 'Medidas HTML v2', 'HTML v2 Dados', GQ.POS_DADOS)
VISUAIS['qui_seletor_mes'] = seletor_mes()

page = copy.deepcopy(PO.page)
page['name'], page['displayName'] = PAGE_ID, NOME_PAGINA
fundo = page['objects']['background'][0]['properties']
fundo['color'] = PO.cor(GQ.PAG)
fundo['image']['image']['name'] = PO.L("'" + IMAGEM + "'")
fundo['image']['image']['url']['expr']['ResourcePackageItem']['ItemName'] = IMAGEM

if __name__ == '__main__':
    destino = PO.PAGES / PAGE_ID
    for nome, v in VISUAIS.items():
        d = destino / 'visuals' / nome
        d.mkdir(parents=True, exist_ok=True)
        (d / 'visual.json').write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding='utf-8')
    (destino / 'page.json').write_text(json.dumps(page, indent=2, ensure_ascii=False), encoding='utf-8')
    print('OK:', len(VISUAIS), 'visuais escritos em', PAGE_ID)
    for nome, v in VISUAIS.items():
        p = v['position']
        print('   %-20s x=%4d y=%4d  %4dx%-4d z=%d' % (nome, p['x'], p['y'], p['width'], p['height'], p['z']))
