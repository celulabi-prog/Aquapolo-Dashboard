# -*- coding: utf-8 -*-
"""
Molde ÚNICO do HTML dos blocos da página Volumes, no padrão da Visão Geral v2 (PADRAO.md).

Toda função recebe apenas TEXTO já pronto e devolve HTML. Nenhuma conta aqui.
Isso permite usar o mesmo molde de dois jeitos:
  - preview .......: os valores são números já formatados  -> vira uma página que eu renderizo
  - gerador de DAX : os valores são pedaços de DAX         -> vira a medida do Power BI
Como o molde é o mesmo, o que aparece no preview é o que o Power BI desenha.

As peças comuns (medidor, variação, marcas de situação, aba do indicador, contadores)
vêm de molde_v2.py; aqui fica só a forma dos blocos desta página.
Nada de aspas duplas aqui dentro: o HTML vira literal de string no DAX.
"""
import indicadores_op as IX
import molde_v2 as M
from molde_v2 import RESET, ICONE, DICA_CSS, RAIZ, MARCA, SETA
from estilo import *

TRACO = '&#8212;'
PONTO = ' &#183; '
M3D = 'm&#179;/d'
CAIXA = 'background:' + PAINEL + ';border:1px solid ' + LINHA + ';border-radius:3px;'
BLOCO = RAIZ + 'display:flex;flex-direction:column;' + CAIXA + "'>"
ROT = "<div style='font-size:17px;line-height:22px;color:" + SEC + ";white-space:nowrap'>"
DIVISOR = "<div style='width:1px;height:64px;flex:none;background:" + LINHA + "'></div>"
TINTA_FOCO = 'rgba(58,167,242,0.16)'          # fundo do mês em foco no histórico
TINTA_SIT = {'f': 'rgba(' + RGB['f'] + ',' + TINTA['f'] + ')', 'a': 'rgba(' + RGB['a'] + ',' + TINTA['a'] + ')'}


def sem_dados():
    return (RESET + RAIZ + 'display:flex;align-items:center;justify-content:center;' + CAIXA
            + 'font-size:18px;color:' + SEC + "'>Sem dados para o mês selecionado</div>")


def titulo(nome, contexto):
    """Barra de título de um bloco: o nome à esquerda e, à direita, o contexto em letra menor."""
    return ("<div style='height:" + str(H_TIT) + "px;flex:none;display:flex;align-items:center;gap:12px;padding:0 16px;"
            "background:" + CAB_CALMO + ";border-bottom:1px solid " + LINHA + ";white-space:nowrap'>"
            "<span style='font-size:24px;font-weight:700;line-height:30px'>" + nome + "</span>"
            "<span style='margin-left:auto;display:flex;align-items:center;gap:8px;font-size:16px;color:" + SEC + "'>"
            + contexto + "</span></div>")


def numero(valor, unidade, tam=44, cor=TEXTO):
    """Um número grande com a unidade pequena ao lado."""
    return ("<div style='display:flex;align-items:baseline;gap:8px;white-space:nowrap'>"
            "<span style='font-size:" + str(tam) + "px;font-weight:700;line-height:50px;color:" + cor + "'>" + valor + "</span>"
            "<span style='font-size:20px;color:" + SEC + "'>" + unidade + "</span></div>")


def marca_caixa(marca, larg=22):
    """A marca de situação numa caixa de largura fixa: círculo, triângulo e losango têm larguras diferentes."""
    return ("<span style='width:" + str(larg) + "px;flex:none;display:flex;align-items:center;justify-content:center'>"
            + marca + "</span>")


# ------------------------------------------------------------ aba de detalhe
def celula(rotulo, valor, abaixo=''):
    """Uma informação da aba: rótulo pequeno, o dado em destaque e, embaixo, um complemento."""
    return ("<div><div style='font-size:16px;color:" + SEC + "'>" + rotulo + "</div>"
            "<div style='font-size:22px;font-weight:700;color:" + TEXTO + "'>" + valor + "</div>"
            + ("<div style='font-size:18px;font-weight:600;color:" + CLARO + "'>" + abaixo + "</div>" if abaixo else '')
            + "</div>")


def aba(t, onde, celulas):
    """A aba que abre ao passar o mouse num mês (linha do histórico ou coluna do mês a mês). Mesmo
    desenho da aba do indicador (molde_v2.dica). `onde` é a posição dentro do visual: a aba não sai
    do retângulo dele. t: titulo, sub, cor, situacao. Não recebe o mouse."""
    return ("<div class='dc' style='position:absolute;" + onde + ";z-index:9;pointer-events:none;"
            "padding:10px 16px 12px 16px;background:#04182a;border:1px solid " + BOTAO_B
            + ";border-radius:6px;box-shadow:0 8px 22px rgba(0,0,0,0.6);font-size:16px;font-weight:400;"
            "line-height:1.3;text-align:left;white-space:nowrap'>"
            "<div style='display:flex;align-items:baseline;gap:9px'>"
            "<b style='font-size:22px;color:" + TEXTO + "'>" + t['titulo'] + "</b>"
            "<span style='font-size:18px;color:" + SEC + "'>" + t['sub'] + "</span>"
            "<b style='margin-left:auto;padding-left:28px;font-size:20px;color:" + t['cor'] + "'>" + t['situacao'] + "</b></div>"
            "<div style='display:flex;gap:28px;margin-top:6px'>" + celulas + "</div></div>")


def sem_comparacao(txt, alt):
    """No lugar da variação, quando não há mês anterior (ou leitura) para comparar."""
    return ("<div style='font-size:16px;line-height:" + str(alt) + "px;color:" + SEC + ";white-space:nowrap'>" + txt
            + "</div>")


SEM_ANT_CARTAO = sem_comparacao('sem mês anterior para comparar', 32)
SEM_ANT_LINHA = sem_comparacao('sem comparação', 20)


# --------------------------------------------------------------------- cartões
CARTAO = (RAIZ + 'display:flex;align-items:center;gap:24px;padding:0 20px 0 18px;border-radius:3px;')
CARTAO_CALMO = CARTAO + 'background:' + PAINEL + ';border:1px solid ' + LINHA + ';border-left:6px solid ' + LINHA + "'>"


def card_meta(d):
    """d: meta, meta_ls."""
    return RESET + (
        CARTAO_CALMO
        + "<div style='flex:1'>" + ROT + "Meta contratual" + PONTO + "Clientes</div>" + numero(d['meta'], M3D) + "</div>"
        + DIVISOR
        + "<div style='flex:0.7'>" + ROT + "Em vazão</div>" + numero(d['meta_ls'], 'L/s', 34, CLARO) + "</div></div>")


def card_volume(d):
    """d: rot, rot_ant, vol, ls, variacao (molde_v2.variacao ou sem_comparacao), ant (a linha do volume anterior)."""
    return RESET + (
        CARTAO_CALMO
        + "<div style='flex:1'>" + ROT + "Volume médio" + PONTO + d['rot'] + "</div>" + numero(d['vol'], M3D) + "</div>"
        + DIVISOR
        + "<div>" + ROT + "Vazão</div>" + numero(d['ls'], 'L/s', 34, CLARO) + "</div>"
        + DIVISOR
        + "<div style='width:236px;flex:none'>" + ROT + "Sobre " + d['rot_ant'] + "</div>" + d['variacao']
        + "<div style='font-size:16px;line-height:20px;color:" + SEC + ";white-space:nowrap'>" + d['ant']
        + "</div></div></div>")


def card_situacao(d):
    """d: borda, fundo, cor, marca, texto, meta, parcial (linha extra ou vazio), pct, medidor."""
    return RESET + (
        CARTAO + "gap:16px;background:" + d['fundo'] + ";border:1px solid " + d['borda'] + ";border-left:6px solid "
        + d['cor'] + "'>"
        + "<span style='width:34px;height:34px;flex:none;display:flex;align-items:center;justify-content:center;"
        + "transform:scale(1.7)'>" + d['marca'] + "</span>"
        + "<div style='flex:1;min-width:0;white-space:nowrap'>" + ROT + "Situação do volume</div>"
        + "<div style='font-size:28px;font-weight:700;line-height:34px;color:" + d['cor'] + "'>" + d['texto'] + "</div>"
        + "<div style='font-size:16px;line-height:20px;color:" + SEC + "'>" + d['meta'] + d['parcial'] + "</div></div>"
        + "<div style='flex:none;display:flex;flex-direction:column;align-items:flex-end;gap:4px'>"
        + "<div style='font-size:20px;font-weight:700;line-height:26px;white-space:nowrap;color:" + d['cor'] + "'>"
        + d['pct'] + "</div>" + d['medidor'] + "</div></div>")


# ------------------------------------------------------- resumo dos indicadores
def linha_resumo(L):
    """Um indicador: marca de situação, nome e meta; valor e percentual da meta; medidor com a
    variação sobre o mês anterior embaixo. L: borda, fundo, marca, nome, meta, valor, unidade,
    cor_valor, pct, cor_pct, medidor, variacao, dica."""
    return ("<div class='ind' style='position:relative;flex:1 1 0;min-height:0;display:grid;"
            "grid-template-columns:minmax(0,1fr) auto " + str(W_MED) + "px;column-gap:14px;align-items:center;"
            "padding:0 14px 0 10px;border-top:1px solid " + DIV + ";border-left:6px solid " + L['borda']
            + ";background:" + L['fundo'] + "'>"
            + "<div style='white-space:nowrap'><div style='display:flex;align-items:center;gap:8px'>"
            + marca_caixa(L['marca']) + "<span style='font-size:22px;font-weight:700;line-height:28px'>" + L['nome']
            + "</span></div><div style='font-size:16px;line-height:22px;color:" + SEC + "'>" + L['meta'] + "</div></div>"
            + "<div style='text-align:right;white-space:nowrap'><div><span style='font-size:38px;font-weight:700;"
            + "line-height:44px;color:" + L['cor_valor'] + "'>" + L['valor'] + "</span>"
            + "<span style='font-size:18px;color:" + SEC + "'>" + L['unidade'] + "</span></div>"
            + "<div style='font-size:18px;font-weight:700;line-height:24px;color:" + L['cor_pct'] + "'>" + L['pct']
            + "</div></div>"
            + "<div style='display:flex;flex-direction:column;justify-content:center;gap:4px'>" + L['medidor']
            + "<div style='padding-left:4px'>" + L['variacao'] + "</div></div>" + L['dica'] + "</div>")


def resumo(d, linhas):
    return RESET + DICA_CSS + (
        BLOCO + titulo('Resumo do mês', d['rot'] + PONTO + 'contra a meta e o mês anterior')
        + "<div style='flex:1;min-height:0;display:flex;flex-direction:column;margin-top:-1px'>" + linhas + "</div></div>")


# ------------------------------------------------------------ histórico mensal
GRADE_H = '92px minmax(0,1fr) 64px 56px 60px 60px 100px 88px'
LINHA_H = ('display:grid;grid-template-columns:' + GRADE_H + ';column-gap:10px;align-items:center;'
           'padding:0 14px 0 8px;white-space:nowrap;')
DIR = "<div style='text-align:right"


def linha_historico(L):
    """Um mês: marca de situação do volume, nome, barra, volume, vazão, Blend, Perdas, dias com
    leitura e variação sobre o mês anterior. L: borda, fundo, marca, rot, cor_rot, peso, larg, vol,
    ls, blend, cor_blend, perdas, cor_perdas, dias, variacao, dica."""
    return ("<div class='ind' style='position:relative;flex:0 1 " + str(LINHA_MES) + "px;min-height:0;" + LINHA_H
            + "border-top:1px solid " + DIV + ";border-left:6px solid " + L['borda'] + ";background:" + L['fundo']
            + ";font-size:16px;line-height:20px'>"
            + "<div style='display:flex;align-items:center;gap:6px;font-weight:" + L['peso'] + ";color:" + L['cor_rot'] + "'>"
            + marca_caixa(L['marca']) + L['rot'] + "</div>"
            + "<div style='height:10px;background:" + TRILHO + "'><div style='width:" + L['larg'] + "%;height:10px;background:"
            + AZUL + "'></div></div>"
            + DIR + ";font-weight:700'>" + L['vol'] + "</div>"
            + DIR + ";color:" + CLARO + "'>" + L['ls'] + "</div>"
            + DIR + ";font-weight:600;color:" + L['cor_blend'] + "'>" + L['blend'] + "</div>"
            + DIR + ";font-weight:600;color:" + L['cor_perdas'] + "'>" + L['perdas'] + "</div>"
            + DIR + ";color:" + CLARO + "'>" + L['dias'] + "</div>"
            + "<div style='display:flex;justify-content:flex-end'>" + L['variacao'] + "</div>" + L['dica'] + "</div>")


SEM_VAR = "<span style='color:" + SEC + "'>" + TRACO + "</span>"       # mês sem mês anterior para comparar


def parcial(dias):
    """O número de dias de um mês parcial, com o aviso ao lado."""
    return dias + "<span style='color:" + SEC + "'>" + PONTO + "parcial</span>"


def historico(d, linhas):
    """d: contexto, media, media_ls, min, min_mes, max, max_mes."""
    th = lambda t, lado='right': "<div style='text-align:" + lado + "'>" + t + "</div>"
    forte = lambda t: "<b style='font-size:18px;color:" + TEXTO + "'>" + t + "</b>"
    return RESET + DICA_CSS + (
        BLOCO + titulo('Histórico mensal' + PONTO + 'Clientes', d['contexto'])
        + "<div style='height:30px;flex:none;" + LINHA_H + "border-left:6px solid transparent;font-size:16px;"
        + "font-weight:600;color:" + SEC + "'>"
        + th('Mês', 'left;padding-left:28px') + "<div></div>" + th(M3D) + th('L/s') + th('Blend') + th('Perdas')
        + th('Dias') + th('Variação') + "</div>"
        + "<div style='flex:1;min-height:0;display:flex;flex-direction:column'>" + linhas
        + "<div style='flex:1 1 0;min-height:0;border-top:1px solid " + DIV + "'></div></div>"
        + "<div style='height:40px;flex:none;display:flex;align-items:center;gap:6px;padding:0 16px;background:" + CAB_CALMO
        + ";border-top:1px solid " + LINHA + ";font-size:16px;color:" + SEC + ";white-space:nowrap'>"
        + "<span>Média</span>" + forte(d['media']) + "<span>" + M3D + PONTO + d['media_ls'] + " L/s</span>"
        + "<span style='margin-left:auto'>Mín.</span>" + forte(d['min']) + "<span>(" + d['min_mes'] + ")" + PONTO
        + "Máx.</span>" + forte(d['max']) + "<span>(" + d['max_mes'] + ")</span></div></div>")


# ----------------------------------------------------------------- diagnóstico
def linha_diagnostico(L):
    """L: rotulo, valor e, opcionais, sub (sob o rótulo), cor (do valor), unidade (False = sem m³/d), lado."""
    sub = ("<div style='font-size:16px;line-height:20px;color:" + SEC + "'>" + L['sub'] + "</div>") if L.get('sub') else ''
    unid = ("<span style='font-size:16px;font-weight:400;color:" + SEC + "'> " + M3D + "</span>") if L.get('unidade', True) else ''
    return ("<div style='flex:1 1 0;min-height:0;display:flex;align-items:center;gap:12px;padding:0 16px;"
            "border-top:1px solid " + DIV + ";white-space:nowrap'>"
            + "<div style='flex:1;min-width:0'><div style='font-size:17px;line-height:22px;color:" + CLARO + "'>"
            + L['rotulo'] + "</div>" + sub + "</div>"
            + "<div style='font-size:24px;font-weight:700;line-height:30px;color:" + L.get('cor', TEXTO) + "'>"
            + L['valor'] + unid + "</div>"
            + "<div style='width:118px;flex:none;text-align:right;font-size:16px;color:" + SEC + "'>" + L.get('lado', '')
            + "</div></div>")


def forte(txt, cor=TEXTO):
    """Um trecho em destaque na frase do diagnóstico."""
    return "<b style='color:" + cor + "'>" + txt + "</b>"


def diagnostico(d, linhas):
    """d: contexto, frase."""
    return RESET + (
        BLOCO + titulo('Diagnóstico' + PONTO + 'Clientes', d['contexto'])
        + "<div style='flex:1;min-height:0;display:flex;flex-direction:column;margin-top:-1px'>" + linhas + "</div>"
        + "<div style='flex:none;margin:0 14px 14px 14px;padding:9px 14px 10px 14px;background:" + CAB_CALMO
        + ";border:1px solid " + LINHA + ";border-radius:3px;font-size:16px;line-height:24px;color:" + CLARO + "'>"
        + d['frase'] + "</div></div>")


# ------------------------------------------------- Blend e Perdas, mês a mês
# Colunas em HTML (e não em SVG): cada mês é um .ind, com a sua aba. A altura da coluna e a do
# tracejado do teto vêm em px; o resto é fixo. ALTO_PLOT (estilo.py) é a altura máxima da coluna.
BASE_TETO = 6 + H_NOMES                  # do fundo do bloco até a base das colunas
MES = ("<div style='width:100%;height:" + str(H_NOMES) + "px;flex:none;border-top:1px solid " + LINHA
       + ";text-align:center;font-size:16px;line-height:" + str(H_NOMES) + "px;white-space:nowrap;font-weight:")
CELULA_MES = ("<div class='ind' style='position:relative;flex:1 1 0;min-width:0;max-width:" + str(COL_MAX)
              + "px;display:flex;flex-direction:column;justify-content:flex-end;align-items:center'>")
VALOR_MES = ("<div style='height:" + str(H_ROT) + "px;flex:none;padding:0 4px;background:" + PAINEL
             + ";font-size:16px;font-weight:700;line-height:" + str(H_ROT) + "px;white-space:nowrap;color:")


def coluna_mes(B):
    """B: txt, cor_txt, h (px), cor, op, mes, cor_mes, peso, dica."""
    return (CELULA_MES + VALOR_MES + B['cor_txt'] + "'>" + B['txt'] + "</div>"
            + "<div style='width:60%;max-width:54px;height:" + B['h'] + "px;flex:none;background:" + B['cor']
            + ";opacity:" + B['op'] + "'></div>"
            + MES + B['peso'] + ";color:" + B['cor_mes'] + "'>" + B['mes'] + "</div>" + B['dica'] + "</div>")


def coluna_vazia(B):
    """Mês sem leitura do indicador: sem coluna, só o travessão e o nome do mês. B: mes, cor_mes, peso, dica."""
    return (CELULA_MES + VALOR_MES + SEC + "'>" + TRACO + "</div>"
            + MES + B['peso'] + ";color:" + B['cor_mes'] + "'>" + B['mes'] + "</div>" + B['dica'] + "</div>")


TRACEJADO = ("<svg width='34' height='4' viewBox='0 0 34 4' style='flex:none'><path d='M0 2h34' stroke='" + CLARO
             + "' stroke-width='2' stroke-dasharray='6 4'/></svg>")


def painel_mensal(d, colunas):
    """Colunas por mês com o tracejado do teto. d: titulo, contexto, teto, yt (a altura do tracejado,
    em px, contada do fundo do bloco)."""
    return RESET + DICA_CSS + (
        BLOCO + titulo(d['titulo'], TRACEJADO + "<span style='color:" + CLARO + "'>teto " + d['teto'] + "</span><span>"
                       + PONTO + d['contexto'] + "</span>")
        + "<div style='position:relative;flex:1;min-height:0;display:flex;justify-content:space-evenly;"
        + "padding:10px 12px 6px 12px'>"
        + "<div style='position:absolute;left:12px;right:12px;bottom:" + d['yt'] + "px;height:0;border-top:2px dashed "
        + CLARO + ";opacity:0.75'></div>"
        + colunas + "</div></div>")


# ------------------------------------------------------ cabeçalho: período em uso
X_ROT_SEL = X_SEL - X_CXP                # 397: onde começa o seletor, dentro do visual da caixa
W_CX = 340                               # a caixa do período, como na Visão Geral v2


def periodo(t):
    """A caixa do cabeçalho com o mês em uso e, à direita, o rótulo do seletor de mês (o seletor é
    nativo e fica por cima, logo abaixo do rótulo). Ao passar o mouse na caixa, abre embaixo o
    período com o ano e de onde veio o mês. t: rotulo, valor, completo, nota."""
    return (RESET + "<style>.cx:hover+.dt,.dt:hover{display:block!important}</style>" + RAIZ + "position:relative'>"
            + "<div class='cx' style='width:" + str(W_CX) + "px;height:" + str(H_CAB - 1) + "px;display:flex;"
            + "align-items:center;justify-content:flex-end;gap:14px;cursor:default'>"
            + "<svg width='36' height='36' viewBox='0 0 24 24' fill='none' stroke='" + AZUL + "' stroke-width='1.7' "
            + "stroke-linecap='round' stroke-linejoin='round' style='flex:none'>" + ICONE['calendario'] + "</svg>"
            + "<div style='white-space:nowrap'><div style='font-size:17px;line-height:22px;color:" + SEC + "'>" + t['rotulo']
            + "</div><div style='font-size:30px;font-weight:700;line-height:36px'>" + t['valor'] + "</div></div></div>"
            + "<div class='dt' style='display:none;position:absolute;top:" + str(H_CAB + 2) + "px;left:24px;width:max-content;padding:8px 14px 9px 14px;background:#04182a;border:1px solid " + BOTAO_B
            + ";border-radius:6px;box-shadow:0 8px 22px rgba(0,0,0,0.6)'>"
            + "<div style='font-size:18px;font-weight:700;white-space:nowrap'>" + t['completo'] + "</div>"
            + "<div style='margin-top:3px;font-size:16px;color:" + CLARO + ";white-space:nowrap'>" + t['nota'] + "</div></div>"
            + "<div style='position:absolute;left:" + str(X_ROT_SEL - 29) + "px;top:14px;width:1px;height:76px;background:"
            + LINHA + "'></div>"
            + "<div style='position:absolute;left:" + str(X_ROT_SEL) + "px;top:" + str(Y_SEL - 34) + "px;height:26px;"
            + "display:flex;align-items:center;gap:8px;font-size:17px;line-height:26px;color:" + SEC + ";white-space:nowrap'>"
            + "<svg width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='" + SEC + "' stroke-width='2' "
            + "stroke-linecap='round' stroke-linejoin='round' style='flex:none'>" + ICONE['funil'] + "</svg>"
            + "Mês de referência</div></div>")


# ----------------------------------------------------------- faixa de situação
def faixa(d, contadores):
    """O resumo da página, ao lado do estado dos dados: quantos dos indicadores do mês estão em
    cada situação. Não depende do mouse (o detalhe do estado dos dados abre por cima). d: rot, total."""
    return (RESET + RAIZ + "display:flex;align-items:center;justify-content:space-between;padding:0 28px 0 20px;"
            + CAIXA + "'>"
            + "<div style='white-space:nowrap'><div style='font-size:16px;font-weight:700;letter-spacing:1.5px;"
            + "line-height:20px;color:" + SEC + "'>VOLUMES" + PONTO + d['rot'] + "</div>"
            + "<div style='font-size:20px;font-weight:600;line-height:26px'>" + d['total'] + " indicadores</div></div>"
            + "<div style='width:1px;flex:none;height:40px;background:" + LINHA + "'></div>" + contadores + "</div>")


# -------------------------------------------------------------------- legenda
def legenda():
    div = "<div style='width:1px;height:22px;background:" + LINHA + "'></div>"
    item = lambda marca, txt, gap=8: ("<div style='display:flex;align-items:center;gap:" + str(gap)
                                      + "px;white-space:nowrap'>" + marca + "<span>" + txt + "</span></div>")
    seta = lambda c: ("<svg width='15' height='15' viewBox='0 0 16 16' fill='none' stroke='" + TEXTO + "' stroke-width='2.4' "
                      "stroke-linecap='round' stroke-linejoin='round' style='flex:none'><path d='" + c + "'/></svg>")
    medidor = ("<svg width='80' height='24' viewBox='0 0 107 32'><rect x='3' y='16' width='101' height='6' fill='" + TRILHO
               + "'/><rect x='66' y='16' width='38' height='6' fill='" + ZONA + "'/><path d='M66 11v16' stroke='" + TEXTO
               + "' stroke-width='2'/><path d='M78 2h12l-6 9z' fill='" + TEXTO + "'/><path d='M84 10v17' stroke='" + TEXTO
               + "' stroke-width='3'/></svg>")
    mouse = ("<svg width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='" + CLARO + "' stroke-width='2' "
             "stroke-linecap='round' stroke-linejoin='round' style='flex:none'><path d='M5 3l14 8-6 2-2 6z'/></svg>")
    return (RESET + RAIZ + "display:flex;align-items:center;justify-content:space-between;padding:0 18px;border:1px solid "
            + LINHA + ";border-radius:3px;font-size:16px;color:" + CLARO + "'>"
            + item("<span style='width:14px;height:14px;flex:none;border-radius:50%;background:" + DENTRO + "'></span>",
                   'Dentro da meta')
            + item("<span style='width:0;height:0;flex:none;border-left:8px solid transparent;border-right:8px solid "
                   "transparent;border-bottom:14px solid " + ATENCAO + "'></span>",
                   'Atenção: até %d%% fora' % (IX.TOLERANCIA * 100))
            + item("<span style='width:12px;height:12px;flex:none;background:" + FORA + ";transform:rotate(45deg)'></span>",
                   'Fora da meta', 10)
            + item("<span style='width:14px;height:14px;flex:none;border-radius:50%;border:2px solid " + SEC + "'></span>",
                   'Sem leitura')
            + div + item(medidor, 'Faixa verde = meta' + PONTO + 'ponteiro = valor', 10)
            + div + item(TRACEJADO, 'Tracejado = teto', 10)
            + div + "<div style='display:flex;align-items:center;gap:4px;white-space:nowrap'>" + seta(SETA['+'])
            + seta(SETA['-']) + "<span style='margin-left:4px'>Variação sobre o mês anterior</span></div>"
            + div + item(mouse, 'Passe o mouse num indicador ou num mês: abre o detalhe')
            + "</div>")
