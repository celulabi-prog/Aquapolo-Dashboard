# -*- coding: utf-8 -*-
"""Grade da página Energia, na moldura da Visão Geral v2 (veja PADRAO.md).

As cores e as letras vêm de estilo_v2.py; aqui ficam só as posições dos visuais.
Fonte única do gerador de DAX (gerar_en.py) e do escritor dos visuais (pagina_en.py):
o tamanho que a medida desenha é o tamanho do visual.
"""
from estilo_v2 import MARG, LARG, H_CAB, Y_SIT, H_SIT, W_DADOS, Y_LEG, H_LEG

# ---- conteúdo: duas faixas (y de 112 a 952) ---------------------------------
Y_TOPO, H_TOPO = 112, 432            # a planta e os dois blocos de linhas
Y_COMP, H_COMP = 560, 392            # o comparativo mensal (colunas, tabela e rosca)
VAO = 20
W_PLANTA, W_BLOCO = 328, 760         # 328 + 20 + 760 + 20 + 760 = 1888
X_CONSUMO = MARG + W_PLANTA + VAO                 # 364
X_PERDAS = X_CONSUMO + W_BLOCO + VAO              # 1144
H_TITULO = 64                        # faixa do título dos blocos de linhas
W_MEDIDOR = 220                      # medidor das linhas
W_MEDIDOR_PLANTA = W_PLANTA - 4 - 32              # 292: a largura útil do bloco da planta

# o comparativo: três painéis lado a lado
W_COLUNAS, W_TABELA = 720, 640
W_ROSCA = LARG - W_COLUNAS - W_TABELA - 2 * VAO   # 488
H_TIT_COMP = 52                      # faixa do título de cada painel
FOLGA_COMP = 15                      # folga lateral do miolo de cada painel
W_SVG_COLUNAS = W_COLUNAS - 2 - 2 * FOLGA_COMP    # 688
W_SVG_ROSCA = W_ROSCA - 2 - 2 * FOLGA_COMP        # 456
H_SVG = H_COMP - 2 - H_TIT_COMP - 10 - 8          # 322

# ---- cabeçalho: caixa do mês de referência e as três segmentações ------------
X_CXP, W_CXP, H_CXP = 1233, 1904 - 1233, 172      # o visual da caixa (o detalhe abre embaixo)
W_CAIXA = 267                        # a caixa "Mês de referência", encostada à esquerda do visual
X_DIV = 1519                         # divisor entre a caixa e os filtros
X_ROT = 1536                         # rótulos "Ano" e "Área"
H_SEG = 46                           # letra das segmentações em 20 pt (página vista na TV)
Y_SEG1, Y_SEG2 = 5, 53               # as duas linhas de filtros
X_ANO, W_ANO = 1584, 106
X_ROT_MES = 1700                     # rótulo "Mês"
X_MES, W_MES = 1746, 158
X_AREA, W_AREA = 1584, 320

# ---- os visuais HTML: (x, y, largura, altura, z) -----------------------------
# "periodo" é mais alto que o cabeçalho: o detalhe abre embaixo, sobre a faixa do título
# do bloco de perdas (que não responde ao mouse). "dados" ocupa a faixa de situação
# inteira: o detalhe abre à direita, por cima do resumo (que também não responde).
POS = {
    'legenda':     (MARG, Y_LEG, LARG, H_LEG, 0),
    'comparativo': (MARG, Y_COMP, LARG, H_COMP, 1),
    'planta':      (MARG, Y_TOPO, W_PLANTA, H_TOPO, 2),
    'consumo':     (X_CONSUMO, Y_TOPO, W_BLOCO, H_TOPO, 3),
    'perdas':      (X_PERDAS, Y_TOPO, W_BLOCO, H_TOPO, 4),
    'resumo':      (MARG + W_DADOS + 12, Y_SIT, LARG - W_DADOS - 12, H_SIT, 6),
    'dados':       (MARG, Y_SIT, LARG, H_SIT, 1000),
    'periodo':     (X_CXP, 0, W_CXP, H_CXP, 1100),
}
# ---- as segmentações nativas: (tabela, coluna, x, y, largura, z) -------------
SEGS = {
    'seg_en_ano':  ('Energia Ano', 'Ano', X_ANO, Y_SEG1, W_ANO, 2000),
    'seg_en_mes':  ('Energia Mês', 'Mês', X_MES, Y_SEG1, W_MES, 2100),
    'seg_en_area': ('Energia Área', 'Área', X_AREA, Y_SEG2, W_AREA, 2200),
}
