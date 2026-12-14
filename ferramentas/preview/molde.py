# -*- coding: utf-8 -*-
"""
Molde ÚNICO do HTML dos painéis da página Volumes.

Toda função recebe apenas TEXTO já pronto e devolve HTML. Nenhuma conta aqui.
Isso permite usar o mesmo molde de dois jeitos:
  - preview .......: os valores são números já formatados  -> vira uma página que eu renderizo
  - gerador de DAX : os valores são pedaços de DAX         -> vira a medida do Power BI
Como o molde é o mesmo, o que aparece no preview é o que o Power BI desenha.

A página lê só a planilha 'Dados BI': vazão dos clientes, Blend e Perdas.
Nada de aspas duplas aqui dentro: o HTML vira literal de string no DAX.
"""
from estilo import *

RESET = ("<style>html,body{margin:0;padding:0;height:100%;overflow:hidden}"
         "*{box-sizing:border-box}</style>")
FONTE = "font-family:Segoe UI,sans-serif;"


def _rot(t):
    return "<div style='font-size:11px;color:" + SEC + "'>" + t + "</div>"


# ------------------------------------------------------------------ cabeçalho
def cabecalho(d):
    pt = ("<span style='display:inline-block;width:7px;height:7px;border-radius:50%;"
          "margin-right:5px;background:")
    return RESET + (
        "<div style='" + FONTE + "position:relative;height:100vh;"
        "background:linear-gradient(100deg,#0c2038 0%,#133053 58%,#17436f 100%);"
        "border:1px solid " + BORDA + ";border-radius:8px'>"
        + "<div style='position:absolute;left:22px;top:24px'>"
        + "<div style='font-size:26px;font-weight:800;color:#fff;line-height:1;letter-spacing:-0.6px'>Aquapolo</div>"
        + "<div style='margin-top:5px;font-size:10px;color:#9dc2e6'>GS Inima &nbsp;|&nbsp; Sabesp</div></div>"
        + "<div style='position:absolute;left:196px;top:24px;width:1px;height:44px;background:#2d5c8a'></div>"
        + "<div style='position:absolute;left:220px;top:25px'>"
        + "<div style='font-size:19px;font-weight:700;color:#fff;line-height:1.1'>Painel Operacional</div>"
        + "<div style='margin-top:4px;font-size:11px;color:#8fb6dd'>Volumes, blend e perdas</div></div>"
        + "<div style='position:absolute;left:1040px;top:40px;font-size:10px;color:#9dc2e6'>"
        + pt + VERDE + "'></span>Dentro da meta &nbsp;&nbsp;"
        + pt + AMARELO + "'></span>Atenção &nbsp;&nbsp;"
        + pt + VERMELHO + "'></span>Fora da meta</div>"
        + "<div style='position:absolute;right:20px;top:28px;text-align:right'>"
        + "<div style='font-size:10px;color:#8fb6dd'>Última leitura</div>"
        + "<div style='margin-top:3px;font-size:13px;font-weight:600;color:#cfe4fa'>" + d['ult'] + "</div></div>"
        + "</div>")


# --------------------------------------------------------------------- cartões
def card_meta(d):
    div = "<div style='width:1px;height:58px;background:" + BORDA + ";flex:none'></div>"
    return RESET + (
        "<div style='" + FONTE + CARD + ";flex-direction:row;align-items:center;padding:0 22px;gap:22px'>"
        + "<div style='flex:1.2'>" + _rot('Meta contratual &#183; Clientes')
        + "<div style='font-size:32px;font-weight:700;color:#fff;line-height:1.05;margin-top:2px'>" + d['meta'] + "</div>"
        + "<div style='font-size:10.5px;color:" + SEC + "'>m&#179;/d</div></div>"
        + div
        + "<div style='flex:0.9'>" + _rot('Vazão')
        + "<div style='font-size:27px;font-weight:700;color:#cfe4fa;line-height:1.05;margin-top:2px'>" + d['meta_ls'] + "</div>"
        + "<div style='font-size:10.5px;color:" + SEC + "'>L/s</div></div></div>")


def card_volume(d):
    div = "<div style='width:1px;height:58px;background:" + BORDA + ";flex:none'></div>"
    return RESET + (
        "<div style='" + FONTE + CARD + ";flex-direction:row;align-items:center;padding:0 22px;gap:22px'>"
        + "<div style='flex:1.2'>" + _rot('Volume médio &#183; ' + d['rot'])
        + "<div style='font-size:32px;font-weight:700;color:#fff;line-height:1.05;margin-top:2px'>" + d['vol'] + "</div>"
        + "<div style='font-size:10.5px;color:" + SEC + "'>m&#179;/d</div></div>"
        + div
        + "<div style='flex:0.9'>" + _rot('Vazão')
        + "<div style='font-size:27px;font-weight:700;color:#cfe4fa;line-height:1.05;margin-top:2px'>" + d['ls'] + "</div>"
        + "<div style='font-size:10.5px;color:" + SEC + "'>L/s</div></div>"
        + div
        + "<div style='flex:1.1'>" + _rot('vs. ' + d['rot_ant'])
        + "<div style='font-size:24px;font-weight:700;margin-top:2px;line-height:1.05;color:" + d['cor_var'] + "'>"
        + d['seta_var'] + " " + d['var_mes'] + "</div>"
        + "<div style='font-size:10.5px;color:" + SEC + "'>volume anterior " + d['ant'] + "</div></div>"
        + "</div>")


def card_situacao(d):
    return RESET + (
        "<div style='" + FONTE + CARD + ";flex-direction:row;align-items:center;padding:0 22px;gap:16px'>"
        + "<div style='width:44px;height:44px;flex:none;border-radius:50%;border:2px solid " + d['cor']
        + ";color:" + d['cor'] + ";font-size:22px;font-weight:700;display:flex;align-items:center;"
        + "justify-content:center'>" + d['icone'] + "</div>"
        + "<div><div style='font-size:11px;color:" + SEC + "'>Situação do volume</div>"
        + "<div style='font-size:22px;font-weight:700;line-height:1.2;color:" + d['cor'] + "'>" + d['texto'] + "</div>"
        + "<div style='font-size:10.5px;color:" + SEC + ";margin-top:2px'>" + d['sub'] + "</div></div></div>")


# ------------------------------------------------------- resumo dos indicadores
def linha_resumo(L):
    """Uma linha por indicador: valor do mês, barra até a meta, % da meta e variação."""
    return ("<tr style='border-top:1px solid " + TRILHO + "'>"
            + "<td style='padding:0 6px 0 14px'><div style='color:" + BRANCO + ";font-weight:700;font-size:12px'>"
            + L['nome'] + "</div><div style='color:" + TER + ";font-size:9.5px;margin-top:2px'>" + L['meta'] + "</div></td>"
            + "<td style='text-align:right;padding:0 6px;color:#fff;font-weight:700;font-size:13px;white-space:nowrap'>"
            + L['valor'] + "</td>"
            + "<td style='padding:0 8px'><div style='position:relative;height:9px;background:" + TRILHO
            + ";border-radius:5px'><div style='width:" + L['larg'] + "%;height:9px;background:" + L['cor']
            + ";border-radius:5px'></div>"
            + "<div style='position:absolute;left:77%;top:-3px;height:15px;border-left:1px dashed rgba(255,255,255,0.65)'></div>"
            + "</div></td>"
            + "<td style='text-align:right;padding:0 4px;font-weight:700;font-size:11px;color:" + L['cor'] + "'>"
            + L['pct'] + "</td>"
            + "<td style='text-align:right;padding:0 6px;font-size:10.5px;font-weight:600;white-space:nowrap;color:"
            + L['cor_var'] + "'>" + L['var'] + "</td>"
            + "<td style='padding:0 12px 0 2px;text-align:center'><span style='display:inline-block;"
            + "width:9px;height:9px;border-radius:50%;background:" + L['cor'] + "'></span></td></tr>")


def resumo(d, linhas):
    th = ("<th style='font-size:9.5px;color:" + SEC + ";font-weight:600;letter-spacing:0.3px;"
          "padding:5px 6px;text-align:")
    return RESET + (
        "<div style='" + FONTE + CARD + "'>"
        + cabecalho_painel('RESUMO DO MÊS', d['rot'])
        + "<div style='flex:1;min-height:0;display:flex;flex-direction:column'>"
        + "<table style='width:100%;height:100%;border-collapse:collapse;font-size:11px;table-layout:fixed'>"
        + "<colgroup><col style='width:136px'><col style='width:96px'><col style='width:118px'>"
        + "<col style='width:48px'><col style='width:96px'><col style='width:37px'></colgroup>"
        + "<tr style='height:24px'>" + th + "left;padding-left:14px'>INDICADOR</th>" + th + "right'>NO MÊS</th>"
        + th + "left'>VS. META</th><th></th>" + th + "right'>VS. MÊS ANT.</th><th></th></tr>"
        + linhas + "</table></div></div>")


# ------------------------------------------------------------ histórico mensal
def linha_historico(L):
    return ("<tr style='border-top:1px solid " + TRILHO + ";background:" + L['fundo'] + "'>"
            + "<td style='padding:0 6px 0 16px;color:" + L['cor_rot'] + "'>" + L['rot'] + "</td>"
            + "<td style='padding:0 8px'><div style='height:13px;background:" + TRILHO
            + ";border-radius:3px'><div style='width:" + L['larg'] + "%;height:13px;background:" + BARRA
            + ";border-radius:3px'></div></div></td>"
            + "<td style='padding:0 6px;text-align:right;color:#fff;font-weight:600'>" + L['vol'] + "</td>"
            + "<td style='padding:0 6px;text-align:right;color:#cfe4fa'>" + L['ls'] + "</td>"
            + "<td style='padding:0 6px;text-align:right;color:" + L['cor_blend'] + "'>" + L['blend'] + "</td>"
            + "<td style='padding:0 6px;text-align:right;color:" + L['cor_perdas'] + "'>" + L['perdas'] + "</td>"
            + "<td style='padding:0 6px;text-align:right;color:" + L['cor_dias'] + "'>" + L['dias'] + "</td>"
            + "<td style='padding:0 16px 0 6px;text-align:right;font-weight:600;color:" + L['cor_var'] + "'>"
            + L['var'] + "</td></tr>")


def historico(d, linhas):
    th = ("<th style='font-size:9.5px;color:" + SEC + ";font-weight:600;letter-spacing:0.3px;"
          "padding:5px 6px;text-align:")
    return RESET + (
        "<div style='" + FONTE + CARD + "'>"
        + cabecalho_painel('HISTÓRICO MENSAL &#8212; CLIENTES', d['contexto'])
        + "<div style='flex:1;min-height:0;display:flex;flex-direction:column'>"
        + "<table style='width:100%;height:100%;border-collapse:collapse;font-size:11px;table-layout:fixed'>"
        + "<colgroup><col style='width:74px'><col style='width:150px'><col style='width:92px'>"
        + "<col style='width:64px'><col style='width:66px'><col style='width:66px'>"
        + "<col style='width:46px'><col style='width:162px'></colgroup>"
        + "<tr style='height:24px'>"
        + th + "left;padding-left:16px'>MÊS</th><th></th>"
        + th + "right'>m&#179;/d</th>" + th + "right'>L/S</th>" + th + "right'>BLEND</th>"
        + th + "right'>PERDAS</th>" + th + "right'>DIAS</th>"
        + th + "right;padding-right:16px'>VS. MÊS ANT.</th></tr>"
        + linhas + "</table></div>"
        + "<div style='padding:8px 16px;background:" + HEADBG + ";border-top:1px solid " + BORDA
        + ";display:flex;font-size:10.5px;color:" + SEC + "'>"
        + "<span>Média <b style='color:#fff;font-size:12px'>" + d['media'] + "</b> &#183; "
        + d['media_ls'] + " L/s</span>"
        + "<span style='margin-left:auto'>Mín <b style='color:#fff'>" + d['min'] + "</b> (" + d['min_mes']
        + ") &nbsp;&#183;&nbsp; Máx <b style='color:#fff'>" + d['max'] + "</b> (" + d['max_mes']
        + ")</span></div></div>")


# ----------------------------------------------------------------- diagnóstico
def linha_diagnostico(L):
    sub = ("<div style='font-size:9.5px;color:" + TER + ";margin-top:1px'>" + L['sub'] + "</div>") if L.get('sub') else ''
    unid = ("<span style='font-size:10.5px;color:" + SEC + ";font-weight:400'> m&#179;/d</span>") if L.get('unidade', True) else ''
    return ("<tr style='border-bottom:1px solid " + TRILHO + "'>"
            + "<td style='padding:10px 16px;color:" + SEC + ";font-size:11px'>" + L['rotulo'] + sub + "</td>"
            + "<td style='padding:10px 10px;text-align:right;font-weight:700;font-size:18px;"
            + "white-space:nowrap;color:" + L.get('cor', BRANCO) + "'>" + L['valor'] + unid + "</td>"
            + "<td style='padding:10px 16px 10px 4px;text-align:right;color:" + SEC
            + ";font-size:10.5px;white-space:nowrap'>" + L.get('lado', '') + "</td></tr>")


def diagnostico(d, linhas):
    return RESET + (
        "<div style='" + FONTE + CARD + "'>"
        + cabecalho_painel('DIAGNÓSTICO &#8212; CLIENTES', d['contexto'])
        + "<div style='flex:1;min-height:0;display:flex;flex-direction:column'>"
        + "<table style='width:100%;height:100%;border-collapse:collapse'>" + linhas + "</table></div>"
        + "<div style='margin:0 16px 16px 16px;padding:11px 13px;background:rgba(74,158,255,0.09);"
        + "border:1px solid #27527d;border-radius:8px;display:flex;gap:9px'>"
        + "<span style='color:" + AZUL + ";font-size:14px'>&#9432;</span>"
        + "<span style='font-size:11px;color:#b9d3ec;line-height:1.5'>" + d['frase'] + "</span></div></div>")


# ------------------------------------------------- blend e perdas, mês a mês
LARG_SVG, ALT_SVG = LARG2 - 24, 200
TOPO_R, NOMES_R = 24, 28                       # folgas: rótulo de cima e nomes dos meses
BASE_Y = ALT_SVG - NOMES_R                     # linha de base das colunas
ALTO_PLOT = BASE_Y - TOPO_R


def coluna_mes(B):
    return ("<rect x='" + B['x'] + "' y='" + B['y'] + "' width='" + B['w'] + "' height='" + B['h']
            + "' rx='3' fill='" + B['cor'] + "' fill-opacity='" + B['op'] + "'/>"
            + "<text x='" + B['cx'] + "' y='" + B['yr'] + "' fill='" + B['cor']
            + "' font-size='12' font-weight='700' text-anchor='middle' stroke='" + PANEL
            + "' stroke-width='3' paint-order='stroke'>" + B['txt'] + "</text>"
            + "<text x='" + B['cx'] + "' y='" + str(ALT_SVG - 8) + "' fill='" + B['cor_mes']
            + "' font-size='11.5' font-weight='" + B['peso'] + "' text-anchor='middle'>" + B['mes'] + "</text>")


def coluna_vazia(B):
    """Mês sem leitura do indicador: sem coluna, só o nome do mês e um travessão no lugar do valor."""
    return ("<text x='" + B['cx'] + "' y='" + str(BASE_Y - 8) + "' fill='" + TER
            + "' font-size='12' text-anchor='middle'>&#8212;</text>"
            + "<text x='" + B['cx'] + "' y='" + str(ALT_SVG - 8) + "' fill='" + B['cor_mes']
            + "' font-size='11.5' font-weight='" + B['peso'] + "' text-anchor='middle'>" + B['mes'] + "</text>")


def painel_mensal(d, colunas):
    """Colunas por mês com o tracejado do teto. d['ym'] = altura do tracejado no SVG."""
    return RESET + (
        "<div style='" + FONTE + CARD + "'>"
        + cabecalho_painel(d['titulo'], d['contexto'])
        + "<div style='flex:1;min-height:0;padding:4px 12px 6px 12px'>"
        + "<svg viewBox='0 0 " + str(LARG_SVG) + " " + str(ALT_SVG)
        + "' style='width:100%;height:100%;display:block' font-family='Segoe UI,sans-serif'>"
        + "<line x1='8' y1='" + str(BASE_Y) + "' x2='" + str(LARG_SVG - 8) + "' y2='" + str(BASE_Y)
        + "' stroke='#2a4d75' stroke-width='1'/>"
        + colunas
        + "<line x1='8' y1='" + d['ym'] + "' x2='" + str(LARG_SVG - 8) + "' y2='" + d['ym']
        + "' stroke='rgba(255,255,255,0.7)' stroke-width='1' stroke-dasharray='5 4'/>"
        + "<text x='" + str(LARG_SVG - 8) + "' y='" + d['yt'] + "' fill='" + CLARO
        + "' font-size='11' text-anchor='end'>" + d['meta'] + "</text>"
        + "</svg></div></div>")
