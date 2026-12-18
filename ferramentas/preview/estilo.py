# -*- coding: utf-8 -*-
"""Grade da página Volumes: fonte única do preview, do gerador de DAX e do escritor dos visuais.

A paleta, as letras e a moldura (cabeçalho, faixa de situação e legenda) são as da
Visão Geral v2: vêm de estilo_v2.py. Aqui fica só o que é desta página. Veja PADRAO.md.
"""
from estilo_v2 import *

# ---- conteúdo (x de 16 a 1904, y de 112 a 952) -------------------------------
VAO = 12                              # vão entre blocos
COL = [560, 780, 524]                 # resumo, histórico, diagnóstico
X = [MARG, MARG + COL[0] + VAO, MARG + COL[0] + COL[1] + 2 * VAO]       # 16, 588, 1380
Y_CARD, H_CARD = Y_COL, 116           # faixa dos cartões
Y_PAN, H_PAN = Y_CARD + H_CARD + VAO, 452          # 240: faixa dos três blocos
Y_VAR, H_VAR = Y_PAN + H_PAN + VAO, 248            # 704: Blend e Perdas por mês (termina em 952)
LARG2 = (LARG - VAO) // 2             # 938: cada um dos dois blocos de baixo
X2 = MARG + LARG2 + VAO               # 966

# ---- cabeçalho: caixa do período e o seletor de mês (nativo) ------------------
# A caixa é um visual só, da largura da área de filtros: à esquerda o período em uso, à direita o
# rótulo do seletor. Ela é mais alta que o cabeçalho: o detalhe abre embaixo, sobre os cartões
# (que por isso não têm nada que dependa do mouse).
X_CXP, W_CXP, H_CXP = 1233, 671, 204
X_SEL, Y_SEL, W_SEL, H_SEL = 1630, 53, 274, 42     # lista suspensa do mês, sob o rótulo

# ---- medidas dos blocos, usadas pelo molde e pelas contas das colunas ---------
H_TIT = 46                            # barra de título dos blocos
LINHA_MES = 36                        # altura máxima de uma linha do histórico
ABRE_ABAIXO = 6                       # histórico: as 6 primeiras linhas abrem a aba embaixo; as outras, em cima
W_MED = 172                           # largura do medidor no resumo
H_NOMES, H_ROT = 30, 22               # colunas por mês: faixa do nome do mês e do valor em cima da coluna
ALTO_PLOT = H_VAR - 2 - H_TIT - 10 - H_ROT - H_NOMES - 6      # 132: altura máxima de uma coluna
COL_MAX = 110                         # largura máxima da célula de um mês

# ---- os visuais HTML da página: (x, y, largura, altura, z) --------------------
# 'dados' é o mesmo visual da Visão Geral v2 (medida [HTML v2 Dados]): ocupa a faixa inteira,
# por cima, porque o detalhe dele abre à direita, sobre a faixa de situação.
POS = {
    'legenda':     (MARG, Y_LEG, LARG, H_LEG, 0),
    'meta':        (X[0], Y_CARD, COL[0], H_CARD, 1),
    'volume':      (X[1], Y_CARD, COL[1], H_CARD, 2),
    'situacao':    (X[2], Y_CARD, COL[2], H_CARD, 3),
    'resumo':      (X[0], Y_PAN, COL[0], H_PAN, 4),
    'historico':   (X[1], Y_PAN, COL[1], H_PAN, 5),
    'diagnostico': (X[2], Y_PAN, COL[2], H_PAN, 6),
    'blend':       (MARG, Y_VAR, LARG2, H_VAR, 7),
    'perdas':      (X2, Y_VAR, LARG2, H_VAR, 8),
    'faixa':       (MARG + W_DADOS + VAO, Y_SIT, LARG - W_DADOS - VAO, H_SIT, 9),
    'dados':       (MARG, Y_SIT, LARG, H_SIT, 1000),
    'periodo':     (X_CXP, 0, W_CXP, H_CXP, 1100),
}
