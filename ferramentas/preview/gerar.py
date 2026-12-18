# -*- coding: utf-8 -*-
"""Gera 'Medidas Volumes.tmdl' a partir do MESMO molde usado no preview.

Tudo sai da tabela 'Volumes BI' (planilha 'Dados BI - Copia.xlsx'): vazão dos clientes, Blend e Perdas.
As contas ficam em apoio.py (medidas 'Vol ...'); aqui só se desenha, no padrão da Visão Geral v2
(PADRAO.md): situação em letra (_s: 'd' dentro, 'a' atenção, 'f' fora, 'n' sem leitura), medidor,
variação com seta e palavra e a aba de cada indicador e de cada mês. Espelha prep.py.

    python gerar.py        # reescreve Medidas Volumes.tmdl
"""
import io, pathlib, uuid
import molde
import molde_v2 as M
import gerar_v2 as GV
from estilo import *
from apoio import MEDIDAS, media, pond, do_mes, META_VOL, TETO_BLEND, TETO_PERDAS
import indicadores_op as IX
from dados import DIAS_CHEIO

REPO = pathlib.Path(__file__).resolve().parents[2]
TABELA = 'Medidas Volumes'
TOL = IX.TOLERANCIA
IND = {i['k']: i for i in IX.VOLUMES}
NOME = {}                    # chave do visual (estilo.POS) -> nome da medida


def m(nome, doc, dax, chave=None, pasta='Página Volumes', fmt=None):
    MEDIDAS.append({'nome': nome, 'doc': doc, 'dax': dax.strip(), 'pasta': pasta, 'fmt': fmt})
    if chave:
        NOME[chave] = nome


def F(expr):
    """Um valor que, no DAX, vem de uma expressão."""
    return '" & ' + expr + ' & "'


def texto(html):
    """Fecha o HTML montado pelo molde como um literal DAX."""
    return '"' + html + '"'


def lit(txt):
    return '"' + txt + '"'


def rot(k):
    return 'FORMAT ( DATE ( INT ( ( %s - 1 ) / 12 ), MOD ( %s - 1, 12 ) + 1, 1 ), "mmm/yy", "pt-BR" )' % (k, k)


def fmt(x, f):
    """Número para a tela: sempre em pt-BR, seja qual for o idioma do relatório."""
    return 'FORMAT ( %s, "%s", "pt-BR" )' % (x, f)


def fx(x):
    """Medida de CSS ou de SVG: uma casa e ponto decimal."""
    return 'FORMAT ( %s, "0.0", "en-US" )' % x


TRACO = '"&#8212;"'
SEMDADOS = texto(molde.sem_dados())
N = lambda x: fmt(x, '#,##0')
N1 = lambda x: fmt(x, '#,##0.0')
PC = lambda x: fmt(x, '0.0%')


def pcn(x):
    """Percentual com uma casa; sem leitura vira travessão."""
    return 'IF ( ISBLANK ( %s ), %s, %s )' % (x, TRACO, PC(x))


def da_meta(v, ref):
    """O valor sobre a meta, em % inteiro."""
    return 'IF ( ISBLANK ( %s ), %s, %s & " da meta" )' % (v, TRACO, fmt('DIVIDE ( %s, %s )' % (v, ref), '0%'))


# ---------------------------------------------------------------- situação
def sit_piso(v, ref):
    """Mesma regra de IX.cor_de para 'maior': dentro no piso, atenção até TOL abaixo."""
    return ('IF ( ISBLANK ( %s ), "n", IF ( %s >= %s, "d", IF ( %s >= %s * %s, "a", "f" ) ) )'
            % (v, v, ref, v, ref, 1 - TOL))


def sit_teto(v, ref):
    """Mesma regra de IX.cor_de para 'menor': dentro até o teto, atenção até TOL acima."""
    return ('IF ( ISBLANK ( %s ), "n", IF ( %s <= %s, "d", IF ( %s <= %s * %s, "a", "f" ) ) )'
            % (v, v, ref, v, ref, 1 + TOL))


def cor_sit(s, calmo=SEC, dentro=DENTRO):
    """A cor da situação. `dentro`: a cor de quem está na meta (TEXTO onde o padrão é não colorir)."""
    return 'SWITCH ( %s, "f", "%s", "a", "%s", "d", "%s", "%s" )' % (s, FORA, ATENCAO, dentro, calmo)


def txt_sit(s, fora=IX.SITUACAO[2]):
    return ('SWITCH ( %s, "d", "%s", "a", "%s", "f", "%s", "%s" )'
            % (s, IX.SITUACAO[0], IX.SITUACAO[1], fora, IX.SITUACAO[3]))


def marca(s):
    return 'SWITCH ( %s, "d", %s, "a", %s, "f", %s, %s )' % ((s,) + tuple(lit(M.MARCA[k]) for k in 'dafs'))


def borda_sit(s):
    return 'IF ( %s = "a" || %s = "f", %s, "%s" )' % (s, s, cor_sit(s), LINHA)


def fundo_sit(s, calmo=PAINEL):
    return 'SWITCH ( %s, "f", "%s", "a", "%s", "%s" )' % (s, molde.TINTA_SIT['f'], molde.TINTA_SIT['a'], calmo)


ABAIXO = 'Abaixo da meta'            # como a página chama o volume fora da meta


# ---------------------------------------------------------------- variação
def vars_variacao(n, pct, sentido, forma):
    """Seta, número e palavra da variação sobre o mês anterior. Pede _dl<n> (fração, ou pontos
    quando é p.p.) e _te<n> (há mês anterior). A seta e a palavra seguem o número arredondado na
    casa que aparece. Espelha gerar_v2.vars_variacao e prep.variacao."""
    dr = '_dr%d' % n
    fvar = fmt(dr, '+0.0%;-0.0%;0.0%') if pct else fmt(dr, '+0.0;-0.0;0.0') + ' & " p.p."'
    parado = 'NOT _te%d || %s = 0' % (n, dr)
    boa = (dr + ' < 0') if sentido == 'menor' else (dr + ' > 0')
    palavra = '""' if sentido is None else 'IF ( %s, "", IF ( %s, "melhorou", "piorou" ) )' % (parado, boa)
    t = {'seta': F('IF ( %s, "M3 8h10", IF ( %s > 0, "%s", "%s" ) )' % (parado, dr, M.SETA['+'], M.SETA['-'])),
         'var': F('IF ( _te%d, %s, %s )' % (n, fvar, TRACO)), 'rot': F(palavra)}
    return ['VAR %s = ROUND ( _dl%d, %d )' % (dr, n, 3 if pct else 1),
            'VAR _vr%d = %s' % (n, texto(M.variacao(t, forma)))]


def bloco(linhas, recuo=0):
    return ('\n' + ' ' * recuo).join(linhas)


# ------------------------------------------------------- cabeçalho: período em uso
m('HTML Vol Período', 'Caixa do cabeçalho da página Volumes: o mês em uso (do primeiro dia do mês até a última leitura dele) e o rótulo do seletor de mês. Ao passar o mouse, as datas com o ano, os dias com leitura, se o mês veio do seletor ou é o último mês completo e a data da última leitura de vazão da planilha.', """
VAR _m = [Vol Mês Idx]
VAR _escolhido = ISCROSSFILTERED ( 'Meses Volumes' )
VAR _ini = DATE ( INT ( ( _m - 1 ) / 12 ), MOD ( _m - 1, 12 ) + 1, 1 )
VAR _fim = [Vol Última Data]
VAR _dias = [Vol Dias do Mês]
VAR _rot = """ + rot('_m') + """
VAR _tem = NOT ISBLANK ( _m ) && NOT ISBLANK ( _fim )
VAR _valor = IF ( _tem, """ + fmt('_ini', 'dd/mm') + """ & " a " & """ + fmt('_fim', 'dd/mm') + """, """ + TRACO + """ )
VAR _completo = IF ( _tem, """ + fmt('_ini', 'dd/mm/yyyy') + """ & " a " & """ + fmt('_fim', 'dd/mm/yyyy') + """ & " &#183; " & _dias & " dias com leitura", "Sem dados" )
VAR _ult = CALCULATE ( MAX ( 'Volumes BI'[Data] ), ALL ( 'Volumes BI' ) )
VAR _nota = IF ( _escolhido, "Mês escolhido no seletor.", "Sem escolha no seletor: vale o último mês completo." ) & IF ( _tem && _dias < """ + str(DIAS_CHEIO) + """, " Mês parcial.", "" ) & IF ( ISBLANK ( _ult ), "", "<br>Última leitura de vazão na planilha: " & """ + fmt('_ult', 'dd/mm/yyyy') + """ & "." )
RETURN
    """ + texto(molde.periodo({
        'rotulo': 'Período exibido' + F('IF ( _tem, " &#183; " & _rot, "" )'), 'valor': F('_valor'),
        'completo': F('_completo'), 'nota': F('_nota')})) + """
""", 'periodo')

# -------------------------------------------------------------- cartão da meta
m('HTML Vol Cartão Meta', 'Meta contratual de volume dos clientes, em m³/d e em L/s.', """
VAR _meta = [Vol Meta]
VAR _html = """ + texto(molde.card_meta({
    'meta': F(N('_meta')), 'meta_ls': F(N1('DIVIDE ( _meta, 86.4 )'))})) + """
RETURN _html
""", 'meta')

# --------------------------------------------------------------- cartão volume
m('HTML Vol Cartão Volume', 'Volume do mês de referência, vazão equivalente e variação contra o mês anterior (seta, número e melhorou ou piorou: no volume, subir é melhorar).', """
VAR _m = [Vol Mês Idx]
VAR _vol = [Vol do Mês]
VAR _ls = [Vol Vazão do Mês]
VAR _ant = [Vol Mês Anterior]
VAR _rot = """ + rot('_m') + """
VAR _rotAnt = """ + rot('_m - 1') + """
VAR _te1 = NOT ISBLANK ( _ant ) && _ant <> 0
VAR _dl1 = DIVIDE ( _vol - _ant, _ant )
""" + bloco(vars_variacao(1, True, 'maior', 'heroi')) + """
VAR _html = """ + texto(molde.card_volume({
    'rot': F('_rot'), 'rot_ant': F('_rotAnt'), 'vol': F(N('_vol')), 'ls': F(N1('_ls')),
    'variacao': F('IF ( _te1, _vr1, ' + lit(molde.SEM_ANT_CARTAO) + ' )'),
    'ant': F('IF ( _te1, "volume anterior " & ' + N('_ant') + ' & " m&#179;/d", "&nbsp;" )')})) + """
RETURN IF ( ISBLANK ( _m ) || ISBLANK ( _vol ), """ + SEMDADOS + """, _html )
""", 'volume')

# -------------------------------------------------------------- cartão situação
W_SIT = 160
m('HTML Vol Cartão Situação', 'Situação do volume do mês contra a meta contratual: dentro da meta no piso, atenção até 10% abaixo, abaixo da meta além disso. Traz o percentual da meta e o medidor (faixa verde = meta, ponteiro = valor).', """
VAR _m = [Vol Mês Idx]
VAR _v1 = [Vol do Mês]
VAR _rf1 = [Vol Meta]
VAR _dias = [Vol Dias do Mês]
VAR _s1 = """ + sit_piso('_v1', '_rf1') + """
VAR _cr1 = """ + cor_sit('_s1') + """
""" + bloco(GV.vars_medidor(IND['clientes'], 1, W_SIT)) + """
VAR _html = """ + texto(molde.card_situacao({
    'borda': F(borda_sit('_s1')), 'fundo': F(fundo_sit('_s1')), 'cor': F('_cr1'), 'marca': F(marca('_s1')),
    'texto': F(txt_sit('_s1', ABAIXO)), 'meta': 'Meta &#8805; ' + F(N('_rf1')) + ' m&#179;/d',
    'parcial': F('IF ( _dias < %d, "<br>Mês parcial: " & _dias & " dias com leitura", "" )' % DIAS_CHEIO),
    'pct': F(da_meta('_v1', '_rf1')), 'medidor': F('_md1')})) + """
RETURN IF ( ISBLANK ( _m ) || ISBLANK ( _v1 ), """ + SEMDADOS + """, _html )
""", 'situacao')

# ------------------------------------------------------------ resumo do mês
# (chave do indicador, medida do valor, do mês anterior e da meta, variação em %, texto da meta, unidade ao lado do valor)
RESUMO = [
    ('clientes', 'Vol do Mês', 'Vol Mês Anterior', 'Vol Meta', True),
    ('blend', 'Vol Blend do Mês', 'Vol Blend Mês Anterior', 'Vol Teto Blend', False),
    ('perdas', 'Vol Perdas do Mês', 'Vol Perdas Mês Anterior', 'Vol Teto Perdas', False),
]


def vars_resumo(n, k, valor, anterior, meta, pct):
    """Os VAR de um indicador do resumo e a linha dele (_h<n>). Espelha prep.linha_resumo."""
    ind = IND[k]
    v, a, rf, s = '_v%d' % n, '_an%d' % n, '_rf%d' % n, '_s%d' % n
    L = ['VAR %s = [%s]' % (v, valor), 'VAR %s = [%s]' % (a, anterior), 'VAR %s = [%s]' % (rf, meta),
         'VAR %s = %s' % (s, sit_piso(v, rf) if pct else sit_teto(v, rf)),
         'VAR _cr%d = %s' % (n, cor_sit(s)),
         'VAR _si%d = %s' % (n, txt_sit(s, ABAIXO if pct else IX.SITUACAO[2])),
         # volume: há mês anterior se ele tem volume; Blend e Perdas: se os dois meses têm leitura
         'VAR _te%d = %s' % (n, ('NOT ISBLANK ( %s ) && %s <> 0' % (a, a)) if pct
                             else ('NOT ISBLANK ( %s ) && NOT ISBLANK ( %s )' % (a, v))),
         'VAR _dl%d = %s' % (n, ('DIVIDE ( %s - %s, %s )' % (v, a, a)) if pct else ('( %s - %s ) * 100' % (v, a)))]
    L += GV.vars_medidor(ind, n, W_MED) + vars_variacao(n, pct, IX.sentido(ind), 'linha')
    num = N if pct else PC
    val = lambda x: 'IF ( ISBLANK ( %s ), %s, %s )' % (x, TRACO, num(x))
    onde = 'left:12px;margin:3px 0;' + ('top:100%' if n == 1 else 'bottom:100%')      # só a primeira linha tem espaço embaixo
    meta_txt = ('&#8805; ' if pct else '&#8804; ') + F(num(rf))
    dica = M.dica({'nome': ind['nome'], 'unidade': 'm&#179;/d' if pct else '', 'meta': meta_txt, 'cor': F('_cr%d' % n),
                   'situacao': F('_si%d' % n), 'periodo': F('_rot'),
                   'pct': F('IF ( ISBLANK ( %s ), %s, %s )' % (v, TRACO, fmt('DIVIDE ( %s, %s )' % (v, rf), '0%'))),
                   'valor': F(val(v)), 'ant': F(val(a)), 'ant_periodo': F('_rotAnt')}, onde)
    L.append('VAR _h%d = %s' % (n, texto(molde.linha_resumo({
        'borda': F('IF ( %s = "a" || %s = "f", _cr%d, "transparent" )' % (s, s, n)), 'fundo': F(fundo_sit(s, 'transparent')),
        'marca': F(marca(s)), 'nome': ind['nome'], 'meta': ('Meta ' if pct else 'Teto ') + meta_txt + (' m&#179;/d' if pct else ''),
        'valor': F(val(v)), 'unidade': ' m&#179;/d' if pct else '', 'cor_valor': F(cor_sit(s, TEXTO, TEXTO)),
        'pct': F(da_meta(v, rf)), 'cor_pct': F(cor_sit(s, SEC, CLARO)), 'medidor': F('_md%d' % n),
        'variacao': F('IF ( _te%d, _vr%d, %s )' % (n, n, lit(molde.SEM_ANT_LINHA))), 'dica': dica}))))
    return L


LINHAS_RES = []
for n, cfg in enumerate(RESUMO, start=1):
    LINHAS_RES += vars_resumo(n, *cfg)

m('HTML Vol Resumo', 'Os três indicadores do mês de referência (volume dos clientes, Blend e Perdas), cada um contra a sua meta: marca de situação, valor, percentual da meta, medidor (faixa verde = meta, ponteiro = valor) e variação sobre o mês anterior. Ao passar o mouse, abre a aba com o mês, o mês anterior e a meta.', """
VAR _m = [Vol Mês Idx]
VAR _rot = """ + rot('_m') + """
VAR _rotAnt = """ + rot('_m - 1') + """
""" + bloco(LINHAS_RES) + """
VAR _html = """ + texto(molde.resumo({'rot': F('_rot')}, F(' & '.join('_h%d' % n for n in range(1, len(RESUMO) + 1))))) + """
RETURN IF ( ISBLANK ( _m ) || ISBLANK ( _v1 ), """ + SEMDADOS + """, _html )
""", 'resumo')

# ------------------------------------------------------------ histórico mensal
TE_PP = 'NOT ISBLANK ( %s ) && NOT ISBLANK ( %s )'
VAR_PP = 'IF ( ' + TE_PP + ', ' + fmt('ROUND ( ( %s - %s ) * 100, 1 )', '+0.0;-0.0;0.0') + ' & " p.p.", ' + TRACO + ' )'


def var_pp(v, a):
    return VAR_PP % (v, a, v, a)


ABA_HIST = molde.aba(
    {'titulo': F('[@Rot]'), 'sub': F('FORMAT ( [@D] + 0, "0" )') + ' dias com leitura'
     + F('IF ( [@D] < %d, " &#183; mês parcial", "" )' % DIAS_CHEIO),
     'cor': F('_cr'), 'situacao': F(txt_sit('_s', ABAIXO))},
    'left:12px;margin:3px 0;' + F('IF ( _pos < %d, "top:100%%", "bottom:100%%" )' % ABRE_ABAIXO),
    molde.celula('Volume', F(N('_v')) + ' m&#179;/d', F(da_meta('_v', '_meta')))
    + molde.celula('Vazão', F(N1('[@LS]')) + ' L/s')
    + molde.celula('Em ' + F(rot('_k - 1')), F('IF ( _te0, ' + N('[@A]') + ' & " m&#179;/d", ' + TRACO + ' )'),
                   F('IF ( _te0, ' + fmt('_dr0', '+0.0%;-0.0%;0.0%') + ', ' + TRACO + ' )'))
    + molde.celula('Blend', F(pcn('[@B]')), F(da_meta('[@B]', '_tB')))
    + molde.celula('Perdas', F(pcn('[@P]')), F(da_meta('[@P]', '_tP'))))

LINHA_HIST = molde.linha_historico({
    'borda': F('IF ( _foco, "' + AZUL + '", "transparent" )'),
    'fundo': F('IF ( _foco, "' + molde.TINTA_FOCO + '", "transparent" )'),
    'marca': F(marca('_s')), 'rot': F('[@Rot]'), 'cor_rot': F('IF ( _foco, "' + TEXTO + '", "' + CLARO + '" )'),
    'peso': F('IF ( _foco, "700", "400" )'), 'larg': F('FORMAT ( _larg, "0", "en-US" )'),
    'vol': F(N('_v')), 'ls': F(N1('[@LS]')),
    'blend': F(pcn('[@B]')), 'cor_blend': F(cor_sit(sit_teto('[@B]', '_tB'), SEC, TEXTO)),
    'perdas': F(pcn('[@P]')), 'cor_perdas': F(cor_sit(sit_teto('[@P]', '_tP'), SEC, TEXTO)),
    'dias': F('IF ( [@D] < %d, %s, FORMAT ( [@D] + 0, "0" ) )' % (DIAS_CHEIO, texto(molde.parcial(F('FORMAT ( [@D] + 0, "0" )'))))),
    'variacao': F('IF ( _te0, _vr0, ' + lit(molde.SEM_VAR) + ' )'), 'dica': F('_dc')})

m('HTML Vol Histórico', 'Os meses da planilha até o mês de referência (no máximo 13), um por linha: situação do volume, volume, vazão, Blend, Perdas, dias com leitura e variação sobre o mês anterior. A barra é escalada a partir de 94% do menor valor, não do zero, para as diferenças ficarem legíveis. Média, mínimo e máximo do rodapé só contam meses com 25 dias ou mais. Ao passar o mouse num mês, abre a aba com o detalhe dele.', """
VAR _m = [Vol Mês Idx]
VAR _meta = [Vol Meta]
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
        VAR _k = 'Meses Volumes'[MesIdx]
        VAR _v = [@V]
        VAR _te0 = NOT ISBLANK ( [@A] ) && [@A] <> 0 && NOT ISBLANK ( _v )
        VAR _dl0 = DIVIDE ( _v - [@A], [@A] )
        """ + bloco(vars_variacao(0, True, None, 'linha'), 8) + """
        VAR _larg = 55 + DIVIDE ( _v - _piso, _faixa ) * 45
        VAR _foco = _k = _m
        VAR _pos = COUNTROWS ( FILTER ( _hist, 'Meses Volumes'[MesIdx] < _k ) )
        VAR _s = """ + sit_piso('_v', '_meta') + """
        VAR _cr = """ + cor_sit('_s') + """
        VAR _dc = """ + texto(ABA_HIST) + """
        RETURN """ + texto(LINHA_HIST) + """,
        "",
        'Meses Volumes'[MesIdx], ASC
    )
VAR _html = """ + texto(molde.historico({
    'contexto': F('COUNTROWS ( _hist ) & IF ( COUNTROWS ( _hist ) = 1, " mês", " meses" )') + ' até ' + F(rot('_m')),
    'media': F(N('_media')), 'media_ls': F(N1('DIVIDE ( _media, 86.4 )')),
    'min': F(N('_min')), 'min_mes': F('_mMin'),
    'max': F(N('_max')), 'max_mes': F('_mMax')}, F('_linhas'))) + """
RETURN IF ( ISBLANK ( _m ) || COUNTROWS ( _hist ) = 0, """ + SEMDADOS + """, _html )
""", 'historico')

# ----------------------------------------------------------------- diagnóstico
def _ld(rotulo_, valor, lado='', sub=None, cor=None, unidade=True):
    d = {'rotulo': rotulo_, 'valor': valor, 'lado': lado, 'unidade': unidade}
    if sub: d['sub'] = sub
    if cor: d['cor'] = cor
    return molde.linha_diagnostico(d)


LINHAS_DIAG = (
    _ld('Meta contratual', F(N('_meta')), F(N1('DIVIDE ( _meta, 86.4 )')) + ' L/s')
    + _ld('Média dos últimos 7 dias', F(N('_w7')), F(N1('DIVIDE ( _w7, 86.4 )')) + ' L/s', sub='até ' + F('_ate'))
    + _ld('Média dos últimos 30 dias', F(N('_w30')), F(N1('DIVIDE ( _w30, 86.4 )')) + ' L/s', sub='até ' + F('_ate'))
    + _ld('Desvio contra a meta contratual',
          F('IF ( _tem, ' + fmt('_dMeta', '+0.0%;-0.0%') + ', ' + TRACO + ' )'),
          F('IF ( _tem, IF ( _dMeta >= 0, "acima da meta", "abaixo da meta" ), "" )'),
          sub=F('_rot'), cor=F('_cor'), unidade=False)
    + _ld('Maior mês do ano', F(N('_pico')), F(N1('DIVIDE ( _pico, 86.4 )')) + ' L/s', sub=F('_mPico'))
    + _ld('Menor mês do ano', F(N('_vale')), F(N1('DIVIDE ( _vale, 86.4 )')) + ' L/s', sub=F('_mVale')))

FRASE = ('Em ' + molde.forte(F('_rot')) + ', o volume está '
         + molde.forte(F(PC('ABS ( _dMeta )')) + F('IF ( _dMeta >= 0, " acima", " abaixo" )'), F('_cor'))
         + ' da meta contratual. O Blend ficou em ' + molde.forte(F(pcn('_vB')), F(cor_sit(sit_teto('_vB', '_tB'))))
         + ' (teto ' + F(PC('_tB')) + ') e as Perdas em ' + molde.forte(F(pcn('_vP')), F(cor_sit(sit_teto('_vP', '_tP'))))
         + ' (teto ' + F(PC('_tP')) + ').')

m('HTML Vol Diagnóstico', 'Meta, médias de 7 e 30 dias, desvio do mês contra a meta e extremos do ano, com a frase que resume o mês. Maior e menor mês só consideram meses com 25 dias ou mais.', """
VAR _m = [Vol Mês Idx]
VAR _rot = """ + rot('_m') + """
VAR _vol = [Vol do Mês]
VAR _meta = [Vol Meta]
VAR _w7 = [Vol Média 7d]
VAR _w30 = [Vol Média 30d]
VAR _ate = """ + fmt('[Vol Última Data]', 'dd/mm') + """
VAR _tem = NOT ISBLANK ( _vol )
VAR _dMeta = DIVIDE ( _vol, _meta ) - 1
VAR _cor = """ + cor_sit(sit_piso('_vol', '_meta')) + """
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
VAR _html = """ + texto(molde.diagnostico({'contexto': F('_rot') + ' contra a meta', 'frase': FRASE}, F('_linhas'))) + """
RETURN IF ( ISBLANK ( _m ) || ISBLANK ( _vol ), """ + SEMDADOS + """, _html )
""", 'diagnostico')

# ------------------------------------------------- Blend e Perdas, mês a mês
def mensal(chave, nome, medida, coluna, teto_medida):
    foco_cor = F('IF ( _foco, "' + TEXTO + '", "' + SEC + '" )')
    foco_peso = F('IF ( _foco, "700", "400" )')
    aba = molde.aba(
        {'titulo': nome + ' &#183; ' + F('[@Rot]'), 'sub': '', 'cor': F('_cr'), 'situacao': F(txt_sit('_s'))},
        'top:4px;' + F('IF ( _pos * 2 < _n, "left:100%;margin-left:4px", "right:100%;margin-right:4px" )'),
        molde.celula('Média do mês', F(pcn('_v')), F(da_meta('_v', '_teto')))
        + molde.celula('Em ' + F(rot('_k - 1')), F(pcn('_a')), F(var_pp('_v', '_a'))))
    cheia = molde.coluna_mes({
        'txt': F(PC('_v')), 'cor_txt': F('IF ( _s = "a" || _s = "f", _cr, IF ( _foco, "' + TEXTO + '", "' + CLARO + '" ) )'),
        'h': F(fx('_h')), 'cor': F('_cr'), 'op': F('IF ( _foco, "1", "0.45" )'),
        'mes': F('[@Rot]'), 'cor_mes': foco_cor, 'peso': foco_peso, 'dica': F('_dc')})
    vazia = molde.coluna_vazia({'mes': F('[@Rot]'), 'cor_mes': foco_cor, 'peso': foco_peso, 'dica': F('_dc')})
    m(medida, 'Colunas de %s mês a mês, até o mês de referência (no máximo 13), ponderadas pela vazão do dia. A cor é a da situação, o mês de referência fica em destaque e o tracejado marca o teto. Ao passar o mouse num mês, abre a aba com a média, o percentual do teto e o mês anterior.' % nome, """
VAR _m = [Vol Mês Idx]
VAR _teto = [""" + teto_medida + """]
VAR _tab =
    ADDCOLUMNS (
        TOPN ( 13, FILTER ( ALL ( 'Meses Volumes' ), 'Meses Volumes'[MesIdx] <= _m ), 'Meses Volumes'[MesIdx], DESC ),
        "@Rot", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + rot('_k') + """,
        "@V", VAR _k = 'Meses Volumes'[MesIdx] RETURN """ + pond(coluna, do_mes('_k')) + """,
        "@A", VAR _k = 'Meses Volumes'[MesIdx] - 1 RETURN """ + pond(coluna, do_mes('_k')) + """
    )
VAR _n = COUNTROWS ( _tab )
VAR _topo = MAX ( MAXX ( _tab, [@V] ), _teto ) * 1.15
VAR _yt = """ + str(molde.BASE_TETO) + """ + DIVIDE ( _teto, _topo ) * """ + str(ALTO_PLOT) + """
VAR _colunas =
    CONCATENATEX (
        _tab,
        VAR _k = 'Meses Volumes'[MesIdx]
        VAR _v = [@V]
        VAR _a = [@A]
        VAR _pos = COUNTROWS ( FILTER ( _tab, 'Meses Volumes'[MesIdx] < _k ) )
        VAR _h = MAX ( DIVIDE ( _v, _topo ) * """ + str(ALTO_PLOT) + """, 1 )
        VAR _foco = _k = _m
        VAR _s = """ + sit_teto('_v', '_teto') + """
        VAR _cr = """ + cor_sit('_s') + """
        VAR _dc = """ + texto(aba) + """
        RETURN IF ( ISBLANK ( _v ), """ + texto(vazia) + """, """ + texto(cheia) + """ ),
        "",
        'Meses Volumes'[MesIdx], ASC
    )
VAR _html = """ + texto(molde.painel_mensal({
        'titulo': nome + ' por mês', 'contexto': 'até ' + F(rot('_m')) + ' &#183; ponderado pela vazão',
        'teto': F(PC('_teto')), 'yt': F(fx('_yt'))}, F('_colunas'))) + """
RETURN IF ( ISBLANK ( _m ) || _n = 0, """ + SEMDADOS + """, _html )
""", chave)


mensal('blend', 'Blend', 'HTML Vol Blend Mês', 'Blend', 'Vol Teto Blend')
mensal('perdas', 'Perdas', 'HTML Vol Perdas Mês', 'Perdas', 'Vol Teto Perdas')

# ----------------------------------------------------------- faixa de situação
def contador(forma, var, rotulo, cor):
    """Um contador da faixa, como na Visão Geral v2: apagado quando a contagem é zero."""
    apag = forma == 's'
    zero = '%s = 0' % var
    cn = cor if forma in 'af' else (SEC if apag else TEXTO)
    return M.contador(F('IF ( %s, %s, %s )' % (zero, lit(M.marca_cont(forma, TRAC)), lit(M.marca_cont(forma, cor)))),
                      {'n': F(var), 'cor_n': F('IF ( %s, "%s", "%s" )' % (zero, TRAC, cn)), 'rotulo': rotulo,
                       'cor_r': F('IF ( %s, "%s", "%s" )' % (zero, SEC, SEC if apag else TEXTO)),
                       'peso': '700' if forma == 'f' else '600'})


m('HTML Vol Faixa', 'Faixa de situação da página Volumes, ao lado do estado dos dados: quantos dos três indicadores do mês de referência (volume dos clientes, Blend e Perdas) estão fora da meta, em atenção (até 10% fora), dentro da meta e sem leitura.', """
VAR _m = [Vol Mês Idx]
VAR _rot = """ + rot('_m') + """
VAR _s1 = """ + sit_piso('[Vol do Mês]', '[Vol Meta]') + """
VAR _s2 = """ + sit_teto('[Vol Blend do Mês]', '[Vol Teto Blend]') + """
VAR _s3 = """ + sit_teto('[Vol Perdas do Mês]', '[Vol Teto Perdas]') + """
VAR _nf = """ + GV.soma(3, 'f') + """
VAR _na = """ + GV.soma(3, 'a') + """
VAR _nd = """ + GV.soma(3, 'd') + """
VAR _ns = """ + GV.soma(3, 'n') + """
RETURN
    """ + texto(molde.faixa({'rot': F('IF ( ISBLANK ( _m ), ' + TRACO + ', _rot )'), 'total': str(len(RESUMO))},
                            contador('f', '_nf', 'fora da meta', FORA) + contador('a', '_na', 'em atenção', ATENCAO)
                            + contador('d', '_nd', 'dentro da meta', DENTRO) + contador('s', '_ns', 'sem leitura', SEC))) + """
""", 'faixa')

m('HTML Vol Legenda', 'Legenda da página Volumes: as marcas de situação, o medidor, o tracejado do teto, a variação e o lembrete da aba que abre ao passar o mouse.',
  'VAR _html = ' + texto(molde.legenda()) + '\nRETURN _html', 'legenda')
print('medidas totais:', len(MEDIDAS))


# --------------------------------------------------------------- escreve TMDL
def tmdl():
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
    return '\n'.join(out)


if __name__ == '__main__':
    destino = REPO / 'Dashboard - Aquapolo.SemanticModel' / 'definition' / 'tables' / (TABELA + '.tmdl')
    io.open(destino, 'w', encoding='utf-8', newline='\n').write(tmdl())
    print('ESCRITO:', destino.name, '|', len(MEDIDAS), 'medidas')
