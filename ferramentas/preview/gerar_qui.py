# -*- coding: utf-8 -*-
"""Gera 'Medidas Químicos.tmdl': as medidas da página Indicadores Químicos.

A página lê só a planilha 'Dados BI - Copia.xlsx', pela tabela 'Dados BI'. Saem dois
grupos de medidas, todas com o prefixo 'Qui' (nome de medida é único no modelo):

  'Qui ...'       as contas: mês exibido, consumo total, consumo e autonomia de cada químico
  'HTML Qui ...'  o HTML de cada visual da página (uma medida por visual), com as peças
                  de molde_v2.py: medidor, variação, marcas de situação e aba de detalhe

    python gerar_qui.py                  # reescreve Medidas Químicos.tmdl
    python gerar_qui.py teste <pasta>    # grava em <pasta> uma cópia para testar no motor do
                                         # Power BI já aberto, sem reabrir o .pbip (ver LEIAME.md)

Os químicos, as colunas da planilha e a autonomia alvo NÃO ficam aqui: ficam na tabela
'Químicos' do modelo (Químicos.tmdl, comentário EDITAR AQUI). A meta do consumo total é a
do indicador 'quimicos' de indicadores_op.py, a mesma da Visão Geral.
"""
import io, json, pathlib, re, sys, uuid
import molde_v2 as M
import indicadores_op as IX
import gerar_op as G
import gerar_v2 as GV
from estilo_v2 import *

F, texto, TRACO, fx, lit, q, sub = G.F, G.texto, G.TRACO, GV.fx, GV.lit, M.q, M.sub
REPO = pathlib.Path(__file__).resolve().parents[2]
TABELAS = REPO / 'Dashboard - Aquapolo.SemanticModel' / 'definition' / 'tables'
TABELA = 'Medidas Químicos'
DESTINO = TABELAS / (TABELA + '.tmdl')

T = "'Dados BI'"
TQ = "'Químicos'"        # os químicos, as colunas da planilha e a autonomia alvo
TM = "'Meses'"           # o seletor Mês
QUIM = next(i for i in IX.CONSUMO if i['k'] == 'quimicos')      # o indicador Químicos da Visão Geral
TOTAL, PESO = QUIM['coluna'], IX.PESO
META_TOTAL = QUIM['meta_max']
FATOR_PICO = 50          # leitura do dia acima de FATOR_PICO vezes a mediana do químico é erro de planilha
MAIS, MENOS = repr(1 + IX.TOLERANCIA), repr(1 - IX.TOLERANCIA)
PONTO = ' &#183; '

# ---- os visuais da página: (x, y, largura, altura, z). Moldura em PADRAO.md ----
H_CART = 196
Y_BLOCO = Y_COL + H_CART + 12                  # 300
H_BLOCO_Q = Y_SIT - 8 - Y_BLOCO                # 652: até o fim da área de conteúdo (y = 952)
W_BLOCO_Q = (LARG - 12) // 2                   # 938
X_FILTROS = 1233                               # começo da área dos filtros, no cabeçalho
SELETOR = (X_PER, 28, W_PER, 48)               # a lista suspensa Mês (nativa), centrada no cabeçalho
POS = {
    'legenda':   (MARG, Y_LEG, LARG, H_LEG, 0),
    'cartoes':   (MARG, Y_COL, LARG, H_CART, 1),
    'consumo':   (MARG, Y_BLOCO, W_BLOCO_Q, H_BLOCO_Q, 2),
    'autonomia': (MARG + W_BLOCO_Q + 12, Y_BLOCO, W_BLOCO_Q, H_BLOCO_Q, 3),
    'resumo':    (MARG + W_DADOS + 12, Y_SIT, LARG - W_DADOS - 12, H_SIT, 6),
    'periodo':   (X_FILTROS, 0, LARG_PAG - MARG - X_FILTROS, H_CAB, 1100),
}
POS_DADOS = (MARG, Y_SIT, LARG, H_SIT, 1000)   # o estado dos dados: a medida [HTML v2 Dados], que já existe


# ------------------------------------------------------------------ apoio
FMT = {0: '#,##0', 1: '#,##0.0', 2: '#,##0.00', 3: '#,##0.000'}


def nbr(expr, dec, depois=''):
    """Número para a tela, em pt-BR, ou travessão quando não há valor."""
    return 'IF ( ISBLANK ( %s ), %s, FORMAT ( %s, "%s", "pt-BR" )%s )' % (expr, TRACO, expr, FMT[dec], depois)


def marca(s):
    """A marca da situação (círculo, triângulo, losango ou anel) para a letra em `s`."""
    return 'SWITCH ( %s, "d", %s, "a", %s, "f", %s, %s )' % ((s,) + tuple(lit(M.MARCA_TV[k]) for k in 'dafs'))


def vars_situacao(n, tipo, palavras):
    """A situação em letra (_s), cor (_cr) e palavras (_si), a partir de _v e _rf.
    tipo 'menor': dentro até a meta. tipo 'acima': dentro só acima do alvo (autonomia)."""
    regra = ('_v{n} <= _rf{n}, "d", _v{n} <= _rf{n} * {mais}, "a"' if tipo == 'menor'
             else '_v{n} > _rf{n}, "d", _v{n} >= _rf{n} * {menos}, "a"').format(n=n, mais=MAIS, menos=MENOS)
    return ['VAR _s{n} = SWITCH ( TRUE (), ISBLANK ( _v{n} ), "n", ISBLANK ( _rf{n} ), "s", {r}, "f" )'.format(n=n, r=regra),
            'VAR _cr{n} = SWITCH ( _s{n}, "f", "{f}", "a", "{a}", "d", "{d}", "{s}" )'.format(n=n, f=FORA, a=ATENCAO, d=DENTRO, s=SEC),
            'VAR _si{n} = SWITCH ( _s{n}, "d", "{0}", "a", "{1}", "f", "{2}", "n", "Sem leitura", "Sem meta" )'.format(*palavras, n=n)]


SIT_META = ('Dentro da meta', 'Atenção', 'Fora da meta')
SIT_ALVO = ('Acima do alvo', 'Atenção', 'Abaixo do alvo')
# a letra da situação da autonomia, para uma linha de tabela com as colunas [@a] (dias) e [@al] (alvo)
SIT_LINHA = ('SWITCH ( TRUE (), ISBLANK ( [@a] ), "n", ISBLANK ( [@al] ), "s", [@a] > [@al], "d", '
             '[@a] >= [@al] * %s, "a", "f" )' % MENOS)


def vars_variacao(n, melhor_menor, forma):
    """A variação sobre o mês anterior (_vr): seta, número e, quando `melhor_menor`, a palavra.
    Usa _v e _an. A seta e a palavra seguem o número já arredondado, como na Visão Geral v2."""
    rot = ('IF ( NOT _te{n} || _dr{n} = 0, "", IF ( _dr{n} < 0, "melhorou", "piorou" ) )'.format(n=n)
           if melhor_menor else '""')
    t = {'seta': F('IF ( NOT _te{n} || _dr{n} = 0, "M3 8h10", IF ( _dr{n} > 0, "{s}", "{d}" ) )'
                   .format(n=n, s=M.SETA['+'], d=M.SETA['-'])),
         'var': F('IF ( _te{n}, FORMAT ( _dr{n}, "+0.0%;-0.0%;0.0%", "pt-BR" ), {t} )'.format(n=n, t=TRACO)),
         'rot': F(rot)}
    return ['VAR _te{n} = NOT ISBLANK ( _v{n} ) && NOT ISBLANK ( _an{n} ) && _an{n} > 0'.format(n=n),
            'VAR _dr{n} = ROUND ( DIVIDE ( _v{n} - _an{n}, _an{n} ), 3 )'.format(n=n),
            'VAR _vr%d = %s' % (n, texto(M.variacao(t, forma)))]


def medidor_tv(ind, n, W):
    """gerar_v2.vars_medidor(), com o texto de "sem meta"/"sem leitura" em 20 px (página vista na TV)."""
    return [l.replace('font-size:16px', 'font-size:20px') for l in GV.vars_medidor(ind, n, W)]


def aba(nome, unidade, selo, celulas, onde, vao=32):
    """A aba que abre ao passar o mouse: a mesma caixa de molde_v2.dica(), com as células
    que a página precisa. `onde` é a posição dentro do visual; `selo` é a situação, à direita."""
    return ("<div class='dc' style='position:absolute;" + onde + ";z-index:9;pointer-events:none;"
            "padding:11px 18px 13px 18px;background:#04182a;border:1px solid " + BOTAO_B
            + ";border-radius:6px;box-shadow:0 8px 22px rgba(0,0,0,0.6);font-weight:400;"
            "line-height:1.3;text-align:left;white-space:nowrap'>"
            + "<div style='display:flex;align-items:baseline;gap:9px'>"
            + "<b style='font-size:22px;color:" + TEXTO + "'>" + nome + "</b>"
            + "<span style='font-size:18px;color:" + SEC + "'>" + unidade + "</span>" + selo + "</div>"
            + "<div style='display:flex;gap:%dpx;margin-top:7px'>" % vao + celulas + "</div></div>")


def selo(cor, palavra):
    return "<b style='margin-left:auto;padding-left:28px;font-size:20px;color:" + cor + "'>" + palavra + "</b>"


celula = M._celula

# O começo de toda medida HTML: o mês exibido e os textos de data.
COMUM = [
    'VAR _ini = [Qui Mês Início]',
    'VAR _fim = [Qui Mês Fim]',
    'VAR _per = IF ( ISBLANK ( _fim ), {t}, IF ( _ini = _fim, FORMAT ( _ini, "dd/mm" ), '
    'FORMAT ( _ini, "dd/mm" ) & " a " & FORMAT ( _fim, "dd/mm" ) ) )'.format(t=TRACO),
    'VAR _mesAnt = IF ( ISBLANK ( _ini ), {t}, FORMAT ( EDATE ( _ini, -1 ), "mmm/yyyy", "pt-BR" ) )'.format(t=TRACO),
    'VAR _perAno = IF ( ISBLANK ( _fim ), {t}, "01/01 a " & FORMAT ( _fim, "dd/mm" ) )'.format(t=TRACO),
]
# A autonomia de cada químico, com a situação: uma linha por químico.
TAB_AUTONOMIA = [
    'VAR _ta = ADDCOLUMNS ( %s, "@a", [Qui Autonomia], "@al", %s[Autonomia Alvo], "@d", [Qui Autonomia Data] )' % (TQ, TQ),
    'VAR _tb = ADDCOLUMNS ( _ta, "@s", %s )' % SIT_LINHA,
    'VAR _nq = COUNTROWS ( _tb ) + 0',
    'VAR _nf = COUNTROWS ( FILTER ( _tb, [@s] = "f" ) ) + 0',
    'VAR _na = COUNTROWS ( FILTER ( _tb, [@s] = "a" ) ) + 0',
    'VAR _nd = COUNTROWS ( FILTER ( _tb, [@s] = "d" ) ) + 0',
    'VAR _nn = _nq - _nf - _na - _nd',
]
TOTAL_VARS = [
    'VAR _v1 = [Qui Total Mês]',
    'VAR _an1 = [Qui Total Mês Anterior]',
    'VAR _rf1 = [Qui Meta Consumo Total]',
]
IND_TOTAL = {'tipo': 'menor'}       # o que gerar_v2.vars_medidor() precisa saber do indicador
IND_AUTON = {'tipo': 'maior'}
META_TXT = IX.meta_txt(QUIM)        # "≤ 0,14"


# ------------------------------------------------------------- medidas de conta
def conta(nome, doc, dax, fmt, pasta='Base'):
    return {'nome': nome, 'doc': doc, 'dax': dax.strip('\n'), 'fmt': fmt, 'pasta': pasta}


LEITURA = '%s[Indicador] = "%s",\n    %s[Valor] <> 0' % (T, TOTAL, T)
DIAS_LEITURA = ('CALCULATETABLE (\n        VALUES ( {T}[Data] ),\n        {T}[Indicador] = "{tot}",\n        {T}[Valor] <> 0,\n'
                '        KEEPFILTERS ( {T}[Data] <= TODAY () )\n    )').format(T=T, tot=TOTAL)
NO_MES = '{T}[Data] >= _ini && {T}[Data] <= _fim'.format(T=T)
NO_MES_ANT = '{T}[Data] >= EDATE ( _ini, -1 ) && {T}[Data] < _ini'.format(T=T)
NO_ANO = '{T}[Data] >= DATE ( YEAR ( _ini ), 1, 1 ) && {T}[Data] <= _fim'.format(T=T)
MES = 'VAR _ini = [Qui Mês Início]\nVAR _fim = [Qui Mês Fim]\n'
REGRA = ('Dia com leitura = dia em que o consumo total (coluna %s) é diferente de zero e que já passou: na planilha, '
         'zero no total é célula vazia na origem.' % TOTAL)

CONTAS = [
    conta('Qui Última Data',
          'Último dia com leitura de químicos na planilha. ' + REGRA,
          'CALCULATE (\n    MAX ( {T}[Data] ),\n    {lei},\n    {T}[Data] <= TODAY ()\n)'.format(T=T, lei=LEITURA), 'dd/mm/yyyy'),
    conta('Qui Mês Início',
          'Primeiro dia do mês exibido: o mês marcado no seletor Mês (tabela Meses) ou, sem nada marcado, o último mês com leitura.',
          'VAR _sel = SELECTEDVALUE ( {TM}[Início] )\nVAR _ult = [Qui Última Data]\nRETURN\n'
          '    SWITCH ( TRUE (), NOT ISBLANK ( _sel ), _sel, NOT ISBLANK ( _ult ), DATE ( YEAR ( _ult ), MONTH ( _ult ), 1 ) )'
          .format(TM=TM), 'dd/mm/yyyy'),
    conta('Qui Mês Fim',
          'Último dia com leitura dentro do mês exibido (no mês corrente, o mês ainda não acabou).',
          'VAR _ini = [Qui Mês Início]\nRETURN\n    CALCULATE (\n        MAX ( {T}[Data] ),\n        {lei},\n'
          '        {T}[Data] >= _ini && {T}[Data] <= EOMONTH ( _ini, 0 ) && {T}[Data] <= TODAY ()\n    )'
          .format(T=T, lei=LEITURA.replace('\n', '\n    ')), 'dd/mm/yyyy'),
    conta('Qui Dias com Leitura',
          'Quantos dias do mês exibido têm leitura de químicos.',
          MES + 'RETURN\n    CALCULATE ( DISTINCTCOUNT ( {T}[Data] ), {T}[Indicador] = "{tot}", {T}[Valor] <> 0, {mes} ) + 0'
          .format(T=T, tot=TOTAL, mes=NO_MES), '0'),
    conta('Qui Total',
          'Consumo unitário de todos os químicos (kg/m³) nas datas em filtro: média dos dias com leitura, ponderada pelo volume '
          'entregue aos clientes no dia (equivale a somar o consumo e dividir pelo volume somado). É a mesma conta de '
          '[Químicos Período], da Visão Geral. Quem chama põe o filtro de datas.',
          'VAR _dias =\n    {dias}\nVAR _t =\n    ADDCOLUMNS (\n        _dias,\n'
          '        "@v", CALCULATE ( AVERAGE ( {T}[Valor] ), {T}[Indicador] = "{tot}" ),\n'
          '        "@p", CALCULATE ( AVERAGE ( {T}[Valor] ), {T}[Indicador] = "{peso}" )\n    )\nRETURN\n'
          '    DIVIDE ( SUMX ( _t, [@v] * [@p] ), SUMX ( _t, [@p] ) )'.format(T=T, dias=DIAS_LEITURA, tot=TOTAL, peso=PESO), '0.000'),
    conta('Qui Total Mês', 'Consumo unitário total (kg/m³) do mês exibido.',
          MES + 'RETURN\n    CALCULATE ( [Qui Total], %s )' % NO_MES, '0.000'),
    conta('Qui Total Mês Anterior', 'Consumo unitário total (kg/m³) do mês anterior ao exibido, inteiro.',
          'VAR _ini = [Qui Mês Início]\nRETURN\n    IF ( NOT ISBLANK ( _ini ), CALCULATE ( [Qui Total], %s ) )' % NO_MES_ANT, '0.000'),
    conta('Qui Total Ano', 'Consumo unitário total (kg/m³) de 1º de janeiro até o fim do mês exibido.',
          MES + 'RETURN\n    CALCULATE ( [Qui Total], %s )' % NO_ANO, '0.000'),
    conta('Qui Meta Consumo Total',
          'Meta do consumo unitário total, em kg/m³ (quanto menor, melhor). É a do indicador Químicos da Visão Geral: '
          'para mudar, altere meta_max em ferramentas/preview/indicadores_op.py e rode gerar_op.py, gerar_v2.py e gerar_qui.py.',
          repr(float(META_TOTAL)), '0.00'),
    conta('Qui Limite Pico',
          'Maior leitura diária de consumo que o químico em contexto pode ter para valer: %d vezes a mediana dos dias com consumo '
          '(positivos) dele, em todo o histórico. Acima disso é erro de planilha (divisão por um volume perto de zero), como o '
          'Vitec 5100 de 27/11/2026: 5.227 g/m³ contra uma mediana de 2,4.' % FATOR_PICO,
          'VAR _col = SELECTEDVALUE ( {TQ}[Coluna Consumo] )\nVAR _mediana =\n    CALCULATE (\n        MEDIAN ( {T}[Valor] ),\n'
          '        REMOVEFILTERS ( {T} ),\n        {T}[Indicador] = _col,\n        {T}[Valor] > 0,\n        {T}[Data] <= TODAY ()\n    )\n'
          'RETURN\n    IF ( NOT ISBLANK ( _col ), {k} * _mediana )'.format(T=T, TQ=TQ, k=FATOR_PICO), '0.0', 'Consumo'),
    conta('Qui Consumo',
          'Consumo do químico em contexto (g/m³) nas datas em filtro: média ponderada pelo volume entregue aos clientes no dia, '
          'a mesma conta do consumo total. Entram todos os dias com leitura, inclusive os de consumo zero (dia sem dosagem, como '
          'o Ácido Cítrico fora das limpezas) e os negativos (acertos de estoque, que compensam o dia vizinho e também entram no '
          'total da planilha). Ficam de fora só os picos acima de [Qui Limite Pico]. Quem chama põe o filtro de datas.',
          'VAR _col = SELECTEDVALUE ( {TQ}[Coluna Consumo] )\nVAR _lim = [Qui Limite Pico]\nVAR _dias =\n    {dias}\nVAR _t =\n'
          '    FILTER (\n        ADDCOLUMNS (\n            _dias,\n'
          '            "@v", CALCULATE ( AVERAGE ( {T}[Valor] ), {T}[Indicador] = _col ),\n'
          '            "@p", CALCULATE ( AVERAGE ( {T}[Valor] ), {T}[Indicador] = "{peso}" )\n        ),\n'
          '        NOT ISBLANK ( [@v] ) && ( ISBLANK ( _lim ) || ABS ( [@v] ) <= _lim )\n    )\nRETURN\n'
          '    IF ( NOT ISBLANK ( _col ), DIVIDE ( SUMX ( _t, [@v] * [@p] ), SUMX ( _t, [@p] ) ) )'
          .format(T=T, TQ=TQ, dias=DIAS_LEITURA, peso=PESO), '0.0', 'Consumo'),
    conta('Qui Consumo Mês', 'Consumo do químico em contexto (g/m³) no mês exibido.',
          MES + 'RETURN\n    CALCULATE ( [Qui Consumo], %s )' % NO_MES, '0.0', 'Consumo'),
    conta('Qui Consumo Mês Anterior', 'Consumo do químico em contexto (g/m³) no mês anterior ao exibido, inteiro.',
          'VAR _ini = [Qui Mês Início]\nRETURN\n    IF ( NOT ISBLANK ( _ini ), CALCULATE ( [Qui Consumo], %s ) )' % NO_MES_ANT,
          '0.0', 'Consumo'),
    conta('Qui Consumo Ano', 'Consumo do químico em contexto (g/m³) de 1º de janeiro até o fim do mês exibido.',
          MES + 'RETURN\n    CALCULATE ( [Qui Consumo], %s )' % NO_ANO, '0.0', 'Consumo'),
    conta('Qui Picos Descartados',
          'Quantas leituras de consumo do químico em contexto ficaram de fora no mês exibido por passarem de [Qui Limite Pico].',
          MES + 'VAR _col = SELECTEDVALUE ( {TQ}[Coluna Consumo] )\nVAR _lim = [Qui Limite Pico]\nRETURN\n'
          '    IF ( NOT ISBLANK ( _lim ), CALCULATE ( COUNTROWS ( {T} ), {T}[Indicador] = _col, ABS ( {T}[Valor] ) > _lim, {mes} ) ) + 0'
          .format(T=T, TQ=TQ, mes=NO_MES), '0', 'Consumo'),
    conta('Qui Autonomia Data',
          'Dia da leitura de autonomia do químico em contexto: a última leitura positiva do mês exibido, até o último dia com '
          'leitura de químicos (zero e negativo não são leitura).',
          MES + 'VAR _col = SELECTEDVALUE ( {TQ}[Coluna Autonomia] )\nRETURN\n'
          '    CALCULATE ( MAX ( {T}[Data] ), {T}[Indicador] = _col, {T}[Valor] > 0, {mes} )'.format(T=T, TQ=TQ, mes=NO_MES),
          'dd/mm/yyyy', 'Autonomia'),
    conta('Qui Autonomia',
          'Autonomia do químico em contexto, em dias de estoque, na leitura de [Qui Autonomia Data].',
          'VAR _col = SELECTEDVALUE ( {TQ}[Coluna Autonomia] )\nVAR _d = [Qui Autonomia Data]\nRETURN\n'
          '    IF ( NOT ISBLANK ( _d ), CALCULATE ( AVERAGE ( {T}[Valor] ), {T}[Indicador] = _col, {T}[Data] = _d ) )'
          .format(T=T, TQ=TQ), '0.0', 'Autonomia'),
    conta('Qui Autonomia Mínima', 'Menor autonomia (dias) do químico em contexto entre as leituras positivas do mês exibido.',
          MES + 'VAR _col = SELECTEDVALUE ( {TQ}[Coluna Autonomia] )\nRETURN\n'
          '    CALCULATE ( MIN ( {T}[Valor] ), {T}[Indicador] = _col, {T}[Valor] > 0, {mes} )'.format(T=T, TQ=TQ, mes=NO_MES),
          '0.0', 'Autonomia'),
    conta('Qui Autonomia Mês Anterior',
          'Autonomia (dias) do químico em contexto na última leitura positiva do mês anterior ao exibido.',
          'VAR _ini = [Qui Mês Início]\nVAR _col = SELECTEDVALUE ( {TQ}[Coluna Autonomia] )\n'
          'VAR _d = CALCULATE ( MAX ( {T}[Data] ), {T}[Indicador] = _col, {T}[Valor] > 0, {ant} )\nRETURN\n'
          '    IF ( NOT ISBLANK ( _ini ) && NOT ISBLANK ( _d ), CALCULATE ( AVERAGE ( {T}[Valor] ), {T}[Indicador] = _col, {T}[Data] = _d ) )'
          .format(T=T, TQ=TQ, ant=NO_MES_ANT), '0.0', 'Autonomia'),
    conta('Qui Autonomia Situação',
          'Situação da autonomia do químico em contexto: "d" acima do alvo, "a" atenção (até %d%% abaixo do alvo), "f" abaixo do '
          'alvo, "n" sem leitura, "s" sem alvo. O alvo é a coluna Autonomia Alvo da tabela Químicos.' % (IX.TOLERANCIA * 100),
          'VAR _a = [Qui Autonomia]\nVAR _al = SELECTEDVALUE ( {TQ}[Autonomia Alvo] )\nRETURN\n'
          '    SWITCH ( TRUE (), ISBLANK ( _a ), "n", ISBLANK ( _al ), "s", _a > _al, "d", _a >= _al * {menos}, "a", "f" )'
          .format(TQ=TQ, menos=MENOS), None, 'Autonomia'),
]


# ------------------------------------------------------------ caixa do período
def medida_periodo():
    """O lado direito do cabeçalho: o mês exibido, o divisor e a palavra "Mês" ao lado da lista
    suspensa nativa (que fica por cima deste visual)."""
    xs, ys, ws, hs = SELETOR
    caixa = q('<div style="width:340px;height:%dpx;flex:none;display:flex;align-items:center;justify-content:flex-end;gap:14px">' % (H_CAB - 1)
              + '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="1.7" stroke-linecap="round" '
                'stroke-linejoin="round" style="flex:none">' % AZUL + M.ICONE['calendario'].replace("'", '"') + '</svg>'
              '<div style="white-space:nowrap"><div style="font-size:21px;line-height:26px;color:%s">§rotulo§</div>' % SEC
              + '<div style="font-size:34px;font-weight:700;line-height:40px">§valor§</div></div></div>'
              '<div style="position:absolute;left:%dpx;top:20px;width:1px;height:64px;background:%s"></div>' % (X_DIV - X_FILTROS, LINHA)
              + '<div style="position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;display:flex;align-items:center;'
                'justify-content:flex-end;font-size:22px;color:%s">M&#234;s</div>'
              % (X_DIV + 1 - X_FILTROS, ys, xs - 14 - X_DIV - 1, hs, SEC))
    L = COMUM + [
        'VAR _mes = IF ( ISBLANK ( _ini ), "sem leitura", FORMAT ( _ini, "mmmm", "pt-BR" ) & " de " & YEAR ( _ini ) )',
        'RETURN\n    ' + texto(M.RESET + M.RAIZ + "position:relative;display:flex'>" + sub(caixa, rotulo=F('_mes'), valor=F('_per')) + '</div>')]
    return '\n'.join(L)


# -------------------------------------------------------------------- cartões
CARTAO = ('position:relative;min-width:0;display:flex;flex-direction:column;justify-content:space-between;padding:10px 18px 12px;'
          'background:%s;border-radius:3px;' % PAINEL)
TITULO_C = ('<div style="display:flex;align-items:flex-start;justify-content:space-between;gap:16px;white-space:nowrap">'
            '<div><div style="font-size:26px;font-weight:700;line-height:32px">§titulo§</div>'
            '<div style="font-size:20px;line-height:24px;color:%s">§sob§</div></div>§direita§</div>' % SEC)
SITUACAO_C = ('<div style="display:flex;align-items:center;gap:9px;height:32px">§marca§'
              '<span style="font-size:24px;font-weight:700;color:§cor§">§palavra§</span></div>')
VALOR_C = ('<div style="display:flex;align-items:baseline;gap:8px"><span style="font-size:76px;font-weight:700;line-height:80px;'
           'letter-spacing:-1.5px;color:§cv§">§valor§</span><span style="font-size:26px;color:%s">§um§</span></div>' % SEC)


def medida_cartoes():
    L = COMUM + TOTAL_VARS + ['VAR _ano1 = [Qui Total Ano]', 'VAR _dias1 = [Qui Dias com Leitura]']
    # ---- 1: consumo unitário total
    L += vars_situacao(1, 'menor', SIT_META) + medidor_tv(IND_TOTAL, 1, 308) + vars_variacao(1, True, 'heroi_tv')
    L += ['VAR _dest1 = ( _s1 = "a" || _s1 = "f" )',
          'VAR _pct1 = IF ( ISBLANK ( _v1 ) || ISBLANK ( _rf1 ), %s, FORMAT ( DIVIDE ( _v1, _rf1 ), "0%%", "pt-BR" ) )' % TRACO]
    aba1 = aba('Consumo unit&#225;rio total', 'kg/m&#179;', selo(F('_cr1'), F('_si1')),
               celula('M&#234;s exibido', F('_per'), F(nbr('_v1', 3)))
               + celula('M&#234;s anterior', F('_mesAnt'), F(nbr('_an1', 3)))
               + celula('Acumulado do ano', F('_perAno'), F(nbr('_ano1', 3)))
               + celula('Meta', META_TXT, F('_pct1') + ' da meta')
               + celula('Dias com leitura', F('FORMAT ( _dias1, "0" )'), 'no m&#234;s'),
               'left:100%;top:0;margin-left:12px')
    c1 = sub(q('<div class="ind" style="flex:1.32 1 0;' + CARTAO + 'border:§bw§ solid §borda§">'
               + sub(TITULO_C, titulo='Consumo unit&#225;rio total', sob='todos os qu&#237;micos' + PONTO + 'kg/m&#179;' + PONTO + 'meta ' + META_TXT,
                     direita=SITUACAO_C)
               + '<div style="display:flex;align-items:flex-end;justify-content:space-between;gap:20px;white-space:nowrap">'
               + VALOR_C
               + '<div style="display:flex;flex-direction:column;gap:3px">'
                 '<div style="display:flex;align-items:baseline;gap:8px;padding-left:4px"><span style="font-size:32px;font-weight:700;'
                 'line-height:36px;color:§corpct§">§pct§</span><span style="font-size:21px;color:%s">da meta</span></div>§medidor§' % SEC
               + '<div style="display:flex;align-items:center;gap:10px;padding-left:4px">§variacao§<span style="font-size:20px;color:%s">'
                 '§mesant§</span></div></div></div>' % SEC),
             bw=F('IF ( _dest1, "2px", "1px" )'), borda=F('IF ( _dest1, _cr1, "%s" )' % LINHA),
             marca=F(marca('_s1')), cor=F('_cr1'), palavra=F('_si1'), cv=F('IF ( _dest1, _cr1, "%s" )' % TEXTO),
             valor=F(nbr('_v1', 3)), um='kg/m&#179;',
             corpct=F('_cr1'), pct=F('_pct1'), medidor=F('_md1'), variacao=F('_vr1'),
             mesant=F('IF ( _te1, "sobre " & _mesAnt, "sem leitura em " & _mesAnt )')) + aba1 + '</div>'
    # ---- 2: menor autonomia
    L += TAB_AUTONOMIA + [
        'VAR _com = FILTER ( _tb, NOT ISBLANK ( [@a] ) )',
        'VAR _men = TOPN ( 1, _com, [@a], ASC, %s[Ordem], ASC )' % TQ,
        'VAR _nm2 = MAXX ( _men, %s[Químico] )' % TQ,
        'VAR _v2 = MAXX ( _men, [@a] )',
        'VAR _rf2 = MAXX ( _men, [@al] )',
        'VAR _d2 = MAXX ( _men, [@d] )']
    L += vars_situacao(2, 'acima', SIT_ALVO) + medidor_tv(IND_AUTON, 2, 260)
    L += ['VAR _dest2 = ( _s2 = "a" || _s2 = "f" )',
          'VAR _r2 = DIVIDE ( _v2, _rf2 )',
          'VAR _fr2 = ' + frase_alvo('_r2'),
          # as três menores, para a aba
          'VAR _tres = CONCATENATEX ( TOPN ( 3, _com, [@a], ASC, %s[Ordem], ASC ), %s, "", [@a], ASC, %s[Ordem], ASC )'
          % (TQ, texto(celula(F('%s[Químico]' % TQ), F('FORMAT ( [@a], "#,##0.0", "pt-BR" )') + ' dias',
                              'alvo &gt; ' + F('FORMAT ( [@al], "0", "pt-BR" )'))), TQ)]
    aba2 = aba('Menores autonomias', 'dias de estoque', selo(SEC, 'leitura de ' + F('IF ( ISBLANK ( _fim ), %s, FORMAT ( _fim, "dd/mm" ) )' % TRACO)),
               F('_tres'), 'left:100%;top:0;margin-left:12px')
    c2 = sub(q('<div class="ind" style="flex:1 1 0;' + CARTAO + 'border:§bw§ solid §borda§">'
               + sub(TITULO_C, titulo='Menor autonomia', sob='alvo &gt; §alvo§ dias',
                     direita=SITUACAO_C)
               + '<div style="display:flex;align-items:flex-end;justify-content:space-between;gap:20px;white-space:nowrap">'
               + VALOR_C
               + '<div style="display:flex;flex-direction:column;gap:3px">'
                 '<div style="padding-left:4px;font-size:32px;font-weight:700;line-height:36px">§quimico§</div>§medidor§'
                 '<div style="padding-left:4px;font-size:20px;line-height:24px;color:%s">§frase§</div></div></div>' % CLARO),
             bw=F('IF ( _dest2, "2px", "1px" )'), borda=F('IF ( _dest2, _cr2, "%s" )' % LINHA),
             quimico=F('IF ( ISBLANK ( _nm2 ), %s, _nm2 )' % TRACO), alvo=F(nbr('_rf2', 0)),
             data=F('IF ( ISBLANK ( _d2 ), %s, FORMAT ( _d2, "dd/mm" ) )' % TRACO),
             marca=F(marca('_s2')), cor=F('_cr2'), palavra=F('_si2'), cv=F('IF ( _dest2, _cr2, "%s" )' % TEXTO),
             valor=F(nbr('_v2', 1)), um='dias',
             medidor=F('_md2'), frase=F('_fr2')) + aba2 + '</div>'
    # ---- 3: quantos estão abaixo do alvo
    seg = 'SWITCH ( [@s], "f", %s, "a", %s, "d", %s, %s )' % tuple(lit(M.segmento(k)) for k in 'fads')
    nomes = lambda letra: 'CONCATENATEX ( FILTER ( _tb, [@s] = "%s" ), %s[Químico], ", ", %s[Ordem], ASC )' % (letra, TQ, TQ)
    L += ['VAR _fita = CONCATENATEX ( _tb, %s, "", %s[Ordem], ASC )' % (seg, TQ),
          'VAR _nomesF = ' + nomes('f'), 'VAR _nomesA = ' + nomes('a'),
          'VAR _txt3 = SWITCH ( TRUE (), _nq = _nn, "Sem leitura de autonomia no m&#234;s.", _nf + _na = 0, '
          '"Todos os qu&#237;micos est&#227;o acima do alvo.", '
          'IF ( _nf > 0, "<b style=\'color:%s\'>Abaixo do alvo:</b> " & _nomesF, "" ) & IF ( _nf > 0 && _na > 0, " &#183; ", "" ) & '
          'IF ( _na > 0, "<b style=\'color:%s\'>Em aten&#231;&#227;o:</b> " & _nomesA, "" ) )' % (FORA, ATENCAO)]
    aba3 = aba('Autonomia dos qu&#237;micos', 'situa&#231;&#227;o', '',
               celula('Acima do alvo', F('_nd'), '') + celula('Em aten&#231;&#227;o', F('_na'), 'at&#233; %d%% abaixo' % (IX.TOLERANCIA * 100))
               + celula('Abaixo do alvo', F('_nf'), '') + celula('Sem leitura', F('_nn'), ''),
               'right:100%;top:0;margin-right:12px')
    c3 = sub(q('<div class="ind" style="flex:1 1 0;' + CARTAO + 'border:§bw§ solid §borda§">'
               + sub(TITULO_C, titulo='Abaixo do alvo', sob='autonomia' + PONTO + 'leitura de §data§',
                     direita='§atencao§')
               + '<div style="display:flex;align-items:flex-end;gap:22px">'
               + sub(VALOR_C, cv='§cv§', valor='§valor§', um='de §nq§')
               + '<div style="flex:1;min-width:0;display:flex;flex-direction:column;gap:8px;padding-bottom:8px">'
                 '<div style="height:14px;display:flex;align-items:flex-end;gap:4px">§fita§</div>'
                 '<div style="font-size:21px;line-height:26px;color:%s">§texto§</div></div></div>' % CLARO),
             bw=F('IF ( _nf > 0, "2px", "1px" )'), borda=F('SWITCH ( TRUE (), _nf > 0, "%s", _na > 0, "%s", "%s" )' % (FORA, ATENCAO, LINHA)),
             nq=F('_nq'), data=F('IF ( ISBLANK ( _fim ), %s, FORMAT ( _fim, "dd/mm" ) )' % TRACO),
             atencao=F('IF ( _na > 0, %s, "" )' % texto(sub(q(SITUACAO_C), marca=M.MARCA_TV['a'], cor=ATENCAO, palavra=F('_na') + ' em aten&#231;&#227;o'))),
             cv=F('IF ( _nf > 0, "%s", "%s" )' % (FORA, TEXTO)), valor=F('_nf'), fita=F('_fita'), texto=F('_txt3')) + aba3 + '</div>'
    L.append('RETURN\n    ' + texto(M.RESET + M.DICA_CSS + M.RAIZ + "display:flex;gap:12px'>"
                                  + c1 + c2 + c3 + '</div>'))
    return '\n'.join(L)


def frase_alvo(r):
    """A autonomia em relação ao alvo, em palavras: "13,3 vezes o alvo", "70% acima do alvo"."""
    return ('SWITCH ( TRUE (), ISBLANK ( {r} ), "", {r} >= 2, FORMAT ( ROUND ( {r}, 1 ), "#,##0.0", "pt-BR" ) & " vezes o alvo", '
            'ROUND ( ABS ( {r} - 1 ) * 100, 0 ) < 1, "no limite do alvo", '
            'FORMAT ( ROUND ( ABS ( {r} - 1 ) * 100, 0 ), "0" ) & "%" & IF ( {r} > 1, " acima do alvo", " abaixo do alvo" ) )'
            .format(r=r))


# --------------------------------------------------------------------- blocos
REALCE = "<style>.ln:hover{background:rgba(58,167,242,0.09)!important}</style>"      # a linha sob o mouse
LINHA_CSS = ('position:relative;flex:1 1 0;min-height:60px;display:grid;column-gap:16px;align-items:center;padding:0 16px 0 10px;'
             'border-top:1px solid %s;' % DIV)
NOME_L = ('<div style="white-space:nowrap"><div style="font-size:24px;font-weight:600;line-height:29px">§nome§</div>'
          '<div style="font-size:20px;line-height:24px;color:%s">§sob§</div></div>' % SEC)


# o nome do químico numa linha só, sem o mês anterior embaixo (a variação já diz a mudança; o valor fica na aba)
NOME_1 = '<div style="font-size:26px;font-weight:600;line-height:30px;white-space:nowrap">§nome§</div>'


def bloco(titulo, sob, direita, linhas):
    """Um bloco de linhas: o cabeçalho (título, o que é e um resumo à direita) e as linhas dos químicos."""
    return (M.RESET + M.DICA_CSS + REALCE + M.RAIZ + "display:flex;flex-direction:column;background:" + PAINEL + ";border:2px solid "
            + LINHA + ";border-radius:3px'>"
            + sub(q('<div style="height:80px;flex:none;display:flex;align-items:center;justify-content:space-between;gap:16px;'
                    'padding:0 16px 0 16px;background:%s;white-space:nowrap">' % CAB_CALMO
                    + '<div><div style="font-size:30px;font-weight:700;line-height:36px">§titulo§</div>'
                    + '<div style="font-size:20px;line-height:24px;color:%s">§sob§</div></div>' % SEC), titulo=titulo, sob=sob)
            + direita + "</div><div style='flex:1;min-height:0;display:flex;flex-direction:column'>" + linhas + "</div></div>")


ONDE_LINHA = 'left:12px;margin:3px 0;' + F('IF ( %s[Ordem] < _meio, "top:100%%", "bottom:100%%" )' % TQ)


def medida_consumo():
    L = COMUM + [
        'VAR _tab = ADDCOLUMNS ( %s, "@v", [Qui Consumo Mês], "@an", [Qui Consumo Mês Anterior], "@ano", [Qui Consumo Ano], '
        '"@pic", [Qui Picos Descartados] )' % TQ,
        'VAR _soma = SUMX ( _tab, MAX ( [@v], 0 ) )',
        'VAR _meio = AVERAGEX ( _tab, %s[Ordem] )' % TQ]
    R = ['VAR _v1 = [@v]', 'VAR _an1 = [@an]',
         'VAR _pa1 = IF ( NOT ISBLANK ( _v1 ) && _soma > 0, DIVIDE ( MAX ( _v1, 0 ), _soma ) )',
         'VAR _pt1 = IF ( ISBLANK ( _pa1 ), %s, FORMAT ( _pa1, "0%%", "pt-BR" ) )' % TRACO]
    R += vars_variacao(1, False, 'linha_tv')
    pico = ('IF ( [@pic] > 0, %s, "" )'
            % texto(celula('Fora da conta', F('FORMAT ( [@pic], "0" )') + F('IF ( [@pic] = 1, " leitura", " leituras" )'),
                           'pico de planilha')))
    dica = aba(F('%s[Químico]' % TQ), 'g/m&#179;', '',
               celula('M&#234;s exibido', F('_per'), F(nbr('_v1', 1)))
               + celula('M&#234;s anterior', F('_mesAnt'), F(nbr('_an1', 1)))
               + celula('Acumulado do ano', F('_perAno'), F(nbr('[@ano]', 1)))
               + celula('Participa&#231;&#227;o', F('_pt1'), 'da soma') + F(pico), ONDE_LINHA, 28)
    linha = sub(q('<div class="ind ln" style="' + LINHA_CSS + 'grid-template-columns:220px 150px minmax(0,1fr) 64px 140px;'
                  'border-left:6px solid transparent">'
                  + NOME_1
                  + '<div style="font-size:44px;font-weight:700;line-height:48px;text-align:right;white-space:nowrap">§valor§</div>'
                    '<div style="height:10px;background:%s"><div style="width:§larg§%%;height:10px;background:%s"></div></div>' % (TRILHO, AZUL)
                  + '<div style="font-size:21px;font-weight:600;color:%s;white-space:nowrap">§part§</div>' % CLARO
                  + '<div>§variacao§</div>'),
                nome=F('%s[Químico]' % TQ), ant=F(nbr('_an1', 1)), valor=F(nbr('_v1', 1)),
                larg=F('FORMAT ( 100 * MIN ( MAX ( _pa1, 0 ), 1 ), "0.0", "en-US" )'), part=F('_pt1'), variacao=F('_vr1')) + dica + '</div>'
    L.append('VAR _linhas =\n    CONCATENATEX (\n        _tab,\n        ' + '\n        '.join(R) + '\n        RETURN\n            '
             + texto(linha) + ',\n        "",\n        %s[Ordem], ASC\n    )' % TQ)
    direita = q('<div style="text-align:right"><div style="font-size:20px;line-height:24px;color:%s">m&#234;s exibido</div>' % SEC
                + '<div style="font-size:24px;font-weight:600;line-height:30px">§per§</div></div>')
    L.append('RETURN\n    ' + texto(bloco('Consumo por qu&#237;mico', 'g/m&#179;' + PONTO + 'm&#233;dia do m&#234;s, ponderada pelo volume',
                                          sub(direita, per=F('_per')), F('_linhas'))))
    return '\n'.join(L)


def medida_autonomia():
    L = COMUM + [
        'VAR _tab = ADDCOLUMNS ( %s, "@a", [Qui Autonomia], "@al", %s[Autonomia Alvo], "@d", [Qui Autonomia Data], '
        '"@min", [Qui Autonomia Mínima], "@an", [Qui Autonomia Mês Anterior] )' % (TQ, TQ),
        'VAR _tb = ADDCOLUMNS ( _tab, "@s", %s )' % SIT_LINHA,
        'VAR _nq = COUNTROWS ( _tb ) + 0',
        'VAR _nf = COUNTROWS ( FILTER ( _tb, [@s] = "f" ) ) + 0',
        'VAR _na = COUNTROWS ( FILTER ( _tb, [@s] = "a" ) ) + 0',
        'VAR _nd = COUNTROWS ( FILTER ( _tb, [@s] = "d" ) ) + 0',
        'VAR _meio = AVERAGEX ( _tb, %s[Ordem] )' % TQ]
    R = ['VAR _v1 = [@a]', 'VAR _rf1 = [@al]']
    R += vars_situacao(1, 'acima', SIT_ALVO) + medidor_tv(IND_AUTON, 1, 220)
    R += ['VAR _dest1 = ( _s1 = "a" || _s1 = "f" )',
          'VAR _r1 = DIVIDE ( _v1, _rf1 )',
          'VAR _fr1 = ' + frase_alvo('_r1')]
    dica = aba(F('%s[Químico]' % TQ), 'dias de estoque', selo(F('_cr1'), F('_si1')),
               celula('Leitura', F('IF ( ISBLANK ( [@d] ), %s, FORMAT ( [@d], "dd/mm" ) )' % TRACO), F(nbr('_v1', 1, ' & " dias"')))
               + celula('Alvo', '&gt; ' + F(nbr('_rf1', 0)) + ' dias', F('_fr1'))
               + celula('Menor do m&#234;s', F(nbr('[@min]', 1)), 'dias')
               + celula('Fim do m&#234;s anterior', F(nbr('[@an]', 1)), F('_mesAnt')), ONDE_LINHA, 28)
    linha = sub(q('<div class="ind ln" style="' + LINHA_CSS + 'grid-template-columns:minmax(0,1fr) 180px 220px 196px;'
                  'border-left:6px solid §bl§;background:§bg§">'
                  + sub(NOME_L, nome='§nome§', sob='alvo &gt; §alvo§ dias')
                  + '<div style="display:flex;align-items:baseline;justify-content:flex-end;gap:6px;white-space:nowrap">'
                    '<span style="font-size:42px;font-weight:700;line-height:46px;color:§cv§">§valor§</span>'
                    '<span style="font-size:21px;color:%s">dias</span></div>' % SEC
                  + '<div style="display:flex;flex-direction:column;justify-content:center;gap:1px">§medidor§'
                    '<div style="padding-left:4px;font-size:20px;line-height:24px;color:%s;white-space:nowrap">§frase§</div></div>' % CLARO
                  + '<div style="display:flex;align-items:center;gap:9px;white-space:nowrap">§marca§'
                    '<span style="font-size:22px;font-weight:600;color:§cs§">§palavra§</span></div>'),
                bl=F('IF ( _dest1, _cr1, "transparent" )'),
                bg=F('SWITCH ( _s1, "f", "rgba(%s,%s)", "a", "rgba(%s,%s)", "transparent" )' % (RGB['f'], TINTA['f'], RGB['a'], TINTA['a'])),
                nome=F('%s[Químico]' % TQ), alvo=F(nbr('_rf1', 0)), cv=F('IF ( _dest1, _cr1, "%s" )' % TEXTO), valor=F(nbr('_v1', 1)),
                medidor=F('_md1'), frase=F('_fr1'), marca=F(marca('_s1')),
                cs=F('IF ( _s1 = "d", "%s", _cr1 )' % CLARO), palavra=F('_si1')) + dica + '</div>'
    L.append('VAR _linhas =\n    CONCATENATEX (\n        _tb,\n        ' + '\n        '.join(R) + '\n        RETURN\n            '
             + texto(linha) + ',\n        "",\n        %s[Ordem], ASC\n    )' % TQ)
    # o veredito, como nos blocos da Visão Geral v2
    L += ['VAR _vc = IF ( _nf > 0, %s, "" ) & IF ( _na > 0, IF ( _nf > 0, %s, %s ), "" )'
          % (texto(q('<span style="font-size:30px;font-weight:700;color:%s">' % FORA) + F('_nf') + ' abaixo do alvo</span>'),
             texto(M.ver_atencao(F('_na'), False)), texto(M.ver_atencao(F('_na'), True))),
          'VAR _ver = IF ( _nf + _na = 0, %s, %s )'
          % (texto(q('<div style="display:flex;align-items:baseline;gap:10px;white-space:nowrap"><span style="font-size:30px;font-weight:700">')
                   + F('_nd') + ' de ' + F('_nq') + q('</span><span style="font-size:24px;color:%s">acima do alvo</span></div>' % CLARO)),
             texto(M.ver_alerta(F('_vc'))))]
    L.append('RETURN\n    ' + texto(bloco('Autonomia dos qu&#237;micos',
                                          'dias de estoque' + PONTO + 'leitura de ' + F('IF ( ISBLANK ( _fim ), %s, FORMAT ( _fim, "dd/mm/yyyy" ) )' % TRACO),
                                          F('_ver'), F('_linhas'))))
    return '\n'.join(L)


# --------------------------------------------------------------- faixa inferior
def medida_resumo():
    """O resumo da página, ao lado do estado dos dados. Nada aqui depende do mouse: o detalhe do
    estado dos dados abre por cima."""
    L = COMUM + TOTAL_VARS + vars_situacao(1, 'menor', SIT_META) + TAB_AUTONOMIA

    def um(forma, var, rotulo, cor):
        zero = '%s = 0' % var
        cn = cor if forma in 'af' else TEXTO
        mk = F('IF ( %s, %s, %s )' % (zero, lit(M.marca_cont(forma, TRAC, 20)), lit(M.marca_cont(forma, cor, 20))))
        return M.contador(mk, {'n': F(var), 'cor_n': F('IF ( %s, "%s", "%s" )' % (zero, TRAC, cn)), 'rotulo': rotulo,
                               'cor_r': F('IF ( %s, "%s", "%s" )' % (zero, SEC, TEXTO)), 'peso': '600'}, (44, 24))
    rot = lambda a, b: sub(q('<div style="white-space:nowrap"><div style="font-size:20px;font-weight:700;letter-spacing:1.5px;'
                             'line-height:24px;color:%s">§a§</div><div style="font-size:24px;font-weight:600;line-height:30px">§b§</div></div>'
                             % SEC), a=a, b=b)
    div = q('<div style="width:1px;flex:none;height:40px;background:%s"></div>' % LINHA)
    total = (q('<div style="display:flex;align-items:center;gap:10px;white-space:nowrap">') + F(marca('_s1'))
             + q('<span style="font-size:24px;font-weight:600;color:') + F('IF ( _s1 = "d", "%s", _cr1 )' % TEXTO) + q('">')
             + F('_si1') + '</span></div>')
    L.append('RETURN\n    ' + texto(
        M.RESET + M.RAIZ + "display:flex;align-items:center;justify-content:space-between;padding:0 28px 0 20px;background:"
        + PAINEL + ";border:1px solid " + LINHA + ";border-radius:3px'>"
        + rot('AUTONOMIA', F('_nq') + ' qu&#237;micos') + div
        + um('f', '_nf', 'abaixo do alvo', FORA) + um('a', '_na', 'em aten&#231;&#227;o', ATENCAO) + um('d', '_nd', 'acima do alvo', DENTRO)
        + div + rot('CONSUMO TOTAL', F(nbr('_v1', 3)) + ' kg/m&#179;') + total + '</div>'))
    return '\n'.join(L)


def legenda():
    div = '<div style="width:1px;height:26px;background:%s"></div>' % LINHA
    item = lambda mk, txt, gap=8: ('<div style="display:flex;align-items:center;gap:%dpx;white-space:nowrap">%s<span>%s</span></div>'
                                   % (gap, mk, txt))
    seta = lambda d: ('<svg width="18" height="18" viewBox="0 0 16 16" fill="none" stroke="#f3f8fd" stroke-width="2.4" '
                      'stroke-linecap="round" stroke-linejoin="round" style="flex:none"><path d="%s"/></svg>' % d)
    return (M.RESET + M.RAIZ + "display:flex;align-items:center;justify-content:space-between;padding:0 18px;border:1px solid "
            + LINHA + ";border-radius:3px;font-size:20px;color:" + CLARO + "'>"
            + q(item('<span style="width:18px;height:18px;flex:none;border-radius:50%%;background:%s"></span>' % DENTRO, 'Dentro da meta')
                + item('<span style="width:0;height:0;flex:none;border-left:10px solid transparent;border-right:10px solid transparent;'
                       'border-bottom:17px solid %s"></span>' % ATENCAO, 'Aten&#231;&#227;o: at&#233; %d%% fora' % (IX.TOLERANCIA * 100))
                + item('<span style="width:14px;height:14px;flex:none;background:%s;transform:rotate(45deg)"></span>' % FORA,
                       'Fora da meta', 10)
                + div
                + item('<svg width="80" height="24" viewBox="0 0 107 32"><rect x="3" y="16" width="101" height="6" fill="%s"/>'
                       '<rect x="3" y="16" width="63" height="6" fill="%s"/><path d="M66 11v16" stroke="#f3f8fd" stroke-width="2"/>'
                       '<path d="M34 2h12l-6 9z" fill="#f3f8fd"/><path d="M40 10v17" stroke="#f3f8fd" stroke-width="3"/></svg>'
                       % (TRILHO, ZONA), 'Faixa verde = meta ou alvo &#183; ponteiro = valor', 10)
                + div
                + item('<svg width="46" height="10" viewBox="0 0 46 10"><rect width="46" height="10" fill="%s"/>'
                       '<rect width="26" height="10" fill="%s"/></svg>' % (TRILHO, AZUL), 'Barra azul = parte do total', 10)
                + div
                + '<div style="display:flex;align-items:center;gap:4px;white-space:nowrap">' + seta(M.SETA['+']) + seta(M.SETA['-'])
                + '<span style="margin-left:4px">Varia&#231;&#227;o sobre o m&#234;s anterior</span></div>')
            + "</div>")


# ------------------------------------------------------------------ medidas
PASTA_HTML = 'HTML'
HTML = [
    {'chave': 'periodo', 'nome': 'HTML Qui Período',
     'doc': 'Lado direito do cabeçalho da página Indicadores Químicos: o mês exibido, com as datas da primeira à última '
            'leitura, e a palavra "Mês" ao lado da lista suspensa.',
     'dax': medida_periodo()},
    {'chave': 'cartoes', 'nome': 'HTML Qui Cartões',
     'doc': 'Os três cartões do alto da página Indicadores Químicos: consumo unitário total (valor, meta, medidor e variação '
            'sobre o mês anterior), menor autonomia e quantos químicos estão abaixo do alvo. Ao passar o mouse, cada cartão '
            'abre a sua aba de detalhe ao lado.',
     'dax': medida_cartoes()},
    {'chave': 'consumo', 'nome': 'HTML Qui Consumo',
     'doc': 'Bloco "Consumo por químico": o valor do mês (g/m³), a participação na soma dos químicos e a variação sobre o '
            'mês anterior. Ao passar o mouse num químico, abre a aba com o mês, o mês anterior e o acumulado do ano.',
     'dax': medida_consumo()},
    {'chave': 'autonomia', 'nome': 'HTML Qui Autonomia',
     'doc': 'Bloco "Autonomia dos químicos": os dias de estoque na última leitura do mês, o medidor contra o alvo e a '
            'situação. A linha em atenção ou abaixo do alvo ganha cor. Ao passar o mouse, abre a aba com a leitura, o alvo, '
            'a menor autonomia do mês e a do fim do mês anterior.',
     'dax': medida_autonomia()},
    {'chave': 'resumo', 'nome': 'HTML Qui Resumo',
     'doc': 'Resumo da página na faixa inferior, ao lado do estado dos dados: quantos químicos estão abaixo do alvo, em '
            'atenção e acima do alvo, e a situação do consumo total.',
     'dax': medida_resumo()},
    {'chave': 'legenda', 'nome': 'HTML Qui Legenda',
     'doc': 'Legenda da página Indicadores Químicos: as marcas de situação, o medidor, a barra de participação e a variação. Letra de 20 px: a página é vista de longe, na TV.',
     'dax': texto(legenda())},
]
NOME = {d['chave']: d['nome'] for d in HTML}

CABECALHO = [
    'Medidas da página Indicadores Químicos. Não edite à mão: o arquivo é gerado por ferramentas/preview/gerar_qui.py.',
    'Fonte: só a planilha Dados BI - Copia.xlsx, pela tabela Dados BI. As colunas de cada químico e a autonomia alvo ficam na tabela Químicos.',
    'Período: o mês marcado no seletor Mês (tabela Meses); sem nada marcado, o último mês com leitura. ' + REGRA,
    'Consumo: média do mês ponderada pelo volume entregue aos clientes (soma do consumo dividida pelo volume somado), a mesma conta '
    'da Visão Geral. Autonomia: a última leitura positiva do mês. A planilha não traz estoque, consumo em kg nem o ano anterior.',
]


def tag(nome):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, 'aquapolo.quimicos.' + nome))


def tmdl():
    TAB = '\t'
    out = ['/// ' + l for l in CABECALHO]
    out += ["table '%s'" % TABELA, TAB + 'lineageTag: c913bcc8-282e-48e5-bb16-56c9ae9da463', '']
    for d in CONTAS + [dict(h, fmt=None, pasta=PASTA_HTML) for h in HTML]:
        out.append(TAB + '/// ' + d['doc'])
        out.append(TAB + "measure '" + d['nome'] + "' = ```")
        for l in d['dax'].split('\n'):
            out.append((TAB * 3 + l) if l.strip() else '')
        out.append(TAB * 3 + '```')
        if d['fmt']:
            out.append(TAB * 2 + 'formatString: ' + d['fmt'])
        out.append(TAB * 2 + 'displayFolder: ' + d['pasta'])
        out.append(TAB * 2 + 'lineageTag: ' + tag(d['nome']))
        out.append('')
    out += [
        TAB + 'column Aux', TAB * 2 + 'dataType: string', TAB * 2 + 'isHidden',
        TAB * 2 + 'lineageTag: df45edae-4aac-48e7-8676-2a12654667fa',
        TAB * 2 + 'summarizeBy: none', TAB * 2 + 'isNameInferred', TAB * 2 + 'sourceColumn: [Aux]', '',
        TAB * 2 + 'annotation SummarizationSetBy = Automatic', '',
        TAB + "partition '%s' = calculated" % TABELA, TAB * 2 + 'mode: import',
        TAB * 2 + 'source = ROW("Aux", BLANK())', '',
        TAB + 'annotation PBI_Id = 151b8ba804144b89b5d9544597d655d0', '',
    ]
    return '\n'.join(out)


# -------------------------------------------------------------------- teste
# O motor não deixa redefinir, numa consulta, uma tabela que já existe no modelo aberto. Para testar
# as tabelas Químicos e Meses novas sem reabrir o .pbip, a cópia de teste troca o nome das duas.
TROCA = {TQ: "'QuiT'", TM: "'MesT'"}


def fonte_da_tabela(nome):
    """A expressão DAX da partição calculada de <nome>.tmdl."""
    linhas = io.open(TABELAS / (nome + '.tmdl'), encoding='utf-8').read().replace('\r\n', '\n').split('\n')
    i = next(k for k, l in enumerate(linhas) if l.strip() == 'source =')
    corpo = []
    for l in linhas[i + 1:]:
        if l.strip() and not l.startswith('\t\t\t'):
            break
        corpo.append(l)
    return '\n'.join(corpo).strip()


def teste(pasta):
    pasta = pathlib.Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    t = tmdl()
    for de, para in TROCA.items():
        t = t.replace(de, para)
    io.open(pasta / (TABELA + '.tmdl'), 'w', encoding='utf-8', newline='\n').write(t)
    defs = ['TABLE %s =\n%s' % (TROCA[TQ], fonte_da_tabela('Químicos')), 'TABLE %s =\n%s' % (TROCA[TM], fonte_da_tabela('Meses'))]
    visuais = [{'medida': NOME[k], 'x': x, 'y': y, 'w': w, 'h': h, 'z': z} for k, (x, y, w, h, z) in POS.items()]
    x, y, w, h, z = POS_DADOS
    visuais.append({'medida': 'HTML v2 Dados', 'x': x, 'y': y, 'w': w, 'h': h, 'z': z})
    json.dump({'defs': defs, 'tmdl': [str(pasta / (TABELA + '.tmdl'))], 'blocos': visuais,
               'seletor': dict(zip('xywh', SELETOR)), 'tabela_meses': TROCA[TM]},
              io.open(pasta / 'teste_qui.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('TESTE:', pasta / 'teste_qui.json')


if __name__ == '__main__':
    if sys.argv[1:2] == ['teste']:
        teste(sys.argv[2])
    else:
        io.open(DESTINO, 'w', encoding='utf-8', newline='\n').write(tmdl())
        print('ESCRITO:', DESTINO.name, '|', len(CONTAS), 'contas e', len(HTML), 'medidas HTML')
        for d in HTML:
            print('   %-22s %6d caracteres de DAX' % (d['nome'], len(d['dax'])))
