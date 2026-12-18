# -*- coding: utf-8 -*-
"""Escreve a página "Energia" no formato PBIR, na moldura da Visão Geral v2 (PADRAO.md).

    python pagina_en.py

Onze visuais sobre o fundo com o cabeçalho (fundo_pagina_energia.png, de fundo_padrao.py):
a caixa do mês de referência, a planta, os blocos de consumo por área e de perdas, o
comparativo mensal, o resumo, o estado dos dados (a medida [HTML v2 Dados], a mesma da
Visão Geral v2) e a legenda (HTML), mais as três segmentações nativas no cabeçalho:
Ano, Mês e Área. As posições vêm de estilo_en.py, as mesmas que gerar_en.py usa.

Ano e Mês são de escolha única e ficam sem nada marcado: sem escolha, as medidas usam o
último mês com leitura. Área aceita várias e tem "Selecionar tudo".

Só grava os visuais desta lista. Se um visual sair da lista, apague a pasta dele à mão em
definition/pages/pagina_energia/visuals.
"""
import copy, json
import pagina_op as PO
import gerar_en as GE
from estilo_v2 import PAG
from estilo_en import POS, SEGS, H_SEG

PAGE_ID = 'pagina_energia'
NOME_PAGINA = 'Energia'
IMAGEM = 'fundo_pagina_energia.png'
# (tabela, medida) de cada visual HTML
MEDIDA = {k: (GE.TABELA, nome) for k, nome in GE.NOME.items()}
MEDIDA['dados'] = ('Medidas HTML v2', 'HTML v2 Dados')


def painel(chave):
    x, y, w, h, z = POS[chave]
    tabela, medida = MEDIDA[chave]
    v = PO.painel('html_en_' + chave, medida, x, y, w, h, z, z)
    proj = v['visual']['query']['queryState']['content']['projections'][0]
    proj['field']['Measure']['Expression']['SourceRef']['Entity'] = tabela      # o mesmo objeto serve à ordenação
    proj['queryRef'] = tabela + '.' + medida
    return v


def segmentacao(nome):
    """Lista suspensa no estilo de pagina_op.seletor(), sem seleção gravada."""
    tabela, coluna, x, y, w, z = SEGS[nome]
    v = PO.seletor(nome, tabela, coluna, '', x, y, w, H_SEG, z, z)
    obj = v['visual']['objects']
    del obj['general']                                   # nada marcado: vale o último mês com leitura
    obj['items'][0]['properties']['textSize'] = PO.L('20D')   # letra maior: a página é vista numa TV
    varias = nome == 'seg_en_area'
    obj['selection'] = [{'properties': {'strictSingleSelect': PO.L('false' if varias else 'true'),
                                        'selectAllCheckboxEnabled': PO.L('true' if varias else 'false')}}]
    return v


VISUAIS = {'html_en_' + k: painel(k) for k in POS}
VISUAIS.update({nome: segmentacao(nome) for nome in SEGS})

page = copy.deepcopy(PO.page)
page['name'], page['displayName'] = PAGE_ID, NOME_PAGINA
fundo = page['objects']['background'][0]['properties']
fundo['color'] = PO.cor(PAG)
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
