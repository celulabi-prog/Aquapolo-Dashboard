# -*- coding: utf-8 -*-
"""Gera 'Medidas Volumes.tmdl' a partir do MESMO molde usado no preview.

Tudo sai da tabela 'Volumes BI' (planilha 'Dados BI - Copia.xlsx'): vazão dos clientes, Blend e Perdas.
"""
import io, pathlib, uuid
import molde
from estilo import *
from apoio import MEDIDAS, media, pond, do_mes, META_VOL, TETO_BLEND, TETO_PERDAS
import indicadores_op as IX
from dados import DIAS_CHEIO

REPO = pathlib.Path(__file__).resolve().parents[2]
TOL = IX.TOLERANCIA


def m(nome, doc, dax, pasta='Página Volumes', fmt=None):
    MEDIDAS.append({'nome': nome, 'doc': doc, 'dax': dax.strip(), 'pasta': pasta, 'fmt': fmt})


def F(expr):
    """Um valor que, no DAX, vem de uma expressão."""
    return '" & ' + expr + ' & "'


def texto(html):
    """Fecha o HTML montado pelo molde como um literal DAX."""
    return '"' + html + '"'


def rot(k):
    return 'FORMAT ( DATE ( INT ( ( %s - 1 ) / 12 ), MOD ( %s - 1, 12 ) + 1, 1 ), "mmm/yy", "pt-BR" )' % (k, k)


SEMDADOS = ('"<style>html,body{margin:0;padding:0;height:100%}</style>'
            '<div style=\'' + molde.FONTE + CARD + ';align-items:center;justify-content:center;'
            'color:' + SEC + ';font-size:12px\'>Sem dados para o período selecionado</div>"')

FMT_N = 'FORMAT ( %s, "#,##0" )'
FMT_N1 = 'FORMAT ( %s, "#,##0.0" )'
FMT_P = 'FORMAT ( %s, "+0.0%%;-0.0%%" )'
FMT_PC = 'FORMAT ( %s, "0.0%%" )'
FMT_PCN = 'IF ( ISBLANK ( %s ), "&#8212;", FORMAT ( %s, "0.0%%" ) )'   # sem leitura vira travessão


def pcn(x):
    return FMT_PCN % (x, x)

FMT_PP = 'FORMAT ( %s * 100, "+0.0;-0.0" ) & " p.p."'
SETA = 'IF ( %s >= 0, "&#9650;", "&#9660;" )'
TRACO = '"&#8212;"'
# volume: subir é bom
COR_V = 'IF ( NOT ( %s ), "' + CINZA + '", IF ( %s >= 0, "' + VERDE + '", "' + VERMELHO + '" ) )'
# blend e perdas: cair é bom
COR_VM = 'IF ( NOT ( %s ), "' + CINZA + '", IF ( %s <= 0, "' + VERDE + '", "' + VERMELHO + '" ) )'


def cor_piso(v, ref):
    """Mesma regra de IX.cor_de para 'maior': verde no piso, amarelo até TOL abaixo."""
    return ('IF ( ISBLANK ( %s ), "%s", IF ( %s >= %s, "%s", IF ( %s >= %s * %s, "%s", "%s" ) ) )'
            % (v, CINZA, v, ref, VERDE, v, ref, 1 - TOL, AMARELO, VERMELHO))


def cor_teto(v, ref):
    """Mesma regra de IX.cor_de para 'menor': verde até o teto, amarelo até TOL acima."""
    return ('IF ( ISBLANK ( %s ), "%s", IF ( %s <= %s, "%s", IF ( %s <= %s * %s, "%s", "%s" ) ) )'
            % (v, CINZA, v, ref, VERDE, v, ref, 1 + TOL, AMARELO, VERMELHO))


# ------------------------------------------------------------------ cabeçalho
m('HTML Vol Cabeçalho', 'Faixa do topo: identificação, legenda de cores e data da última leitura da planilha.', """
VAR _ult = CALCULATE ( MAX ( 'Volumes BI'[Data] ), ALL ( 'Volumes BI' ) )
VAR _html = """ + texto(molde.cabecalho({'ult': F('FORMAT ( _ult, "dd/mm/yyyy" )')})) + """
RETURN IF ( ISBLANK ( _ult ), """ + SEMDADOS + """, _html )
""")

# -------------------------------------------------------------- cartão da meta
m('HTML Vol Cartão Meta', 'Meta contratual de volume dos clientes, em m³/d e em L/s.', """
VAR _meta = [Vol Meta]
VAR _html = """ + texto(molde.card_meta({
    'meta': F(FMT_N % '_meta'), 'meta_ls': F(FMT_N1 % 'DIVIDE ( _meta, 86.4 )')})) + """
RETURN _html
""")

# --------------------------------------------------------------- cartão volume
m('HTML Vol Cartão Volume', 'Volume do mês de referência, vazão equivalente e variação contra o mês anterior.', """
VAR _m = [Vol Mês Idx]
VAR _vol = [Vol do Mês]
VAR _ls = [Vol Vazão do Mês]
VAR _ant = [Vol Mês Anterior]
VAR _rot = """ + rot('_m') + """
VAR _rotAnt = """ + rot('_m - 1') + """
VAR _tem = NOT ISBLANK ( _ant ) && _ant <> 0
VAR _var = DIVIDE ( _vol - _ant, _ant )
VAR _html = """ + texto(molde.card_volume({
    'rot': F('_rot'), 'rot_ant': F('_rotAnt'),
    'vol': F(FMT_N % '_vol'), 'ls': F(FMT_N1 % '_ls'),
    'ant': F('IF ( _tem, ' + (FMT_N % '_ant') + ', ' + TRACO + ' )'),
    'var_mes': F('IF ( _tem, ' + (FMT_P % '_var') + ', ' + TRACO + ' )'),
    'cor_var': F(COR_V % ('_tem', '_var')), 'seta_var': F('IF ( _tem, ' + (SETA % '_var') + ', "" )')})) + """
RETURN IF ( ISBLANK ( _m ) || ISBLANK ( _vol ), """ + SEMDADOS + """, _html )
""")

# -------------------------------------------------------------- cartão situação
m('HTML Vol Cartão Situação', 'Situação do volume do mês contra a meta contratual: verde no piso, amarelo até 10% abaixo, vermelho além disso.', """
VAR _m = [Vol Mês Idx]
VAR _vol = [Vol do Mês]
VAR _meta = [Vol Meta]
VAR _dias = [Vol Dias do Mês]
VAR _cor = """ + cor_piso('_vol', '_meta') + """
VAR _txt = SWITCH ( _cor, \"""" + VERDE + """\", "Dentro da meta", \"""" + AMARELO + """\", "Atenção", \"""" + VERMELHO + """\", "Abaixo da meta", "Sem leitura" )
VAR _html = """ + texto(molde.card_situacao({
    'cor': F('_cor'), 'icone': F('IF ( _cor = "' + VERDE + '", "&#10003;", "&#33;" )'), 'texto': F('_txt'),
    'sub': 'Meta &#8805; ' + F(FMT_N % '_meta') + ' m&#179;/d' + F('IF ( _dias < %d, " &#183; mês parcial, " & _dias & " dias", "" )' % DIAS_CHEIO)})) + """
RETURN IF ( ISBLANK ( _m ) || ISBLANK ( _vol ), """ + SEMDADOS + """, _html )
""")

# ------------------------------------------------------------ resumo do mês
def _linha(nome, meta, valor, at, cor, var, cor_var):
    return molde.linha_resumo({
        'nome': nome, 'meta': meta, 'valor': valor, 'cor': F(cor),
        'larg': F('FORMAT ( MIN ( MAX ( DIVIDE ( %s, 1.3 ) * 100, 0 ), 100 ), "0" )' % at),
        'pct': F('IF ( ISBLANK ( %s ), "&#8212;", FORMAT ( %s, "0%%" ) )' % (at, at)), 'var': var, 'cor_var': cor_var})


LINHAS = (
    _linha('Clientes', 'Meta &#8805; ' + F(FMT_N % '_meta') + ' m&#179;/d', F(FMT_N % '_vC') + ' m&#179;/d', '_atC', '_corC',
           F('IF ( _temC, ' + (SETA % '_dC') + ' & " " & ' + (FMT_P % '_dC') + ', ' + TRACO + ' )'), F(COR_V % ('_temC', '_dC')))
    + _linha('Blend', 'Teto &#8804; ' + F(FMT_PC % '_tB'), F(pcn('_vB')), '_atB', '_corB',
             F('IF ( _temB, ' + (SETA % '_dB') + ' & " " & ' + (FMT_PP % '_dB') + ', ' + TRACO + ' )'), CLARO)
    + _linha('Perdas', 'Teto &#8804; ' + F(FMT_PC % '_tP'), F(pcn('_vP')), '_atP', '_corP',
             F('IF ( _temP, ' + (SETA % '_dP') + ' & " " & ' + (FMT_PP % '_dP') + ', ' + TRACO + ' )'), F(COR_VM % ('_temP', '_dP'))))

m('HTML Vol Resumo', 'Os três indicadores do mês de referência (volume dos clientes, Blend e Perdas), cada um contra a sua meta, com a variação sobre o mês anterior. A barra é colorida pelo status e traz um tracejado na marca de 100% da meta.', """
VAR _m = [Vol Mês Idx]
VAR _rot = """ + rot('_m') + """
VAR _meta = [Vol Meta]
VAR _vC = [Vol do Mês]
VAR _aC = [Vol Mês Anterior]
VAR _atC = DIVIDE ( _vC, _meta )
VAR _corC = """ + cor_piso('_vC', '_meta') + """
VAR _temC = NOT ISBLANK ( _aC ) && _aC <> 0
VAR _dC = DIVIDE ( _vC - _aC, _aC )
VAR _tB = [Vol Teto Blend]
VAR _vB = [Vol Blend do Mês]
VAR _aB = [Vol Blend Mês Anterior]
VAR _atB = DIVIDE ( _vB, _tB )
VAR _corB = """ + cor_teto('_vB', '_tB') + """
VAR _temB = NOT ISBLANK ( _aB ) && NOT ISBLANK ( _vB )
VAR _dB = _vB - _aB
VAR _tP = [Vol Teto Perdas]
VAR _vP = [Vol Perdas do Mês]
VAR _aP = [Vol Perdas Mês Anterior]
VAR _atP = DIVIDE ( _vP, _tP )
VAR _corP = """ + cor_teto('_vP', '_tP') + """
VAR _temP = NOT ISBLANK ( _aP ) && NOT ISBLANK ( _vP )
VAR _dP = _vP - _aP
VAR _html = """ + texto(molde.resumo({'rot': F('_rot')}, LINHAS)) + """
RETURN IF ( ISBLANK ( _m ) || ISBLANK ( _vC ), """ + SEMDADOS + """, _html )
""")

# ------------------------------------------------------------ histórico mensal
LINHA_HIST = molde.linha_historico({
    'rot': F('[@Rot]'), 'vol': F(FMT_N % '_v'), 'ls': F(FMT_N1 % '[@LS]'),
    'blend': F(pcn('[@B]')), 'perdas': F(pcn('[@P]')), 'dias': F('FORMAT ( [@D] + 0, "0" )'),
    'larg': F('FORMAT ( _larg, "0" )'),
    'fundo': F('IF ( _foco, "#16304f", "transparent" )'),
    'cor_rot': F('IF ( _foco, "' + BRANCO + '", "' + SEC + '" )'),
    'cor_blend': F(cor_teto('[@B]', '_tB')), 'cor_perdas': F(cor_teto('[@P]', '_tP')),
    'cor_dias': F('IF ( [@D] < %d, "%s", "%s" )' % (DIAS_CHEIO, AMARELO, SEC)),
    'cor_var': F(COR_V % ('_tem', '_d')),
    'var': F('IF ( _tem, ' + (SETA % '_d') + ' & " " & ' + (FMT_P % '_d') + ', ' + TRACO + ' )')})

m('HTML Vol Histórico', 'Os meses da planilha até o mês de referência (no máximo 13). A barra é escalada a partir de 94% do menor valor, não do zero, para as diferenças ficarem legíveis. Média, mínimo e máximo do rodapé só contam meses com 25 dias ou mais.', """
VAR _m = [Vol Mês Idx]
VAR _tB = [Vol Teto Blend]
VAR _tP = [Vol Teto Perdas]
VAR _meses = FILTER ( ALL ( 'Meses Volumes' ), 'Meses Volumes'[MesIdx] >= _m - 12 && 'Meses Volumes'[MesIdx] <= _m )
VAR _hist =
    ADDCOLUMNS (
        _meses,
        "@Rot", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + rot('_k') + """,
        "@V", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + media('Volume m³/d', do_mes('_k')) + """,
        "@LS", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + media('Vazão L/s', do_mes('_k')) + """,
        "@B", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + pond('Blend', do_mes('_k')) + """,
        "@P", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + pond('Perdas', do_mes('_k')) + """,
        "@A", VAR _k = 'Meses Volumes'[MesIdx] - 1 RETURN """ + media('Volume m³/d', do_mes('_k')) + """,
        "@D", VAR _k = 'Meses Volumes'[MesIdx] RETURN CALCULATE ( COUNTROWS ( 'Volumes BI' ), """ + do_mes('_k') + """ )
    )
VAR _piso = MINX ( _hist, [@V] ) * 0.94
VAR _faixa = MAX ( MAXX ( _hist, [@V] ) - _piso, 0.0001 )
VAR _cheios = FILTER ( _hist, [@D] >= """ + str(DIAS_CHEIO) + """ )
VAR _media = AVERAGEX ( _cheios, [@V] )
VAR _min = MINX ( _cheios, [@V] )
VAR _max = MAXX ( _cheios, [@V] )
VAR _mMin = MAXX ( TOPN ( 1, FILTER ( _cheios, [@V] = _min ), 'Meses Volumes'[MesIdx], DESC ), [@Rot] )
VAR _mMax = MAXX ( TOPN ( 1, FILTER ( _cheios, [@V] = _max ), 'Meses Volumes'[MesIdx], DESC ), [@Rot] )
VAR _linhas =
    CONCATENATEX (
        _hist,
        VAR _v = [@V]
        VAR _tem = NOT ISBLANK ( [@A] ) && [@A] <> 0 && NOT ISBLANK ( _v )
        VAR _d = DIVIDE ( _v - [@A], [@A] )
        VAR _larg = 55 + DIVIDE ( _v - _piso, _faixa ) * 45
        VAR _foco = 'Meses Volumes'[MesIdx] = _m
        RETURN """ + texto(LINHA_HIST) + """,
        "",
        'Meses Volumes'[MesIdx], ASC
    )
VAR _html = """ + texto(molde.historico({
    'contexto': F('COUNTROWS ( _hist ) & " meses"'), 'media': F(FMT_N % '_media'),
    'media_ls': F(FMT_N1 % 'DIVIDE ( _media, 86.4 )'),
    'min': F(FMT_N % '_min'), 'min_mes': F('_mMin'),
    'max': F(FMT_N % '_max'), 'max_mes': F('_mMax')}, F('_linhas'))) + """
RETURN IF ( ISBLANK ( _m ) || COUNTROWS ( _hist ) = 0, """ + SEMDADOS + """, _html )
""")

# ----------------------------------------------------------------- diagnóstico
def _ld(rotulo_, valor, lado='', sub=None, cor=None, unidade=True):
    d = {'rotulo': rotulo_, 'valor': valor, 'lado': lado, 'unidade': unidade}
    if sub: d['sub'] = sub
    if cor: d['cor'] = cor
    return molde.linha_diagnostico(d)


LINHAS_DIAG = (
    _ld('Meta contratual', F(FMT_N % '_meta'), F(FMT_N1 % 'DIVIDE ( _meta, 86.4 )') + ' L/s')
    + _ld('Média dos últimos 7 dias', F(FMT_N % '_w7'), F(FMT_N1 % 'DIVIDE ( _w7, 86.4 )') + ' L/s', sub='até ' + F('_ate'))
    + _ld('Média dos últimos 30 dias', F(FMT_N % '_w30'), F(FMT_N1 % 'DIVIDE ( _w30, 86.4 )') + ' L/s', sub='até ' + F('_ate'))
    + _ld('Desvio vs. meta contratual',
          F('IF ( _tem, ' + (SETA % '_dMeta') + ' & " " & ' + (FMT_P % '_dMeta') + ', ' + TRACO + ' )'),
          sub=F('_rot'), cor=F(COR_V % ('_tem', '_dMeta')), unidade=False)
    + _ld('Maior mês do ano', F(FMT_N % '_pico'), F(FMT_N1 % 'DIVIDE ( _pico, 86.4 )') + ' L/s', sub=F('_mPico'))
    + _ld('Menor mês do ano', F(FMT_N % '_vale'), F(FMT_N1 % 'DIVIDE ( _vale, 86.4 )') + ' L/s', sub=F('_mVale')))

FRASE = ("Em <b style='color:#fff'>" + F('_rot') + "</b>, o volume está <b style='color:" + F('_cor') + "'>"
         + F(FMT_PC % 'ABS ( _dMeta )') + F('IF ( _dMeta >= 0, " acima", " abaixo" )') + "</b> da meta contratual. "
         + "O blend ficou em <b style='color:" + F(cor_teto('_vB', '_tB')) + "'>" + F(pcn('_vB')) + "</b> (teto "
         + F(FMT_PC % '_tB') + ") e as perdas em <b style='color:" + F(cor_teto('_vP', '_tP')) + "'>" + F(pcn('_vP'))
         + "</b> (teto " + F(FMT_PC % '_tP') + ").")

m('HTML Vol Diagnóstico', 'Meta, médias de 7 e 30 dias, desvio do mês contra a meta e extremos do ano. Maior e menor mês só consideram meses com 25 dias ou mais.', """
VAR _m = [Vol Mês Idx]
VAR _rot = """ + rot('_m') + """
VAR _vol = [Vol do Mês]
VAR _meta = [Vol Meta]
VAR _w7 = [Vol Média 7d]
VAR _w30 = [Vol Média 30d]
VAR _ate = FORMAT ( [Vol Última Data], "dd/mm" )
VAR _tem = NOT ISBLANK ( _vol )
VAR _dMeta = DIVIDE ( _vol, _meta ) - 1
VAR _cor = """ + cor_piso('_vol', '_meta') + """
VAR _tB = [Vol Teto Blend]
VAR _vB = [Vol Blend do Mês]
VAR _tP = [Vol Teto Perdas]
VAR _vP = [Vol Perdas do Mês]
VAR _todos =
    FILTER (
        ADDCOLUMNS (
            ALL ( 'Meses Volumes' ),
            "@Rot", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + rot('_k') + """,
            "@V", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + media('Volume m³/d', do_mes('_k')) + """,
            "@D", VAR _k = 'Meses Volumes'[MesIdx] RETURN CALCULATE ( COUNTROWS ( 'Volumes BI' ), """ + do_mes('_k') + """ )
        ),
        [@D] >= """ + str(DIAS_CHEIO) + """ && INT ( ( 'Meses Volumes'[MesIdx] - 1 ) / 12 ) = INT ( ( _m - 1 ) / 12 )
    )
VAR _pico = MAXX ( _todos, [@V] )
VAR _vale = MINX ( _todos, [@V] )
VAR _mPico = MAXX ( TOPN ( 1, FILTER ( _todos, [@V] = _pico ), 'Meses Volumes'[MesIdx], DESC ), [@Rot] )
VAR _mVale = MAXX ( TOPN ( 1, FILTER ( _todos, [@V] = _vale ), 'Meses Volumes'[MesIdx], DESC ), [@Rot] )
VAR _linhas = """ + texto(LINHAS_DIAG) + """
VAR _html = """ + texto(molde.diagnostico({'contexto': 'mês ref. vs meta', 'frase': FRASE}, F('_linhas'))) + """
RETURN IF ( ISBLANK ( _m ) || ISBLANK ( _vol ), """ + SEMDADOS + """, _html )
""")

# ------------------------------------------------- blend e perdas, mês a mês
COLUNA = molde.coluna_mes({
    'x': F('FORMAT ( _cx - _bw / 2, "0" )'), 'y': F('FORMAT ( _y, "0" )'),
    'w': F('FORMAT ( _bw, "0" )'), 'h': F('FORMAT ( _h, "0" )'),
    'cx': F('FORMAT ( _cx, "0" )'), 'yr': F('FORMAT ( _y - 7, "0" )'),
    'cor': F('_cor'), 'op': F('IF ( _foco, "0.95", "0.5" )'), 'txt': F(FMT_PC % '_v'),
    'mes': F('[@Rot]'), 'cor_mes': F('IF ( _foco, "' + BRANCO + '", "' + SEC + '" )'),
    'peso': F('IF ( _foco, "700", "400" )')})

VAZIA = molde.coluna_vazia({
    'cx': F('FORMAT ( _cx, "0" )'), 'mes': F('[@Rot]'),
    'cor_mes': F('IF ( _foco, "' + BRANCO + '", "' + SEC + '" )'), 'peso': F('IF ( _foco, "700", "400" )')})


def mensal(nome, medida, titulo, coluna, teto_medida):
    m(medida, 'Colunas de %s mês a mês, até o mês de referência (no máximo 13), ponderadas pela vazão do dia. O mês de referência fica em destaque e o tracejado marca o teto.' % nome, """
VAR _m = [Vol Mês Idx]
VAR _teto = [""" + teto_medida + """]
VAR _tab =
    ADDCOLUMNS (
        TOPN ( 13, FILTER ( ALL ( 'Meses Volumes' ), 'Meses Volumes'[MesIdx] <= _m ), 'Meses Volumes'[MesIdx], DESC ),
        "@Rot", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + rot('_k') + """,
        "@V", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + pond(coluna, do_mes('_k')) + """
    )
VAR _n = COUNTROWS ( _tab )
VAR _topo = MAX ( MAXX ( _tab, [@V] ), _teto ) * 1.15
VAR _gw = DIVIDE ( """ + str(molde.LARG_SVG - 16) + """, _n )
VAR _bw = MIN ( _gw * 0.5, 54 )
VAR _ym = """ + str(molde.BASE_Y) + """ - DIVIDE ( _teto, _topo ) * """ + str(molde.ALTO_PLOT) + """
VAR _colunas =
    CONCATENATEX (
        _tab,
        VAR _k = 'Meses Volumes'[MesIdx]
        VAR _v = [@V]
        VAR _pos = COUNTROWS ( FILTER ( _tab, 'Meses Volumes'[MesIdx] < _k ) )
        VAR _cx = 8 + ( _pos + 0.5 ) * _gw
        VAR _h = MAX ( DIVIDE ( _v, _topo ) * """ + str(molde.ALTO_PLOT) + """, 1 )
        VAR _y = """ + str(molde.BASE_Y) + """ - _h
        VAR _foco = _k = _m
        VAR _cor = """ + cor_teto('_v', '_teto') + """
        RETURN IF ( ISBLANK ( _v ), """ + texto(VAZIA) + """, """ + texto(COLUNA) + """ ),
        "",
        'Meses Volumes'[MesIdx], ASC
    )
VAR _html = """ + texto(molde.painel_mensal({
        'titulo': titulo, 'contexto': 'até ' + F(rot('_m')) + ' &#183; ponderado pela vazão',
        'ym': F('FORMAT ( _ym, "0" )'), 'yt': F('FORMAT ( _ym - 5, "0" )'),
        'meta': 'teto ' + F(FMT_PC % '_teto')}, F('_colunas'))) + """
RETURN IF ( ISBLANK ( _m ) || _n = 0, """ + SEMDADOS + """, _html )
""")


mensal('Blend', 'HTML Vol Blend Mês', 'BLEND POR MÊS', 'Blend', 'Vol Teto Blend')
mensal('Perdas', 'HTML Vol Perdas Mês', 'PERDAS POR MÊS', 'Perdas', 'Vol Teto Perdas')
print('medidas totais:', len(MEDIDAS))

# --------------------------------------------------------------- escreve TMDL
TAB = '\t'
out = ["table 'Medidas Volumes'", TAB + 'lineageTag: 2d58c591-b413-4b63-948a-6661d2370c83', '']
for d in MEDIDAS:
    corpo = d['dax']
    out.append(TAB + '/// ' + d['doc'])
    if '\n' in corpo:
        out.append(TAB + "measure '" + d['nome'] + "' = ```")
        for l in corpo.split('\n'):
            out.append((TAB * 3 + l) if l.strip() else '')
        out.append(TAB * 3 + '```')
    else:
        out.append(TAB + "measure '" + d['nome'] + "' = " + corpo)
    if d['fmt']:
        out.append(TAB * 2 + 'formatString: ' + d['fmt'])
    out.append(TAB * 2 + 'displayFolder: ' + d['pasta'])
    out.append(TAB * 2 + 'lineageTag: ' + str(uuid.uuid5(uuid.NAMESPACE_DNS, 'aquapolo.vol.' + d['nome'])))
    out.append('')
out += [
    TAB + 'column Aux', TAB * 2 + 'dataType: string', TAB * 2 + 'isHidden',
    TAB * 2 + 'lineageTag: 83f4ec86-7ab9-4661-9ae3-d24350d1afa6',
    TAB * 2 + 'summarizeBy: none', TAB * 2 + 'isNameInferred', TAB * 2 + 'sourceColumn: [Aux]', '',
    TAB * 2 + 'annotation SummarizationSetBy = Automatic', '',
    TAB + "partition 'Medidas Volumes' = calculated", TAB * 2 + 'mode: import',
    TAB * 2 + 'source = ROW("Aux", BLANK())', '',
    TAB + 'annotation PBI_Id = MedidasVolumes', '',
]
destino = REPO / 'Dashboard - Aquapolo.SemanticModel' / 'definition' / 'tables' / 'Medidas Volumes.tmdl'
io.open(destino, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('ESCRITO:', len(MEDIDAS), 'medidas,', len(out), 'linhas')
