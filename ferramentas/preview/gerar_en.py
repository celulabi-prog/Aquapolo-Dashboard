# -*- coding: utf-8 -*-
"""Gera as medidas de desenho da página Energia, no padrão da Visão Geral v2 (PADRAO.md).

    python gerar_en.py

Regrava, em 'Medidas Energia.tmdl', só as medidas das pastas SVG e HTML. As da pasta
Base (as contas: En Valor, En kWh, En Mês Ref...) ficam como estão no arquivo, e é lá
que se mexe nelas. Cada medida daqui tem duas partes:
  - a conta, em DAX, escrita por extenso abaixo (CONTA_...): é a mesma de antes do
    padrão v2, e as metas continuam nos trechos "EDITAR AQUI";
  - o desenho, montado com as peças de molde_v2.py (medidor, variação, marcas) e as
    cores de estilo_v2.py. As posições vêm de estilo_en.py.
Nada de aspas duplas no HTML: ele vira literal de string no DAX.
"""
import io, pathlib, re, uuid
import molde_v2 as M
from molde_op import RESET, ICONE
from estilo_v2 import *
from estilo_en import *

REPO = pathlib.Path(__file__).resolve().parents[2]
TABELA = 'Medidas Energia'
DESTINO = REPO / 'Dashboard - Aquapolo.SemanticModel' / 'definition' / 'tables' / (TABELA + '.tmdl')
TRACO, PONTO = '&#8212;', '&#183;'
FUNDO_ABA = '#04182a'                 # o fundo das abas da v2 (molde_v2.dica)


def F(expr):
    """Um valor que, no DAX, vem de uma expressão."""
    return '" & ' + expr + ' & "'


def texto(html):
    """Fecha o HTML montado pelo molde como um literal DAX."""
    return '"' + html + '"'


def lit(txt):
    return '"' + txt + '"'


def fx(expr):
    """Coordenada de SVG: uma casa e ponto decimal, seja qual for o idioma do relatório."""
    return 'FORMAT ( %s, "0.0", "en-US" )' % expr


def recuo(dax, n=1):
    return '\n'.join(('    ' * n + l) if l.strip() else l for l in dax.split('\n'))


# ------------------------------------------------------------------ situação
# A regra de sempre: dentro da meta, até 10% acima, além disso. "s" = sem meta, "n" = sem leitura.
SIT = 'SWITCH ( TRUE (), ISBLANK ( {v} ), "n", ISBLANK ( {t} ), "s", {v} <= {t}, "d", {v} <= {t} * 1.1, "a", "f" )'
COR_SIT = 'SWITCH ( _s, "f", "%s", "a", "%s", "d", "%s", "%s" )' % (FORA, ATENCAO, DENTRO, SEC)
NOME_SIT = 'SWITCH ( _s, "n", "Sem leitura", "s", "Sem meta", "d", "Dentro da meta", "a", "Atenção", "Fora da meta" )'
MARCA_SIT = 'SWITCH ( _s, "d", %s, "a", %s, "f", %s, %s )' % tuple(lit(M.MARCA_TV[k]) for k in 'dafs')
# O desvio em palavras, como na v2 (as metas desta página são todas "menor que").
FRASE = ('VAR _rz = DIVIDE ( _v, _t )\n'
         'VAR _pc = ROUND ( ABS ( _rz - 1 ) * 100, 0 )\n'
         'VAR _q = IF ( _rz >= 2, FORMAT ( ROUND ( _rz, 1 ), "#,0.0", "pt-BR" ) & " vezes a meta", '
         'IF ( _pc < 1, "menos de 1%", FORMAT ( _pc, "0" ) & "%" ) & " acima da meta" )')
META_TXT = 'SUBSTITUTE ( {tt}, "<", "&lt;" )'


# ------------------------------------------------------------------- medidor
def barra_escala(W):
    """Indicador sem meta: barra azul na escala do maior valor da lista (o desenho de molde_v2.medidor_escala)."""
    return M.sub(M.q(f'<svg width="{W}" height="32" viewBox="0 0 {W} 32" style="display:block;flex:none">'
                     f'<rect x="4" y="16" width="{W - 8}" height="6" fill="{TRILHO}"/>'
                     f'<rect x="4" y="16" width="§w§" height="6" fill="{AZUL}"/>'
                     '<path d="M§xt§ 3h10l-5 8z" fill="#f3f8fd"/><path d="M§x§ 10v16" stroke="#f3f8fd" stroke-width="2.5"/></svg>'),
                 x=F(fx('_x')), xt=F(fx('_x - 5')), w=F(fx('_x - 4')))


def dax_medidor(W):
    """O medidor da v2 (molde_v2.medidor, meta "menor que"), na forma que a situação pede.
    Usa os VAR _s, _cor, _x (o ponteiro) e _alem (valor além do fim do trilho)."""
    x99 = repr(M.escala(W)(99))
    pos = lambda d: {'x': F(fx('_x')), 'xt': F(fx('_x - %d' % d))}
    trecho = {'a': M.r1(M.escala(W)(99)), 'w': F(fx('_x - ' + x99))}
    alem = {'cor': F('_cor'), 'corte': F('IF ( _s = "a", "%s", "%s" )' % (CORTE['a'], CORTE['f']))}
    return ('SWITCH ( TRUE (), _s = "n", %s, _s = "s", %s, _s = "d", %s, _alem, %s, _s = "a", %s, %s )' % (
        texto(M.medidor('max', 's', {'txt': 'sem leitura'}, W, tam_txt=20)), texto(barra_escala(W)),
        texto(M.medidor('max', 'd', pos(5), W)), texto(M.medidor('max', 'dir', alem, W)),
        texto(M.medidor('max', 'a', dict(pos(6), **trecho), W)), texto(M.medidor('max', 'f', dict(pos(7), **trecho), W))))


# ------------------------------------------------------------------ variação
def dax_variacao(d, fmt, forma='linha_tv', sufixo='', sem='sem comparação'):
    """Seta, número e "melhorou" ou "piorou" (menos é melhor), sem cor. d: o VAR com a variação
    já arredondada. Variação zero sai sem seta e sem palavra; sem mês de comparação, sai o aviso."""
    t = {'seta': F('IF ( %s > 0, "%s", "%s" )' % (d, M.SETA['+'], M.SETA['-'])),
         'var': F('FORMAT ( %s, "%s", "pt-BR" )' % (d, fmt)) + sufixo,
         'rot': F('IF ( %s < 0, "melhorou", "piorou" )' % d)}
    zero = re.sub(r'<svg.*?</svg>', '', M.variacao(dict(t, rot=''), forma))
    vazio = "<span style='font-size:20px;line-height:24px;color:%s'>%s</span>" % (SEC, sem)
    return 'SWITCH ( TRUE (), ISBLANK ( %s ), %s, %s = 0, %s, %s )' % (
        d, texto(vazio), d, texto(zero), texto(M.variacao(t, forma)))


# ---------------------------------------------------------- linha de indicador
def linha(d, sit):
    """Uma linha dos blocos (área ou perda). sit: 'd' calma (dentro, sem meta ou sem leitura) |
    'a' e 'f' em destaque, com o desvio em palavras. d: marca, nome, sub, valor, medidor,
    variacao, dica e, em destaque, frase."""
    comum = ('position:relative;display:grid;grid-template-columns:24px minmax(0,1fr) auto %dpx;column-gap:14px;'
             'align-items:center;padding:0 16px 0 10px;border-top:1px solid %s;' % (W_MEDIDOR, DIV))
    # o rodapé vazio do medidor (6 px) fica sob a variação, para a linha caber em ~55 px
    col3 = ('<div style="display:flex;flex-direction:column;justify-content:center;gap:3px">'
            '<div style="margin-bottom:-6px">§medidor§</div><div style="padding-left:4px">§variacao§</div></div>')
    marca = '<div style="display:flex;justify-content:center">§marca§</div>'
    sob = '<div style="font-size:20px;line-height:22px;color:%s">§sub§</div>' % SEC
    # altura pela do conteúdo (flex-basis auto): a linha em destaque, com três linhas de texto, fica mais alta
    if sit == 'd':
        m = ('<div class="ind" style="flex:1 1 auto;min-height:0;' + comum + 'border-left:6px solid transparent">' + marca
             + '<div style="white-space:nowrap"><div style="font-size:24px;font-weight:600;line-height:28px">§nome§</div>' + sob
             + '</div><div style="font-size:40px;font-weight:700;line-height:44px;text-align:right;white-space:nowrap">§valor§</div>'
             + col3 + '§dica§</div>')
    else:
        f, c = sit == 'f', COR[sit]
        m = ('<div class="ind" style="flex:1 1 auto;min-height:0;' + comum
             + 'border-left:6px solid %s;background:rgba(%s,%s)">' % (c, RGB[sit], TINTA[sit]) + marca
             + '<div style="white-space:nowrap"><div style="font-size:%dpx;font-weight:700;line-height:28px">§nome§</div>' % (26 if f else 24)
             + sob + '<div style="font-size:20px;font-weight:700;line-height:22px;color:%s">§frase§</div></div>' % c
             + '<div style="font-size:%dpx;font-weight:700;line-height:50px;text-align:right;white-space:nowrap;color:%s">§valor§</div>'
             % (46 if f else 44, c) + col3 + '§dica§</div>')
    return M.sub(M.q(m), **d)


def dax_linha(d):
    return 'SWITCH ( _s, "f", %s, "a", %s, %s )' % (texto(linha(d, 'f')), texto(linha(d, 'a')), texto(linha(d, 'd')))


# ------------------------------------------------------------ aba do indicador
def un(txt):
    return "<span style='font-size:16px;font-weight:400;color:%s'>%s</span>" % (CLARO, txt)


def celula(rotulo, valor):
    """Uma informação da aba: o rótulo pequeno em cima e o dado embaixo."""
    return ("<div><div style='font-size:16px;line-height:20px;color:" + SEC + "'>" + rotulo + "</div>"
            "<div style='display:flex;align-items:baseline;gap:7px;font-size:22px;font-weight:700;line-height:26px;color:"
            + TEXTO + "'>" + valor + "</div></div>")


def dica(nome, valor, unidade, cima, baixo):
    """A aba que abre ao passar o mouse na linha (.ind > .dc, como na v2): o nome, o valor do
    mês e a situação no título e duas fileiras de informações. Abre embaixo da linha na metade de cima do bloco e em cima dela na outra
    metade, sempre dentro do retângulo do visual. Não recebe o mouse."""
    fila = lambda cs: "<div style='display:flex;gap:30px;margin-top:6px'>" + ''.join(cs) + "</div>"
    return ("<div class='dc' style='position:absolute;left:12px;margin:3px 0;" + F('IF ( _i < 3, "top:100%", "bottom:100%" )')
            + ";z-index:9;pointer-events:none;padding:8px 18px 11px 18px;background:" + FUNDO_ABA + ";border:1px solid " + BOTAO_B
            + ";border-radius:6px;box-shadow:0 8px 22px rgba(0,0,0,0.6);font-weight:400;text-align:left;white-space:nowrap'>"
            "<div style='display:flex;align-items:baseline;gap:9px;line-height:28px'>"
            "<b style='font-size:22px;color:" + TEXTO + "'>" + nome + "</b>"
            "<b style='font-size:22px;padding-left:10px;color:" + TEXTO + "'>" + valor + "</b>"
            "<span style='font-size:18px;margin-left:-3px;color:" + SEC + "'>" + unidade + "</span>"
            "<b style='margin-left:auto;padding-left:28px;font-size:20px;color:" + F('_cor') + "'>" + F('_status') + "</b></div>"
            + fila(cima) + fila(baixo) + "</div>")


# -------------------------------------------------------------------- bloco
def bloco(titulo, unidade):
    """Um bloco de linhas: a faixa do título, com o veredito à direita e a fita embaixo, e as linhas.
    A borda e a faixa mudam de cor quando há indicador fora da meta ou em atenção, como na v2."""
    return (RESET + M.DICA_CSS + M.RAIZ + "'>" + M.sub(M.q(
        '<div style="height:100%;display:flex;flex-direction:column;background:' + PAINEL + ';border:2px solid §borda§;border-radius:3px">'
        + '<div style="height:%dpx;flex:none;display:flex;flex-direction:column;justify-content:space-between;' % H_TITULO
        + 'padding:7px 14px 10px;background:§fundo§">'
        '<div style="display:flex;align-items:baseline;gap:10px;white-space:nowrap;line-height:32px">'
        '<span style="font-size:30px;font-weight:700">' + titulo + '</span>'
        '<span style="font-size:20px;color:' + SEC + '">' + unidade + '</span><span style="flex:1"></span>§veredito§</div>'
        '<div style="height:14px;display:flex;align-items:flex-end;gap:4px">§fita§</div></div>'
        '<div style="flex:1;min-height:0;display:flex;flex-direction:column">§linhas§</div></div>'),
        borda=F('IF ( _nf > 0, "%s", IF ( _na > 0, "%s", "%s" ) )' % (FORA, ATENCAO, LINHA)),
        fundo=F('IF ( _nf > 0, "%s", "%s" )' % (CAB_FORA, CAB_CALMO)),
        veredito=F('_ver'), fita=F('_ft'), linhas=F('Linhas')) + "</div>")


VER = {
    'f': M.q('<span style="font-size:26px;font-weight:700;margin-left:16px;color:%s">§n§ fora da meta</span>' % FORA),
    'a': M.q('<span style="font-size:26px;font-weight:700;margin-left:16px;color:%s">§n§ em atenção</span>' % ATENCAO),
    'd': M.q('<span style="font-size:26px;font-weight:700;margin-left:16px">§n§ de §m§</span>'
             '<span style="font-size:22px;color:%s">dentro da meta</span>' % CLARO),
    # fora e atenção ao mesmo tempo: a forma curta, para caber ao lado do título
    'fa': M.q('<span style="font-size:24px;font-weight:700;margin-left:12px;color:%s">§n§ fora</span>'
              '<span style="font-size:24px;font-weight:700;color:%s">%s §m§ atenção</span>' % (FORA, ATENCAO, PONTO)),
}
# Os VAR que contam as situações de uma tabela S (com a coluna [@s]) e montam o veredito e a fita.
CONTAGEM = '''VAR _nf = COUNTROWS ( FILTER ( S, [@s] = "f" ) ) + 0
VAR _na = COUNTROWS ( FILTER ( S, [@s] = "a" ) ) + 0
VAR _nd = COUNTROWS ( FILTER ( S, [@s] = "d" ) ) + 0
VAR _nm = COUNTROWS ( FILTER ( S, NOT ISBLANK ( [@t] ) ) ) + 0     -- quantos têm meta
VAR _ns = COUNTROWS ( S ) - _nm'''


def dax_veredito():
    # sem a contagem "sem meta": não cabe com a letra da TV; cada linha já diz "sem meta" e a faixa de resumo conta as áreas
    return ('VAR _ver = IF ( _nf > 0 && _na > 0, %s, IF ( _nf > 0, %s ) & IF ( _na > 0, %s ) & IF ( _nf + _na = 0 && _nm > 0, %s ) )' % (
        texto(M.sub(VER['fa'], n=F('_nf'), m=F('_na'))), texto(M.sub(VER['f'], n=F('_nf'))), texto(M.sub(VER['a'], n=F('_na'))),
        texto(M.sub(VER['d'], n=F('_nd'), m=F('_nm')))))


def dax_fita(ordem):
    return ('VAR _ft = CONCATENATEX ( S, SWITCH ( [@s], "f", %s, "a", %s, "d", %s, %s ), "", %s, ASC )' % (
        lit(M.segmento('f')), lit(M.segmento('a')), lit(M.segmento('d')), lit(M.segmento('s')), ordem))


# =========================================================== consumo por área
CONTA_CONSUMO = '''VAR _ano = [En Ano Ref]
VAR _mes = [En Mês Ref]
VAR _ini = DATE ( _ano, _mes, 1 )
VAR _fim = EDATE ( _ini, 1 )
VAR _iniMA = EDATE ( _ini, -1 )
VAR _iniAA = DATE ( _ano, 1, 1 )              -- início do acumulado do ano
VAR _minDias = 5                             -- a variação só aparece se o mês de comparação tiver ao menos 5 dias com dado
VAR T =
    ADDCOLUMNS (
        ALL ( 'Energia Área' ),
        "@v",
            VAR _id = 'Energia Área'[ID_Indicador]
            VAR _x = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim )
            RETURN IF ( _x > 0, _x ),
        "@vMA",
            VAR _id = 'Energia Área'[ID_Indicador]
            VAR _x = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniMA, 'Dados BI'[Data] < _ini )
            RETURN IF ( _x > 0, _x ),
        "@vAA",
            VAR _id = 'Energia Área'[ID_Indicador]
            VAR _x = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniAA, 'Dados BI'[Data] < _fim )
            RETURN IF ( _x > 0, _x ),
        "@num",
            VAR _id = 'Energia Área'[ID_Indicador]
            RETURN CALCULATE ( [En kWh], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim ),
        "@den",
            VAR _id = 'Energia Área'[ID_Indicador]
            RETURN CALCULATE ( [En Volume], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim ),
        "@dias",
            VAR _id = 'Energia Área'[ID_Indicador]
            RETURN CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim ),
        "@nMA",
            VAR _id = 'Energia Área'[ID_Indicador]
            RETURN CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniMA, 'Dados BI'[Data] < _ini ),
        "@nAA",
            VAR _id = 'Energia Área'[ID_Indicador]
            RETURN CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniAA, 'Dados BI'[Data] < _fim ),
        "@t", 'Energia Área'[Target_Max],
        "@tt", 'Energia Área'[Target]
    )
VAR _tot = SUMX ( T, [@num] )                 -- kWh estimados das 6 áreas no mês'''

# Os VAR de desenho comuns aos dois blocos de linhas (W = largura do medidor).
DESENHO_BLOCO = '''-- ===== daqui para baixo é só desenho (gerado por ferramentas/preview/gerar_en.py) =====
VAR W = %d                                  -- largura do medidor
VAR _k = ( W - 8 ) / 152
VAR _esc0 = MAXX ( T, [@v] + 0 ) * 1.15      -- escala das barras azuis (indicador sem meta)
VAR _esc = IF ( _esc0 > 0, _esc0, 1 )
VAR _tM = FORMAT ( _iniMA, "mmm/yyyy", "pt-BR" )
VAR _perM = UPPER ( LEFT ( _tM, 1 ) ) & MID ( _tM, 2, 20 )
VAR S = ADDCOLUMNS ( T, "@s", %s )''' % (W_MEDIDOR, SIT.format(v='[@v]', t='[@t]'))
# Os VAR de cada linha que não dependem do bloco: situação, medidor e frase do desvio.
DESENHO_LINHA = '''VAR _cor = %s
VAR _status = %s
VAR _mk = %s
VAR _br = IF ( ISBLANK ( _t ), BLANK (), MIN ( MAX ( 4 + 0.95 * DIVIDE ( _v, _t ) * 100, 4 ), 156 ) )
VAR _x = IF ( ISBLANK ( _t ), 4 + ( W - 8 ) * MIN ( MAX ( DIVIDE ( _v, _esc ), 0 ), 1 ), 4 + ( _br - 4 ) * _k )
VAR _alem = NOT ISBLANK ( _t ) && 4 + 0.95 * DIVIDE ( _v, _t ) * 100 > 156     -- além do fim do trilho (160%% da meta)
VAR _md = %s
%s''' % (COR_SIT, NOME_SIT, MARCA_SIT, dax_medidor(W_MEDIDOR), FRASE)


def medida_consumo():
    pct = '+0.0%;-0.0%;0.0%'
    comparado = lambda d, v, vr: F('IF ( ISBLANK ( %s ), "%s", FORMAT ( %s, _fmt, "pt-BR" ) & %s )' % (d, TRACO, v, vr))
    numero = lambda cond, expr, fmt: F('IF ( %s, "%s", FORMAT ( %s, "%s", "pt-BR" ) )' % (cond, TRACO, expr, fmt))
    aba = dica(F('_nome'), F('IF ( ISBLANK ( _v ), "%s", FORMAT ( _v, _fmt, "pt-BR" ) )' % TRACO), 'kWh/m³', [
        celula('Mês anterior ' + PONTO + ' ' + F('_perM'), comparado('_dMA', '[@vMA]', '_vr')),
        celula('Acumulado de ' + F('_ano'), comparado('_dAA', '[@vAA]', '_vrA')),
        celula('Meta', F('IF ( ISBLANK ( _t ), "sem meta", %s )' % META_TXT.format(tt='[@tt]'))),
    ], [
        celula('Energia estimada', numero('ISBLANK ( [@num] )', '[@num] / 1000', '#,0.0') + un('MWh')),
        celula('Média diária', numero('ISBLANK ( [@num] )', 'DIVIDE ( [@num], [@dias] )', '#,0') + un('kWh/dia')),
        celula('Volume entregue', numero('ISBLANK ( [@den] )', '[@den]', '#,0') + un('m³')),
        celula('Participação', numero('ISBLANK ( [@num] )', 'DIVIDE ( [@num], _tot )', '0.0%') + un('das 6 áreas')),
    ])
    d = {'marca': F('_mk'), 'nome': F('_nome'), 'medidor': F('_md'), 'variacao': F('_vr'), 'dica': F('_dc'), 'frase': F('IF ( _nf + _na > 2, "", _q )'),
         'sub': F('IF ( ISBLANK ( _t ), "sem meta", "meta " & %s )' % META_TXT.format(tt='[@tt]')),
         'valor': F('IF ( ISBLANK ( _v ), "%s", FORMAT ( _v, "0.000", "pt-BR" ) )' % TRACO)}
    por_linha = '\n'.join([
        "VAR _nome = 'Energia Área'[Área]",
        "VAR _i = 'Energia Área'[Ordem] - 1",
        'VAR _v = [@v]',
        'VAR _t = [@t]',
        'VAR _s = [@s]',
        'VAR _fmt = "0.000"',
        '-- variações: menor é melhor',
        'VAR _dMA = IF ( NOT ISBLANK ( _v ) && [@vMA] > 0 && [@nMA] >= _minDias, ROUND ( _v / [@vMA] - 1, 3 ) )',
        'VAR _dAA = IF ( NOT ISBLANK ( _v ) && [@vAA] > 0 && [@nAA] >= _minDias, ROUND ( _v / [@vAA] - 1, 3 ) )',
        DESENHO_LINHA,
        'VAR _vr = ' + dax_variacao('_dMA', pct),
        'VAR _vrA = ' + dax_variacao('_dAA', pct),
        '-- a aba de detalhe (oculta; o CSS mostra com o mouse na linha)',
        'VAR _dc = ' + texto(aba),
        'RETURN',
        '    ' + dax_linha(d) + ','])
    return '\n'.join([
        CONTA_CONSUMO, DESENHO_BLOCO, CONTAGEM, dax_veredito(), dax_fita("'Energia Área'[Ordem]"),
        'VAR Linhas =', '    CONCATENATEX (', '        S,', recuo(por_linha, 2), '        "",', "        'Energia Área'[Ordem], ASC",
        '    )', 'RETURN', '    ' + texto(bloco('Consumo específico por área', 'kWh/m³'))])


# ==================================================================== perdas
CONTA_PERDAS = '''VAR _ano = [En Ano Ref]
VAR _mes = [En Mês Ref]
VAR _ini = DATE ( _ano, _mes, 1 )
VAR _fim = EDATE ( _ini, 1 )
VAR _iniMA = EDATE ( _ini, -1 )
VAR _iniAA = DATE ( _ano, 1, 1 )              -- início do acumulado do ano
VAR _minDias = 5                             -- a variação só aparece se o mês de comparação tiver ao menos 5 dias com dado
-- ===== EDITAR AQUI: perdas exibidas, na ordem do bloco (a 1ª deve ser a Perda Total), a coluna da planilha e a meta em % =====
VAR Lista =
    DATATABLE (
        "Ordem", INTEGER,
        "Nome", STRING,
        "ID", STRING,
        "Meta", DOUBLE,
        "MetaTxt", STRING,
        {
            { 1, "Perda Total", "Perdas %", 18.0, "< 18" },
            { 2, "Perda Filtro Disco", "Filtro Disco", 6.0, "< 6" },
            { 3, "Perda Lodo Biológico", "Lodo", BLANK (), BLANK () },
            { 4, "Perda Azud", "Azud", BLANK (), BLANK () },
            { 5, "Perda Rejeito OR", "Rejeito OR", BLANK (), BLANK () },
            { 6, "Perda Água de Selagem", "Selagem", BLANK (), BLANK () }
        }
    )
VAR T =
    ADDCOLUMNS (
        Lista,
        "@v",
            VAR _id = [ID]
            RETURN 100 * CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim ),
        "@vMA",
            VAR _id = [ID]
            RETURN 100 * CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniMA, 'Dados BI'[Data] < _ini ),
        "@vAA",
            VAR _id = [ID]
            RETURN 100 * CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniAA, 'Dados BI'[Data] < _fim ),
        "@min",
            VAR _id = [ID]
            RETURN 100 * CALCULATE ( [En Mínimo], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim ),
        "@max",
            VAR _id = [ID]
            RETURN 100 * CALCULATE ( [En Máximo], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim ),
        "@dias",
            VAR _id = [ID]
            RETURN CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim ),
        "@nMA",
            VAR _id = [ID]
            RETURN CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniMA, 'Dados BI'[Data] < _ini ),
        "@nAA",
            VAR _id = [ID]
            RETURN CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniAA, 'Dados BI'[Data] < _fim ),
        "@t", [Meta],
        "@tt", [MetaTxt]
    )
VAR _tot = MAXX ( FILTER ( T, [Ordem] = 1 ), [@v] )      -- a Perda Total (as demais são parcelas dela)'''


def medida_perdas():
    pp = '+0.0;-0.0;0.0'
    comparado = lambda d, v, vr: F('IF ( ISBLANK ( %s ), "%s", FORMAT ( %s, _fmt, "pt-BR" ) & "%%" & %s )' % (d, TRACO, v, vr))
    leitura = lambda expr: F('IF ( ISBLANK ( %s ), "%s", FORMAT ( %s, _fmt, "pt-BR" ) & "%%" )' % (expr, TRACO, expr))
    aba = dica(F('_nome'), F('IF ( ISBLANK ( _v ), "%s", FORMAT ( _v, _fmt, "pt-BR" ) )' % TRACO), '%', [
        celula('Mês anterior ' + PONTO + ' ' + F('_perM'), comparado('_dMA', '[@vMA]', '_vr')),
        celula('Acumulado de ' + F('_ano'), comparado('_dAA', '[@vAA]', '_vrA')),
        celula('Meta', F('IF ( ISBLANK ( _t ), "sem meta", %s & "%%" )' % META_TXT.format(tt='[@tt]'))),
    ], [
        celula('Parcela da perda total', F('IF ( ISBLANK ( _v ) || NOT _tot > 0, "%s", FORMAT ( DIVIDE ( _v, _tot ), "0.0%%", "pt-BR" ) )' % TRACO)),
        celula('Dias com leitura', F('IF ( ISBLANK ( [@dias] ), "%s", FORMAT ( [@dias], "0" ) )' % TRACO)),
        celula('Menor leitura diária', leitura('[@min]')),
        celula('Maior leitura diária', leitura('[@max]')),
    ])
    sufixo = "<span style='font-size:24px;font-weight:400;color:%s'> %%</span>" % SEC
    d = {'marca': F('_mk'), 'nome': F('_nome'), 'medidor': F('_md'), 'variacao': F('_vr'), 'dica': F('_dc'), 'frase': F('IF ( _nf + _na > 2, "", _q )'),
         'sub': F('IF ( ISBLANK ( _t ), "sem meta", "meta " & %s & "%%" )' % META_TXT.format(tt='[@tt]')),
         'valor': F('IF ( ISBLANK ( _v ), "%s", FORMAT ( _v, "0.0", "pt-BR" ) & "%s" )' % (TRACO, sufixo))}
    por_linha = '\n'.join([
        'VAR _nome = [Nome]',
        'VAR _i = [Ordem] - 1',
        'VAR _v = [@v]',
        'VAR _t = [@t]',
        'VAR _s = [@s]',
        'VAR _fmt = IF ( _v < 1, "0.00", "0.0" )',
        '-- variações em pontos percentuais: menor é melhor',
        'VAR _dMA = IF ( NOT ISBLANK ( _v ) && NOT ISBLANK ( [@vMA] ) && [@nMA] >= _minDias, ROUND ( _v - [@vMA], 1 ) )',
        'VAR _dAA = IF ( NOT ISBLANK ( _v ) && NOT ISBLANK ( [@vAA] ) && [@nAA] >= _minDias, ROUND ( _v - [@vAA], 1 ) )',
        DESENHO_LINHA,
        'VAR _vr = ' + dax_variacao('_dMA', pp, sufixo=' p.p.'),
        'VAR _vrA = ' + dax_variacao('_dAA', pp, sufixo=' p.p.'),
        '-- a aba de detalhe (oculta; o CSS mostra com o mouse na linha)',
        'VAR _dc = ' + texto(aba),
        'RETURN',
        '    ' + dax_linha(d) + ','])
    return '\n'.join([
        CONTA_PERDAS, DESENHO_BLOCO, CONTAGEM, dax_veredito(), dax_fita('[Ordem]'),
        'VAR Linhas =', '    CONCATENATEX (', '        S,', recuo(por_linha, 2), '        "",', '        [Ordem], ASC',
        '    )', 'RETURN', '    ' + texto(bloco('Perdas da unidade', '% do volume'))])


# ==================================================================== planta
CONTA_PLANTA = '''VAR _ano = [En Ano Ref]
VAR _mes = [En Mês Ref]
VAR _ini = DATE ( _ano, _mes, 1 )
VAR _fim = EDATE ( _ini, 1 )
VAR _iniMA = EDATE ( _ini, -1 )
VAR _iniAno = DATE ( _ano, 1, 1 )
VAR _minDias = 5                             -- a variação só aparece se o mês anterior tiver ao menos 5 dias com leitura
VAR _id = "Energia (KWh/m³)"                 -- coluna da planilha com o consumo unitário da planta
VAR _cu =
    CALCULATE (
        [En Valor],
        'Dados BI'[Indicador] = _id,
        'Dados BI'[Data] >= _ini,
        'Dados BI'[Data] < _fim
    )
-- ===== EDITAR AQUI: a meta do consumo unitário da planta (a mesma da Visão Geral) =====
VAR _alvo = 0.98
VAR _alvoTxt = "< 0,98"
-- mês anterior e acumulado do ano: as contas da linha "Planta (total)" da tabela de variação
VAR _v = IF ( _cu > 0, _cu )
VAR _xMA = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniMA, 'Dados BI'[Data] < _ini )
VAR _vMA = IF ( _xMA > 0, _xMA )
VAR _xAno = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniAno, 'Dados BI'[Data] < _fim )
VAR _vAno = IF ( _xAno > 0, _xAno )
VAR _nMA = CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniMA, 'Dados BI'[Data] < _ini )
VAR _temMA = _vMA > 0 && _nMA >= _minDias
VAR _d = IF ( NOT ISBLANK ( _v ) && _temMA, ROUND ( _v / _vMA - 1, 3 ) )'''


def medida_planta():
    W = W_MEDIDOR_PLANTA
    destaque = '( _s = "a" || _s = "f" )'
    desenho = '\n'.join([
        '-- ===== daqui para baixo é só desenho (gerado por ferramentas/preview/gerar_en.py) =====',
        'VAR _t = _alvo',
        'VAR _tA = FORMAT ( _ini, "mmm/yyyy", "pt-BR" )',
        'VAR _tM = FORMAT ( _iniMA, "mmm/yyyy", "pt-BR" )',
        'VAR _perA = UPPER ( LEFT ( _tA, 1 ) ) & MID ( _tA, 2, 20 )',
        'VAR _perM = UPPER ( LEFT ( _tM, 1 ) ) & MID ( _tM, 2, 20 )',
        'VAR _s = ' + SIT.format(v='_cu', t='_alvo'),
        'VAR _cor = ' + COR_SIT,
        'VAR _mk = ' + MARCA_SIT,
        'VAR W = %d                                  -- largura do medidor' % W,
        'VAR _k = ( W - 8 ) / 152',
        'VAR _br = MIN ( MAX ( 4 + 0.95 * DIVIDE ( _cu, _alvo ) * 100, 4 ), 156 )',
        'VAR _x = 4 + ( _br - 4 ) * _k',
        'VAR _alem = 4 + 0.95 * DIVIDE ( _cu, _alvo ) * 100 > 156     -- além do fim do trilho (160% da meta)',
        'VAR _md = IF ( _s = "n", "<div style=\'height:32px\'></div>", ' + dax_medidor(W) + ' )     -- sem leitura: o aviso já está na linha de cima',
        'VAR _vr = ' + dax_variacao('_d', '+0.0%;-0.0%;0.0%', 'heroi_tv', sem='Sem mês anterior'),
    ])
    par = lambda rot, sob, val: M._par_heroi(rot, sob, val, tam=30, tam_rot=22, tam_sob=20).replace('height:64px', 'height:56px')
    num = lambda cond, v: F('IF ( %s, FORMAT ( %s, "0.00", "pt-BR" ), "%s" )' % (cond, v, TRACO))
    corpo = M.sub(M.q(
        '<div style="height:100%;display:flex;flex-direction:column;padding:8px 16px 6px;'
        'background:linear-gradient(180deg,#0b3157 0%,#061d33 58%);border:2px solid §borda§;border-radius:3px">'
        '<div style="font-size:20px;font-weight:700;letter-spacing:1px;line-height:24px;color:' + SEC + ';white-space:nowrap">'
        'CONSUMO DA PLANTA</div>'
        '<div style="display:flex;align-items:baseline;gap:8px;margin-left:-4px;white-space:nowrap">'
        '<span style="font-size:100px;font-weight:700;line-height:100px;letter-spacing:-3px§cor_valor§">§valor§</span>'
        '<span style="font-size:24px;font-weight:600;color:#7cc4f8">kWh/m³</span></div>'
        '<div style="display:flex;align-items:center;gap:10px;white-space:nowrap">§marca§'
        '<span style="font-size:30px;font-weight:700;line-height:36px;color:§cor§">§pct§</span>'
        '<span style="flex:1"></span><span style="font-size:22px;color:' + SEC + '">§meta§</span></div>'
        '<div style="margin-top:2px">§medidor§</div>'
        '<div style="margin-top:8px;padding-top:8px;border-top:1px solid ' + LINHA + '">§variacao§'
        '<div style="font-size:20px;line-height:24px;color:' + SEC + '">§sobre§</div></div>'
        '<div style="flex:1;min-height:0;display:flex;flex-direction:column;justify-content:flex-end">'
        + par('Mês anterior', '§per_ant§', '§ant§') + par('Acumulado de §ano§', '', '§acum§') + '</div></div>'),
        borda=F('IF ( %s, _cor, "%s" )' % (destaque, AZUL)), cor_valor=F('IF ( %s, ";color:" & _cor, "" )' % destaque),
        valor=F('IF ( ISBLANK ( _cu ), "%s", FORMAT ( _cu, "0.00", "pt-BR" ) )' % TRACO), marca=F('_mk'), cor=F('_cor'),
        pct=F('IF ( ISBLANK ( _cu ), "sem leitura", FORMAT ( DIVIDE ( _cu, _alvo ), "0%", "pt-BR" ) & " da meta" )'),
        meta=F(META_TXT.format(tt='_alvoTxt')), medidor=F('_md'), variacao=F('_vr'), per_ant=F('_perM'),
        sobre=F('IF ( ISBLANK ( _d ), "", "sobre o mês anterior" )'),
        ant=num('_temMA', '_vMA'), ano=F('_ano'), acum=num('NOT ISBLANK ( _vAno )', '_vAno'))
    return '\n'.join([CONTA_PLANTA, desenho, 'RETURN', '    ' + texto(RESET + M.RAIZ + "'>" + corpo + "</div>")])


# =================================================== caixa do mês de referência
CONTA_PERIODO = '''VAR _ano = [En Ano Ref]
VAR _mes = [En Mês Ref]
VAR _ini = DATE ( _ano, _mes, 1 )
VAR _fim = EDATE ( _ini, 1 )
VAR _tMes = FORMAT ( _ini, "mmmm/yyyy", "pt-BR" )
VAR _mesNome = UPPER ( LEFT ( _tMes, 1 ) ) & MID ( _tMes, 2, 30 )
VAR _id = "Energia (KWh/m³)"                 -- coluna da planilha com o consumo unitário da planta
-- primeiro e último dia com leitura de energia no mês, e quantos dias têm leitura
VAR _de = CALCULATE ( MIN ( 'Dados BI'[Data] ), 'Dados BI'[Indicador] = _id, 'Dados BI'[Valor] <> 0, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim, KEEPFILTERS ( 'Dados BI'[Data] <= TODAY () ) )
VAR _ate = CALCULATE ( MAX ( 'Dados BI'[Data] ), 'Dados BI'[Indicador] = _id, 'Dados BI'[Valor] <> 0, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim, KEEPFILTERS ( 'Dados BI'[Data] <= TODAY () ) )
VAR _n = CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim )
-- há escolha nas segmentações Ano ou Mês? (SELECTEDVALUE não serve: com um ano só na planilha, ele devolve o ano mesmo sem escolha)
VAR _escolhido = ISCROSSFILTERED ( 'Energia Ano'[Ano] ) || ISCROSSFILTERED ( 'Energia Mês'[Mês] )
VAR _completo =
    IF (
        ISBLANK ( _n ),
        "Sem leitura de energia neste mês",
        _n & IF ( _n = 1, " dia com leitura", " dias com leitura" ) & " &#183; " & FORMAT ( _de, "dd/mm", "pt-BR" ) & " a " & FORMAT ( _ate, "dd/mm/yyyy", "pt-BR" )
    )
VAR _nota = IF ( _escolhido, "Mês escolhido nos filtros Ano e Mês", "Sem ano e mês escolhidos: vale o último mês com leitura" )'''


def medida_periodo():
    rotulo = lambda txt, x, y: ("<div style='position:absolute;left:%dpx;top:%dpx;height:%dpx;line-height:%dpx;font-size:20px;"
                                "color:%s;white-space:nowrap'>%s</div>" % (x - X_CXP, y, H_SEG, H_SEG, SEC, txt))
    html = (RESET + "<style>.cx:hover+.dt,.dt:hover{display:block!important}</style>" + M.RAIZ + "position:relative'>"
            + M.q('<div class="cx" style="position:absolute;left:0;top:0;width:%dpx;height:%dpx;display:flex;align-items:center;'
                  'justify-content:flex-end;gap:14px;cursor:default">' % (W_CAIXA, H_CAB - 1)
                  + '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="1.7" '
                    'stroke-linecap="round" stroke-linejoin="round" style="flex:none">' % AZUL
                  + ICONE['calendario'].replace("'", '"') + '</svg>'
                  '<div style="white-space:nowrap"><div style="font-size:20px;line-height:24px;color:' + SEC + '">Mês de referência</div>'
                  '<div style="font-size:28px;font-weight:700;line-height:36px">') + F('_mesNome') + "</div></div></div>"
            + "<div class='dt' style='display:none;position:absolute;left:0;top:%dpx;padding:8px 14px 9px 14px;background:" % (H_CAB + 2)
            + FUNDO_ABA + ";border:1px solid " + BOTAO_B + ";border-radius:6px;box-shadow:0 8px 22px rgba(0,0,0,0.6)'>"
            + "<div style='font-size:18px;font-weight:700;white-space:nowrap'>" + F('_completo') + "</div>"
            + "<div style='margin-top:3px;font-size:16px;color:" + CLARO + ";white-space:nowrap'>" + F('_nota') + "</div></div>"
            + "<div style='position:absolute;left:%dpx;top:14px;width:1px;height:76px;background:%s'></div>" % (X_DIV - X_CXP, LINHA)
            + rotulo('Ano', X_ROT, Y_SEG1) + rotulo('Mês', X_ROT_MES, Y_SEG1) + rotulo('Área', X_ROT, Y_SEG2) + "</div>")
    return CONTA_PERIODO + '\nRETURN\n    ' + texto(html)


# ==================================================================== resumo
CONTA_RESUMO = '''VAR _ano = [En Ano Ref]
VAR _mes = [En Mês Ref]
VAR _ini = DATE ( _ano, _mes, 1 )
VAR _fim = EDATE ( _ini, 1 )
-- as mesmas contas do bloco "Consumo específico por área" (valor e meta) e da rosca (energia estimada)
VAR T =
    ADDCOLUMNS (
        ALL ( 'Energia Área' ),
        "@v",
            VAR _id = 'Energia Área'[ID_Indicador]
            VAR _x = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim )
            RETURN IF ( _x > 0, _x ),
        "@k",
            VAR _id = 'Energia Área'[ID_Indicador]
            VAR _x = CALCULATE ( [En kWh], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim )
            RETURN IF ( _x > 0, _x ),
        "@t", 'Energia Área'[Target_Max]
    )
VAR _tot = SUMX ( T, [@k] )                   -- kWh estimados das 6 áreas no mês
-- a Perda Total do mês, como no bloco "Perdas da unidade"
VAR _perda = 100 * CALCULATE ( [En Valor], 'Dados BI'[Indicador] = "Perdas %", 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim )'''


def medida_resumo():
    def um(forma, var, rotulo, cor):          # como a faixa de situação da v2: contagem zerada fica apagada
        apag = forma == 's'
        zero = 'FALSE ()' if apag else '%s = 0' % var
        cn = cor if forma in 'af' else (SEC if apag else TEXTO)
        marca = F('IF ( %s, %s, %s )' % (zero, lit(M.marca_cont(forma, TRAC, 20)), lit(M.marca_cont(forma, cor, 20))))
        return M.contador(marca, {'n': F(var), 'cor_n': F('IF ( %s, "%s", "%s" )' % (zero, TRAC, cn)), 'rotulo': rotulo,
                                  'cor_r': F('IF ( %s, "%s", "%s" )' % (zero, SEC, SEC if apag else TEXTO)),
                                  'peso': '400' if apag else '600'}, tam=(44, 24))
    divisor = M.q('<div style="width:1px;flex:none;height:40px;background:%s"></div>' % LINHA)
    fato = lambda valor, unidade, rot: (M.q(
        '<div style="display:flex;align-items:baseline;gap:7px;white-space:nowrap">'
        '<span style="font-size:40px;font-weight:700;line-height:44px">') + valor + M.q(
        '</span><span style="font-size:24px;color:%s">%s</span>' % (SEC, unidade)
        + '<span style="font-size:24px;font-weight:600;margin-left:3px">%s</span></div>' % rot))
    html = (RESET + M.RAIZ + "display:flex;align-items:center;justify-content:space-between;gap:16px;padding:0 24px 0 20px;background:"
            + PAINEL + ";border:1px solid " + LINHA + ";border-radius:3px'>"
            + M.q('<div style="white-space:nowrap"><div style="font-size:20px;font-weight:700;letter-spacing:1.5px;'
                  'line-height:22px;color:%s">CONSUMO</div><div style="font-size:24px;font-weight:600;line-height:28px">' % SEC)
            + F('COUNTROWS ( S )') + ' áreas</div></div>' + divisor
            + um('f', '_nf', 'fora da meta', FORA) + um('a', '_na', 'em atenção', ATENCAO)
            + um('d', '_nd', 'dentro da meta', DENTRO) + um('s', '_ns', 'sem meta', SEC) + divisor
            + fato(F('IF ( _tot > 0, FORMAT ( _tot / 1000, "#,0", "pt-BR" ), "%s" )' % TRACO), 'MWh', '')
            + fato(F('IF ( ISBLANK ( _perda ), "%s", FORMAT ( _perda, "0.0", "pt-BR" ) )' % TRACO), '%', 'de perda')
            + "</div>")
    return '\n'.join([CONTA_RESUMO, '-- ===== daqui para baixo é só desenho (gerado por ferramentas/preview/gerar_en.py) =====',
                      'VAR S = ADDCOLUMNS ( T, "@s", %s )' % SIT.format(v='[@v]', t='[@t]'), CONTAGEM,
                      'RETURN', '    ' + texto(html)])


# =================================================================== legenda
def legenda():
    div = '<div style="width:1px;height:22px;background:%s"></div>' % LINHA
    item = lambda marca, txt, gap=8: ('<div style="display:flex;align-items:center;gap:%dpx;white-space:nowrap">%s<span>%s</span></div>'
                                      % (gap, marca, txt))
    seta = lambda d: ('<svg width="18" height="18" viewBox="0 0 16 16" fill="none" stroke="#f3f8fd" stroke-width="2.4" '
                      'stroke-linecap="round" stroke-linejoin="round" style="flex:none"><path d="%s"/></svg>' % d)
    return (RESET + M.RAIZ + "display:flex;align-items:center;justify-content:space-between;padding:0 18px;border:1px solid "
            + LINHA + ";border-radius:3px;font-size:20px;color:" + CLARO + "'>"
            + M.q(item('<span style="width:18px;height:18px;flex:none;border-radius:50%%;background:%s"></span>' % DENTRO, 'Dentro da meta')
                  + item('<span style="width:0;height:0;flex:none;border-left:10px solid transparent;border-right:10px solid transparent;'
                         'border-bottom:17px solid %s"></span>' % ATENCAO, 'Atenção: até 10% acima')
                  + item('<span style="width:15px;height:15px;flex:none;background:%s;transform:rotate(45deg)"></span>' % FORA,
                         'Fora da meta', 10)
                  + div
                  + item('<svg width="68" height="24" viewBox="0 0 107 32" preserveAspectRatio="none"><rect x="3" y="16" width="101" height="6" fill="%s"/>'
                         '<rect x="3" y="16" width="63" height="6" fill="%s"/><path d="M66 11v16" stroke="#f3f8fd" stroke-width="2"/>'
                         '<path d="M34 2h12l-6 9z" fill="#f3f8fd"/><path d="M40 10v17" stroke="#f3f8fd" stroke-width="3"/></svg>'
                         % (TRILHO, ZONA), 'Faixa verde = meta ' + PONTO + ' ponteiro = valor', 10)
                  + item('<span style="width:18px;height:18px;flex:none;border-radius:50%%;border:2px solid %s"></span>' % SEC
                         + '<svg width="48" height="24" viewBox="0 0 64 32"><rect x="3" y="16" width="58" height="6" fill="%s"/>'
                           '<rect x="3" y="16" width="34" height="6" fill="%s"/><path d="M31 2h12l-6 9z" fill="#f3f8fd"/>'
                           '<path d="M37 10v17" stroke="#f3f8fd" stroke-width="3"/></svg>' % (TRILHO, AZUL),
                         'Sem meta: barra azul', 8)
                  + div
                  + '<div style="display:flex;align-items:center;gap:4px;white-space:nowrap">' + seta(M.SETA['+']) + seta(M.SETA['-'])
                  + '<span style="margin-left:4px">Variação sobre o mês anterior</span></div>')
            + "</div>")


# ================================================= gráfico de colunas (SVG)
W_ABA = 262                           # largura do cartão que abre sobre as colunas


def medida_barras():
    marca = {   # a marca de situação no canto do cartão: círculo, triângulo, losango e anel
        'd': "<circle cx='%d' cy='20' r='7' fill='%s'/>" % (W_ABA - 22, DENTRO),
        'a': "<path d='M%d 27l8-15 8 15z' fill='%s'/>" % (W_ABA - 30, ATENCAO),
        'f': "<rect x='%d' y='14' width='12' height='12' transform='rotate(45 %d 20)' fill='%s'/>" % (W_ABA - 28, W_ABA - 22, FORA),
        's': "<circle cx='%d' cy='20' r='6' fill='none' stroke='%s' stroke-width='2'/>" % (W_ABA - 22, SEC),
    }
    dax = '''VAR W = «W»
VAR H = «H»
VAR L = 66
VAR R = 8
VAR Tp = 44
VAR B = 40
VAR WD = «WD»                                -- largura do cartão de detalhe
VAR PW = W - L - R
VAR PH = H - Tp - B
VAR Y0 = Tp + PH
VAR _ano = [En Ano Ref]
VAR _mes = [En Mês Ref]
VAR _comp = TRUE ()                          -- a coluna do mês anterior aparece sempre
VAR _iniA = DATE ( _ano, _mes, 1 )
VAR _iniP = EDATE ( _iniA, -1 )               -- o mês anterior
VAR _minDias = 5                             -- a variação só aparece se o mês anterior tiver ao menos 5 dias com leitura
VAR _tA = FORMAT ( _iniA, "mmm/yyyy", "pt-BR" )
VAR _tP = FORMAT ( _iniP, "mmm/yyyy", "pt-BR" )
VAR _perA = UPPER ( LEFT ( _tA, 1 ) ) & MID ( _tA, 2, 20 )
VAR _perP = UPPER ( LEFT ( _tP, 1 ) ) & MID ( _tP, 2, 20 )
VAR Areas0 = FILTER ( ALL ( 'Energia Área' ), 'Energia Área'[Área] IN VALUES ( 'Energia Área'[Área] ) )
VAR Areas =
    ADDCOLUMNS (
        Areas0,
        "@i", RANKX ( Areas0, 'Energia Área'[Ordem], , ASC ) - 1,
        "@a",
            VAR _id = 'Energia Área'[ID_Indicador]
            VAR _x =
                CALCULATE (
                    [En Valor],
                    'Dados BI'[Indicador] = _id,
                    'Dados BI'[Data] >= _iniA,
                    'Dados BI'[Data] < EDATE ( _iniA, 1 )
                )
            RETURN IF ( _x > 0, _x ),
        "@p",
            VAR _id = 'Energia Área'[ID_Indicador]
            VAR _x =
                CALCULATE (
                    [En Valor],
                    'Dados BI'[Indicador] = _id,
                    'Dados BI'[Data] >= _iniP,
                    'Dados BI'[Data] < EDATE ( _iniP, 1 )
                )
            RETURN IF ( _comp && _x > 0, _x ),
        "@nP",
            VAR _id = 'Energia Área'[ID_Indicador]
            RETURN CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniP, 'Dados BI'[Data] < EDATE ( _iniP, 1 ) ),
        "@t", 'Energia Área'[Target_Max],
        "@tt", 'Energia Área'[Target]
    )
VAR N = COUNTROWS ( Areas )
VAR _temP = COUNTROWS ( FILTER ( Areas, NOT ISBLANK ( [@p] ) ) ) > 0    -- há mês anterior com dado
-- escala do eixo Y com passo "redondo"
VAR _mx = MAXX ( Areas, MAX ( [@a] + 0, [@p] + 0 ) )
VAR _raw = IF ( _mx > 0, _mx * 1.15 / 5, 0.02 )
VAR _mag = POWER ( 10, INT ( LOG10 ( _raw ) ) )
VAR _n = _raw / _mag
VAR _step = _mag * SWITCH ( TRUE (), _n <= 1, 1, _n <= 2, 2, _n <= 2.5, 2.5, _n <= 5, 5, 10 )
VAR _nt = MAX ( 1, ROUNDUP ( _mx * 1.15 / _step, 0 ) )
VAR _top = _nt * _step
-- casas decimais do eixo: as necessárias para o passo (ex.: 0,005 → 3), no mínimo 2 abaixo de 1
VAR _dec = MINX ( FILTER ( GENERATESERIES ( 0, 4, 1 ), ROUND ( _step * POWER ( 10, [Value] ), 6 ) = INT ( ROUND ( _step * POWER ( 10, [Value] ), 6 ) ) ), [Value] )
VAR _decEixo = IF ( _step < 1, MAX ( 2, _dec ), _dec )
VAR _fmtEixo = IF ( _decEixo = 0, "0", "0." & REPT ( "0", _decEixo ) )
VAR _fmtVal = IF ( _mx < 0.1, "0.000", "0.00" )    -- valores pequenos (ex.: SOP) ganham uma casa a mais
-- ===== daqui para baixo é só desenho (gerado por ferramentas/preview/gerar_en.py) =====
VAR Grade =
    CONCATENATEX (
        GENERATESERIES ( 0, _nt, 1 ),
        VAR _v = [Value] * _step
        VAR _y = Y0 - _v / _top * PH
        RETURN
            "<line x1='" & L & "' x2='" & ( W - R ) & "' y1='" & FORMAT ( _y, "0.0", "en-US" ) & "' y2='" & FORMAT ( _y, "0.0", "en-US" ) & "' stroke='«DIV»' stroke-width='1'/>"
                & "<text x='" & ( L - 10 ) & "' y='" & FORMAT ( _y + 7, "0.0", "en-US" ) & "' text-anchor='end' font-size='20' fill='«SEC»'>" & FORMAT ( _v, _fmtEixo, "pt-BR" ) & "</text>",
        "",
        [Value], ASC
    )
VAR GW = PW / N
VAR BW = MIN ( GW * 0.32, 56 )
-- cada área vira um grupo <g class='hb bN'>; a área invisível "hit" cobre a coluna toda e recebe o mouse
VAR Barras =
    CONCATENATEX (
        Areas,
        VAR _cx = L + GW * ( [@i] + 0.5 )
        VAR _a = [@a]
        VAR _p = [@p]
        VAR _xa = IF ( _temP, _cx + 3, _cx - BW / 2 )
        VAR _xp = _cx - 3 - BW
        VAR _ha = ( _a + 0 ) / _top * PH
        VAR _hp = ( _p + 0 ) / _top * PH
        RETURN
            "<g class='hb b" & [@i] & "'>"
                & "<rect class='hit' x='" & FORMAT ( L + GW * [@i] + 2, "0.0", "en-US" ) & "' y='" & ( Tp - 6 ) & "' width='" & FORMAT ( GW - 4, "0.0", "en-US" ) & "' height='" & ( H - Tp + 5 ) & "' rx='3' fill='«AZUL»' fill-opacity='0' stroke='#2f79ad' stroke-opacity='0'/>"
                & IF (
                    NOT ISBLANK ( _p ),
                    "<rect x='" & FORMAT ( _xp, "0.0", "en-US" ) & "' y='" & FORMAT ( Y0 - _hp, "0.0", "en-US" ) & "' width='" & FORMAT ( BW, "0.0", "en-US" ) & "' height='" & FORMAT ( _hp, "0.0", "en-US" ) & "' rx='2' fill='«TRAC»'/>"
                )
                -- só o valor do mês exibido, centrado no par de colunas (o do mês anterior está na tabela ao lado)
                & IF (
                    NOT ISBLANK ( _a ),
                    "<rect x='" & FORMAT ( _xa, "0.0", "en-US" ) & "' y='" & FORMAT ( Y0 - _ha, "0.0", "en-US" ) & "' width='" & FORMAT ( BW, "0.0", "en-US" ) & "' height='" & FORMAT ( _ha, "0.0", "en-US" ) & "' rx='2' fill='«AZUL»'/>"
                        & "<text x='" & FORMAT ( IF ( _temP, _cx, _xa + BW / 2 ), "0.0", "en-US" ) & "' y='" & FORMAT ( Y0 - MAX ( _ha, _hp ) - 8, "0.0", "en-US" ) & "' text-anchor='middle' font-size='20' font-weight='700' fill='«TEXTO»'>" & FORMAT ( _a, _fmtVal, "pt-BR" ) & "</text>"
                )
                & "<text x='" & FORMAT ( _cx, "0.0", "en-US" ) & "' y='" & ( H - 12 ) & "' text-anchor='middle' font-size='20' font-weight='600' fill='«CLARO»'>" & 'Energia Área'[Área] & "</text>"
                & "</g>",
        "",
        [@i], ASC
    )
-- cartões de detalhe (um por área), ocultos até o mouse passar no grupo correspondente
VAR Dicas =
    CONCATENATEX (
        Areas,
        VAR _cx = L + GW * ( [@i] + 0.5 )
        VAR _a = [@a]
        VAR _p = [@p]
        VAR _t = [@t]
        VAR _s = SWITCH ( TRUE (), ISBLANK ( _a ) || ISBLANK ( _t ), "s", _a <= _t, "d", _a <= _t * 1.1, "a", "f" )
        VAR _d = IF ( NOT ISBLANK ( _a ) && _p > 0 && [@nP] >= _minDias, _a / _p - 1 )
        VAR _dr = ROUND ( _d, 3 )                    -- a seta e a palavra seguem o número mostrado
        VAR _xt = IF ( [@i] + 0.5 < N / 2, _cx + BW + 12, _cx - BW - 12 - WD )
        VAR _xb = MIN ( MAX ( _xt, L ), W - R - WD )
        VAR _yAlvo = IF ( _temP, 126, 78 )
        RETURN
            "<g class='tp t" & [@i] & "' opacity='0' pointer-events='none' transform='translate(" & FORMAT ( _xb, "0.0", "en-US" ) & "," & ( Tp + 4 ) & ")'>"
                & "<rect width='" & WD & "' height='" & ( _yAlvo + 14 ) & "' rx='6' fill='«ABA»' stroke='«BOTAO_B»' stroke-width='1'/>"
                & "<text x='14' y='27' font-size='20' font-weight='700' fill='«TEXTO»'>" & 'Energia Área'[Área] & "</text>"
                & SWITCH ( _s, "d", "«MD»", "a", "«MA»", "f", "«MF»", "«MS»" )
                & "<rect x='14' y='42' width='12' height='12' rx='2' fill='«AZUL»'/>"
                & "<text x='34' y='54' font-size='16' fill='«CLARO»'>" & _perA & ": <tspan font-weight='700' fill='«TEXTO»'>" & IF ( ISBLANK ( _a ), "&#8212;", FORMAT ( _a, "0.000", "pt-BR" ) ) & "</tspan> kWh/m³</text>"
                & IF (
                    _temP,
                    "<rect x='14' y='66' width='12' height='12' rx='2' fill='«TRAC»'/>"
                        & "<text x='34' y='78' font-size='16' fill='«CLARO»'>" & _perP & ": <tspan font-weight='700' fill='«TEXTO»'>" & IF ( ISBLANK ( _p ), "&#8212;", FORMAT ( _p, "0.000", "pt-BR" ) ) & "</tspan> kWh/m³</text>"
                        & "<text x='14' y='102' font-size='16' fill='«CLARO»'>Variação: <tspan font-weight='700' fill='«TEXTO»'>"
                        & IF ( ISBLANK ( _d ), "&#8212;", SWITCH ( TRUE (), _dr > 0, "&#8593; ", _dr < 0, "&#8595; ", "" ) & FORMAT ( _dr, "+0.0%;-0.0%;0.0%", "pt-BR" ) ) & "</tspan>"
                        & IF ( ISBLANK ( _d ) || _dr = 0, "", IF ( _dr < 0, " melhorou", " piorou" ) ) & "</text>"
                )
                & "<text x='14' y='" & _yAlvo & "' font-size='16' fill='«SEC»'>" & IF ( ISBLANK ( _t ), "Sem meta", "Meta: " & SUBSTITUTE ( [@tt], "<", "&lt;" ) & " kWh/m³" ) & "</text>"
                & "</g>",
        "",
        [@i], ASC
    )
VAR _css =
    "<style>"
        & ".hb{cursor:help}.hb .hit{transition:fill-opacity .15s}"
        & ".hb:hover .hit{fill-opacity:.07;stroke-opacity:1}"
        & ".tp{transition:opacity .15s}"
        & CONCATENATEX ( Areas, ".b" & [@i] & ":hover~.t" & [@i], ",", [@i], ASC ) & "{opacity:1}"
        & "</style>"
VAR Eixo = "<line x1='" & L & "' x2='" & ( W - R ) & "' y1='" & Y0 & "' y2='" & Y0 & "' stroke='«TRAC»' stroke-width='1.5'/>"
VAR Legenda =
    IF (
        _temP,
        "<rect x='" & ( W - 262 ) & "' y='8' width='16' height='16' rx='2' fill='«TRAC»'/><text x='" & ( W - 240 ) & "' y='23' font-size='20' fill='«CLARO»'>" & _perP & "</text>"
    )
        & "<rect x='" & ( W - 128 ) & "' y='8' width='16' height='16' rx='2' fill='«AZUL»'/><text x='" & ( W - 106 ) & "' y='23' font-size='20' font-weight='600' fill='«TEXTO»'>" & _perA & "</text>"
RETURN
    _css
        & "<svg xmlns='http://www.w3.org/2000/svg' width='" & W & "' height='" & H & "' viewBox='0 0 " & W & " " & H & "' style='display:block' font-family='Segoe UI,sans-serif'>"
        & Grade & Eixo & Barras & Legenda & Dicas
        & "</svg>"'''
    troca = {'W': W_SVG_COLUNAS, 'H': H_SVG, 'WD': W_ABA, 'DIV': DIV, 'SEC': SEC, 'AZUL': AZUL, 'TRAC': TRAC, 'CLARO': CLARO,
             'TEXTO': TEXTO, 'ABA': FUNDO_ABA, 'BOTAO_B': BOTAO_B, 'MD': marca['d'], 'MA': marca['a'], 'MF': marca['f'], 'MS': marca['s']}
    return re.sub(u'«(\\w+)»', lambda m: str(troca[m.group(1)]), dax)


# ============================================================== rosca (SVG)
def medida_rosca():
    dax = '''VAR W = «W»
VAR H = «H»
VAR CX = 152
VAR CY = 161
VAR RE = 146
VAR RI = 96
VAR _ano = [En Ano Ref]
VAR _mes = [En Mês Ref]
VAR _ini = DATE ( _ano, _mes, 1 )
VAR _fim = EDATE ( _ini, 1 )
VAR _selecao = VALUES ( 'Energia Área'[Área] )    -- áreas marcadas na segmentação (todas, se nada ou "Selecionar tudo")
VAR _filtrado = COUNTROWS ( _selecao ) < COUNTROWS ( ALL ( 'Energia Área'[Área] ) )
VAR Tb =
    ADDCOLUMNS (
        ALL ( 'Energia Área' ),
        "@k",
            VAR _id = 'Energia Área'[ID_Indicador]
            VAR _x =
                CALCULATE (
                    [En kWh],    -- energia estimada da área em kWh
                    'Dados BI'[Indicador] = _id,
                    'Dados BI'[Data] >= _ini,
                    'Dados BI'[Data] < _fim
                )
            RETURN IF ( _x > 0, _x ),
        "@v",
            VAR _id = 'Energia Área'[ID_Indicador]
            RETURN
                CALCULATE (
                    [En Valor],
                    'Dados BI'[Indicador] = _id,
                    'Dados BI'[Data] >= _ini,
                    'Dados BI'[Data] < _fim
                )
    )
VAR _tot = SUMX ( Tb, [@k] )
-- ordena as fatias da maior para a menor: @cum = soma das fatias anteriores, @idx = posição
VAR T =
    ADDCOLUMNS (
        FILTER ( Tb, NOT ISBLANK ( [@k] ) ),
        "@cum",
            VAR _k = [@k]
            VAR _o = 'Energia Área'[Ordem]
            RETURN SUMX ( FILTER ( Tb, [@k] > _k || ( [@k] = _k && 'Energia Área'[Ordem] < _o ) ), [@k] ) + 0,
        "@idx",
            VAR _k = [@k]
            VAR _o = 'Energia Área'[Ordem]
            RETURN COUNTROWS ( FILTER ( Tb, NOT ISBLANK ( [@k] ) && ( [@k] > _k || ( [@k] = _k && 'Energia Área'[Ordem] < _o ) ) ) ) + 0
    )
-- ===== daqui para baixo é só desenho (gerado por ferramentas/preview/gerar_en.py) =====
VAR Fatias =
    CONCATENATEX (
        T,
        VAR _s0 = [@cum] / _tot
        VAR _s1 = MIN ( ( [@cum] + [@k] ) / _tot, _s0 + 0.9999 )
        VAR _a0 = 2 * PI () * _s0 - PI () / 2
        VAR _a1 = 2 * PI () * _s1 - PI () / 2
        VAR _am = ( _a0 + _a1 ) / 2
        VAR _rl = ( RE + RI ) / 2
        VAR _big = IF ( _s1 - _s0 > 0.5, "1", "0" )
        VAR _pct = [@k] / _tot
        VAR _op = IF ( NOT _filtrado || 'Energia Área'[Área] IN _selecao, "1", "0.25" )
        VAR _d =
            "M" & FORMAT ( CX + RE * COS ( _a0 ), "0.0", "en-US" ) & " " & FORMAT ( CY + RE * SIN ( _a0 ), "0.0", "en-US" )
                & " A" & RE & " " & RE & " 0 " & _big & " 1 " & FORMAT ( CX + RE * COS ( _a1 ), "0.0", "en-US" ) & " " & FORMAT ( CY + RE * SIN ( _a1 ), "0.0", "en-US" )
                & " L" & FORMAT ( CX + RI * COS ( _a1 ), "0.0", "en-US" ) & " " & FORMAT ( CY + RI * SIN ( _a1 ), "0.0", "en-US" )
                & " A" & RI & " " & RI & " 0 " & _big & " 0 " & FORMAT ( CX + RI * COS ( _a0 ), "0.0", "en-US" ) & " " & FORMAT ( CY + RI * SIN ( _a0 ), "0.0", "en-US" )
                & " Z"
        RETURN
            "<path class='sl s" & 'Energia Área'[Ordem] & "' d='" & _d & "' fill='" & 'Energia Área'[Cor] & "' stroke='«PAINEL»' stroke-width='2' opacity='" & _op & "'/>"
                & IF (
                    _pct >= 0.04,
                    "<text pointer-events='none' x='" & FORMAT ( CX + _rl * COS ( _am ), "0.0", "en-US" ) & "' y='" & FORMAT ( CY + _rl * SIN ( _am ) + 7, "0.0", "en-US" ) & "' text-anchor='middle' font-size='20' font-weight='700' fill='" & 'Energia Área'[CorTexto] & "' opacity='" & _op & "'>"
                        & FORMAT ( _pct, "0%", "pt-BR" ) & "</text>"
                ),
        "",
        [@cum], ASC
    )
VAR Centro =
    "<g class='cd0' pointer-events='none'>"
        & "<text x='" & CX & "' y='" & ( CY - 20 ) & "' text-anchor='middle' font-size='20' fill='«SEC»'>Total estimado</text>"
        & "<text x='" & CX & "' y='" & ( CY + 22 ) & "' text-anchor='middle' font-size='36' font-weight='700' fill='«TEXTO»'>" & FORMAT ( _tot / 1000, "#,0", "pt-BR" ) & " MWh</text>"
        & "</g>"
-- centro alternativo de cada fatia, oculto até o mouse passar nela
VAR Centros =
    CONCATENATEX (
        T,
        "<g class='cc c" & 'Energia Área'[Ordem] & "' opacity='0' pointer-events='none'>"
            & "<text x='" & CX & "' y='" & ( CY - 38 ) & "' text-anchor='middle' font-size='20' font-weight='700' fill='#7cc4f8'>" & 'Energia Área'[Área] & "</text>"
            & "<text x='" & CX & "' y='" & ( CY - 6 ) & "' text-anchor='middle' font-size='26' font-weight='700' fill='«TEXTO»'>" & FORMAT ( [@k] / 1000, "#,0.0", "pt-BR" ) & " MWh</text>"
            & "<text x='" & CX & "' y='" & ( CY + 22 ) & "' text-anchor='middle' font-size='17' fill='«CLARO»'>" & FORMAT ( [@k] / _tot, "0.0%", "pt-BR" ) & " do total</text>"
            & "<text x='" & CX & "' y='" & ( CY + 46 ) & "' text-anchor='middle' font-size='17' fill='«CLARO»'>" & FORMAT ( [@v], "0.000", "pt-BR" ) & " kWh/m³</text>"
            & "</g>",
        "",
        [@cum], ASC
    )
VAR Legenda =
    CONCATENATEX (
        T,
        VAR _y = CY - 100 + [@idx] * 40
        VAR _peso = IF ( _filtrado && 'Energia Área'[Área] IN _selecao, " font-weight='700'", "" )
        RETURN
            "<rect x='" & ( W - 150 ) & "' y='" & ( _y - 10 ) & "' width='18' height='18' rx='3' fill='" & 'Energia Área'[Cor] & "'/>"
                & "<text x='" & ( W - 124 ) & "' y='" & ( _y + 7 ) & "' font-size='20' fill='«TEXTO»'" & _peso & ">" & 'Energia Área'[Área] & "</text>"
                & "<text x='" & ( W - 4 ) & "' y='" & ( _y + 7 ) & "' text-anchor='end' font-size='20' font-weight='700' fill='«TEXTO»'>" & FORMAT ( [@k] / _tot, "0%", "pt-BR" ) & "</text>",
        "",
        [@idx], ASC
    )
VAR _css =
    "<style>"
        & ".sl{cursor:help;transition:opacity .15s}"
        & ".sl:hover{opacity:1;stroke:«TEXTO»;stroke-width:3}"
        & ".cd0,.cc{transition:opacity .15s}"
        & CONCATENATEX ( T, ".s" & 'Energia Área'[Ordem] & ":hover~.c" & 'Energia Área'[Ordem], ",", [@cum], ASC ) & "{opacity:1}"
        & CONCATENATEX ( T, ".s" & 'Energia Área'[Ordem] & ":hover~.cd0", ",", [@cum], ASC ) & "{opacity:0}"
        & "</style>"
VAR Abre = "<svg xmlns='http://www.w3.org/2000/svg' width='" & W & "' height='" & H & "' viewBox='0 0 " & W & " " & H & "' style='display:block' font-family='Segoe UI,sans-serif'>"
RETURN
    IF (
        _tot > 0,
        _css & Abre & Fatias & Centro & Centros & Legenda & "</svg>",
        Abre & "<text x='" & CX & "' y='" & CY & "' text-anchor='middle' font-size='20' fill='«SEC»'>Sem leitura no mês</text></svg>"
    )'''
    troca = {'W': W_SVG_ROSCA, 'H': H_SVG, 'PAINEL': PAINEL, 'SEC': SEC, 'TEXTO': TEXTO, 'CLARO': CLARO}
    return re.sub(u'«(\\w+)»', lambda m: str(troca[m.group(1)]), dax)


# ======================================================== tabela de variação
def medida_variacao():
    seta = ("<svg width='18' height='18' viewBox='0 0 16 16' fill='none' stroke='" + TEXTO + "' stroke-width='2.4' "
            "stroke-linecap='round' stroke-linejoin='round' style='flex:none'><path d='\" & IF ( _d >= 0, \"" + M.SETA['+']
            + "\", \"" + M.SETA['-'] + "\" ) & \"'/></svg>")
    dax = '''VAR _ano = [En Ano Ref]
VAR _mes = [En Mês Ref]
VAR _ini = DATE ( _ano, _mes, 1 )
VAR _fim = EDATE ( _ini, 1 )
VAR _iniMA = EDATE ( _ini, -1 )
VAR _iniAno = DATE ( _ano, 1, 1 )
VAR _minDias = 5                             -- a variação só aparece se o mês anterior tiver ao menos 5 dias com leitura
VAR _tA = FORMAT ( _ini, "mmm/yy", "pt-BR" )            -- cabeçalho curto (Dez/26): cabe com a letra da TV
VAR _tM = FORMAT ( _iniMA, "mmm/yy", "pt-BR" )
VAR _perA = UPPER ( LEFT ( _tA, 1 ) ) & MID ( _tA, 2, 20 )
VAR _perM = UPPER ( LEFT ( _tM, 1 ) ) & MID ( _tM, 2, 20 )
-- as 6 áreas e, por último, o consumo unitário da planta
VAR Lista =
    UNION (
        SELECTCOLUMNS ( ALL ( 'Energia Área' ), "Ordem", 'Energia Área'[Ordem] + 0, "Nome", 'Energia Área'[Área] & "", "ID", 'Energia Área'[ID_Indicador] & "" ),
        ROW ( "Ordem", 99, "Nome", "Planta", "ID", "Energia (KWh/m³)" )
    )
VAR T =
    ADDCOLUMNS (
        Lista,
        "@v",
            VAR _id = [ID]
            VAR _x = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _ini, 'Dados BI'[Data] < _fim )
            RETURN IF ( _x > 0, _x ),
        "@vMA",
            VAR _id = [ID]
            VAR _x = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniMA, 'Dados BI'[Data] < _ini )
            RETURN IF ( _x > 0, _x ),
        "@vAno",
            VAR _id = [ID]
            VAR _x = CALCULATE ( [En Valor], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniAno, 'Dados BI'[Data] < _fim )
            RETURN IF ( _x > 0, _x ),
        "@nMA",
            VAR _id = [ID]
            RETURN CALCULATE ( [En Dias], 'Dados BI'[Indicador] = _id, 'Dados BI'[Data] >= _iniMA, 'Dados BI'[Data] < _ini )
    )
-- ===== daqui para baixo é só desenho (gerado por ferramentas/preview/gerar_en.py) =====
VAR _num = "<div style='width:92px;flex:none;text-align:right"
VAR Linhas =
    CONCATENATEX (
        T,
        VAR _v = [@v]
        VAR _fmt = "0.000"
        VAR _temMA = [@vMA] > 0 && [@nMA] >= _minDias
        VAR _d = IF ( NOT ISBLANK ( _v ) && _temMA, ROUND ( _v / [@vMA] - 1, 3 ) )
        RETURN
            "<div style='flex:1 1 0;min-height:0;display:flex;align-items:center;border-top:1px solid «DIV»;font-size:22px" & IF ( [Ordem] = 99, ";font-weight:700;background:«CALMO»", "" ) & "'>"
                & "<div style='width:104px;flex:none;padding-left:12px;white-space:nowrap;font-weight:" & IF ( [Ordem] = 99, "700", "600" ) & "'>" & [Nome] & "</div>"
                & _num & ";font-weight:700'>" & IF ( ISBLANK ( _v ), "&#8212;", FORMAT ( _v, _fmt, "pt-BR" ) ) & "</div>"
                & _num & ";color:«CLARO»'>" & IF ( _temMA, FORMAT ( [@vMA], _fmt, "pt-BR" ), "&#8212;" ) & "</div>"
                & "<div style='flex:1;min-width:0;padding-left:18px;display:flex;align-items:center;gap:6px;white-space:nowrap'>"
                & IF ( ISBLANK ( _d ), "<span style='color:«SEC»'>&#8212;</span>", IF ( _d = 0, "", "«SETA»" ) & "<b>" & FORMAT ( _d, "+0.0%;-0.0%;0.0%", "pt-BR" ) & "</b><span style='font-size:20px;font-weight:400;color:«SEC»;margin-left:2px'>" & SWITCH ( TRUE (), _d < 0, "melhorou", _d > 0, "piorou", "" ) & "</span>" )
                & "</div>"
                & "<div style='width:112px;flex:none;text-align:right;padding-right:12px;color:«CLARO»'>" & IF ( ISBLANK ( [@vAno] ), "&#8212;", FORMAT ( [@vAno], _fmt, "pt-BR" ) ) & "</div>"
                & "</div>",
        "",
        [Ordem], ASC
    )
RETURN
    "<div style='flex:1;min-height:0;display:flex;flex-direction:column'>"
        & "<div style='height:36px;flex:none;display:flex;align-items:center;font-size:20px;font-weight:600;color:«SEC»'>"
        & "<div style='width:104px;flex:none;padding-left:12px'>Área</div>" & _num & ";color:«TEXTO»'>" & _perA & "</div>" & _num & "'>" & _perM & "</div>"
        & "<div style='flex:1;min-width:0;padding-left:18px'>Variação</div>" & "<div style='width:112px;flex:none;text-align:right;padding-right:12px;white-space:nowrap'>Acum. " & _ano & "</div>"
        & "</div>"
        & Linhas
        & "</div>"'''
    troca = {'DIV': DIV, 'CALMO': CAB_CALMO, 'CLARO': CLARO, 'SEC': SEC, 'TEXTO': TEXTO, 'SETA': seta}
    return re.sub(u'«(\\w+)»', lambda m: str(troca[m.group(1)]), dax)


# ================================================================ comparativo
def medida_comparativo():
    def painel(largura, titulo, unidade, miolo, em_coluna=False, nota=''):
        return ("<div style='" + largura + ";display:flex;flex-direction:column;background:" + PAINEL + ";border:1px solid " + LINHA
                + ";border-radius:3px'><div style='height:%dpx;flex:none;display:flex;align-items:baseline;gap:10px;padding:0 %dpx;"
                  "line-height:%dpx;white-space:nowrap;border-bottom:1px solid %s'>" % (H_TIT_COMP, FOLGA_COMP, H_TIT_COMP, DIV)
                + "<span style='font-size:30px;font-weight:700'>" + titulo + "</span><span style='font-size:20px;color:" + SEC + "'>"
                + unidade + "</span>" + ("<span style='margin-left:auto;font-size:20px;color:" + SEC + "'>" + nota + "</span>" if nota else '')
                + "</div><div style='flex:1;min-height:0;padding:10px %dpx 8px;%s'>" % (
                    FOLGA_COMP, 'display:flex;flex-direction:column' if em_coluna else '')
                + miolo + "</div></div>")
    html = (RESET + M.RAIZ + "display:flex;gap:%dpx'>" % VAO
            + painel('width:%dpx;flex:none' % W_COLUNAS, 'Consumo por área', 'kWh/m³', F('[SVG Energia Barras]'),
                     nota='segue o filtro Área')
            + painel('width:%dpx;flex:none' % W_TABELA, 'Variação do consumo', 'kWh/m³', F('[HTML Energia Variação]'), True)
            + painel('flex:1;min-width:0', 'Participação por área', '% da energia', F('[SVG Energia Rosca]'))
            + "</div>")
    return texto(html)


# ------------------------------------------------------------------ medidas
# (nome, pasta, descrição, DAX). A ordem é a do arquivo.
MEDIDAS = [
    ('SVG Energia Barras', 'SVG',
     ['Gráfico de colunas (SVG): consumo por área no mês de referência (azul) e no mês anterior (cinza-azulado).',
      'Ao passar o mouse numa área, abre um cartão com os dois valores, a variação, a meta e a marca de situação.'],
     medida_barras()),
    ('SVG Energia Rosca', 'SVG',
     ['Rosca (SVG): participação de cada área na energia estimada (kWh) do mês de referência.',
      'Ao passar o mouse numa fatia, o centro da rosca mostra a energia, a participação e o consumo específico da área.'],
     medida_rosca()),
    ('HTML Energia Período', 'HTML',
     ['Caixa do cabeçalho com o mês de referência em uso e os rótulos das três segmentações (Ano, Mês e Área), que ficam por cima.',
      'Ao passar o mouse na caixa, abre embaixo o intervalo com leitura de energia no mês e de onde vem o mês exibido.'],
     medida_periodo()),
    ('HTML Energia Planta', 'HTML',
     ['Bloco "Planta": o consumo unitário de energia do mês em destaque, com a meta, o medidor (faixa verde = meta, ponteiro = valor),',
      'a variação sobre o mês anterior, o valor do mês anterior e o acumulado do ano. A meta fica no trecho EDITAR AQUI.'],
     medida_planta()),
    ('HTML Energia Consumo Áreas', 'HTML',
     ['Bloco "Consumo específico por área": valor do mês, meta, medidor (faixa verde = meta, ponteiro = valor) e variação sobre o mês',
      'anterior de cada área. A linha fora da meta ou em atenção ganha cor e o desvio em palavras. Ao passar o mouse numa linha, abre a aba',
      'com o mês anterior, o acumulado do ano, a meta, a energia estimada, a média diária, o volume entregue e a participação.'],
     medida_consumo()),
    ('HTML Energia Perdas', 'HTML',
     ['Bloco "Perdas da unidade": valor do mês (%), meta, medidor (faixa verde = meta, ponteiro = valor) e variação sobre o mês anterior,',
      'em pontos percentuais, de cada perda. Ao passar o mouse numa linha, abre a aba com o mês anterior, o acumulado do ano, a meta,',
      'a parcela da perda total, os dias com leitura e a menor e a maior leitura diária do mês.'],
     medida_perdas()),
    ('HTML Energia Variação', 'HTML',
     ['Tabela "Variação do consumo": o valor do mês de cada área e da planta, o do mês anterior, a variação entre os dois',
      'e o acumulado do ano. A variação só aparece quando o mês anterior tem ao menos 5 dias com leitura.',
      'É desenhada dentro do painel do meio da medida HTML Energia Comparativo.'],
     medida_variacao()),
    ('HTML Energia Comparativo', 'HTML',
     ['Faixa "Comparativo mensal": três painéis lado a lado, com as colunas por área (SVG), a tabela de variação e a rosca',
      'de participação (SVG).'],
     medida_comparativo()),
    ('HTML Energia Resumo', 'HTML',
     ['Resumo da página, na faixa de situação: quantas áreas estão fora da meta, em atenção, dentro da meta e sem meta,',
      'a energia estimada das 6 áreas e a perda total do mês. Não responde ao mouse: o detalhe do estado dos dados abre por cima.'],
     medida_resumo()),
    ('HTML Energia Legenda', 'HTML',
     ['Legenda da página Energia: as marcas de situação, o medidor, a barra dos indicadores sem meta e a variação.'],
     texto(legenda())),
]
NOME = {'periodo': 'HTML Energia Período', 'planta': 'HTML Energia Planta', 'consumo': 'HTML Energia Consumo Áreas',
        'perdas': 'HTML Energia Perdas', 'comparativo': 'HTML Energia Comparativo', 'resumo': 'HTML Energia Resumo',
        'legenda': 'HTML Energia Legenda'}


def tag(nome):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, 'aquapolo.energia.' + nome))


def blocos_de_medida(linhas):
    """Onde começa e termina cada medida do arquivo: [(nome, pasta, início, fim)]. O início inclui os comentários ///."""
    ini = [i for i, l in enumerate(linhas) if l.startswith('\tmeasure ')]
    fim_geral = next(i for i, l in enumerate(linhas) if l.startswith('\tcolumn '))
    out = []
    for n, i in enumerate(ini):
        a = i
        while linhas[a - 1].startswith('\t///'):
            a -= 1
        prox = ini[n + 1] if n + 1 < len(ini) else fim_geral
        b = prox
        while n + 1 < len(ini) and linhas[b - 1].startswith('\t///'):
            b -= 1
        nome = re.match(r"\tmeasure\s+'?([^'=]+?)'?\s*=", linhas[i]).group(1)
        pasta = next((l.split(':', 1)[1].strip() for l in linhas[i:prox] if l.startswith('\t\tdisplayFolder:')), '')
        marca = next((l.split(':', 1)[1].strip() for l in linhas[i:prox] if l.startswith('\t\tlineageTag:')), '')
        out.append((nome, pasta, a, b, marca))
    return out, fim_geral


def tmdl():
    """O arquivo novo: o cabeçalho e as medidas da pasta Base como estão, e as medidas de desenho geradas aqui."""
    bruto = io.open(DESTINO, encoding='utf-8', newline='').read()
    fim_linha = '\r\n' if '\r\n' in bruto else '\n'
    linhas = bruto.replace('\r\n', '\n').split('\n')
    blocos, fim_geral = blocos_de_medida(linhas)
    marcas = {nome: marca for nome, _, _, _, marca in blocos}
    TAB = '\t'
    out = linhas[:blocos[0][2]]
    for nome, pasta, a, b, _ in blocos:
        if pasta == 'Base':
            out += linhas[a:b]
    for nome, pasta, doc, dax in MEDIDAS:
        out += [TAB + '/// ' + l for l in doc]
        out.append(TAB + "measure '" + nome + "' = ```")
        out += [(TAB * 3 + l) if l.strip() else '' for l in dax.split('\n')]
        out += [TAB * 3 + '```', TAB * 2 + 'displayFolder: ' + pasta, TAB * 2 + 'lineageTag: ' + (marcas.get(nome) or tag(nome)), '']
    out += linhas[fim_geral:]
    return fim_linha.join(out)


if __name__ == '__main__':
    novo = tmdl()
    io.open(DESTINO, 'w', encoding='utf-8', newline='').write(novo)
    print('ESCRITO:', DESTINO.name, '|', len(MEDIDAS), 'medidas de desenho')
    for nome, _, _, dax in MEDIDAS:
        print('   %-28s %6d caracteres de DAX' % (nome, len(dax)))
