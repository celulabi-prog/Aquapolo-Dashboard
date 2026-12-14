# -*- coding: utf-8 -*-
"""Medidas de apoio da página Volumes: mês em foco, metas e as contas sobre a tabela 'Volumes BI'."""
import indicadores_op as IX
import dados

T = "'Volumes BI'"
MES = "'Meses Volumes'[MesIdx]"
META_VOL = round(dados.META_VOL)                 # 26950 m³/d
TETO_BLEND = round(dados.TETO_BLEND, 4)          # 0,30
TETO_PERDAS = round(dados.TETO_PERDAS, 4)        # 0,18

MEDIDAS = []


def m(nome, doc, dax, pasta='Base', fmt=None):
    MEDIDAS.append({'nome': nome, 'doc': doc, 'dax': dax.strip(), 'pasta': pasta, 'fmt': fmt})


def media(coluna, cond):
    """Média simples dos dias (volume e vazão)."""
    return "CALCULATE (\n        AVERAGE ( %s[%s] ),\n        %s\n    )" % (T, coluna, cond)


def pond(coluna, cond):
    """Média ponderada pela vazão do dia: igual a somar (indicador × vazão) e dividir pela vazão somada.
    Dia sem leitura do indicador fica fora do numerador e do denominador."""
    c = "%s[%s]" % (T, coluna)
    v = "%s[Vazão L/s]" % T
    return ("CALCULATE (\n        DIVIDE (\n"
            "            SUMX ( %s, IF ( NOT ISBLANK ( %s ), %s * %s ) ),\n"
            "            SUMX ( %s, IF ( NOT ISBLANK ( %s ), %s ) )\n        ),\n        %s\n    )"
            % (T, c, c, v, T, c, v, cond))


def do_mes(idx):
    return "%s[MesIdx] = %s" % (T, idx)


# ---------------------------------------------------------------- metas
m('Vol Meta', 'Meta contratual de volume dos clientes (m³/d). A planilha não traz metas: o valor vem de ferramentas/preview/indicadores_op.py (26.950 m³/d).',
  str(META_VOL), fmt='#,0')
m('Vol Teto Blend', 'Teto do Blend (fração). Vem de indicadores_op.py.', str(TETO_BLEND), fmt='0.0%')
m('Vol Teto Perdas', 'Teto das Perdas (fração). Vem de indicadores_op.py.', str(TETO_PERDAS), fmt='0.0%')

# --------------------------------------------------------------- mês em foco
m('Vol Mês Idx', 'Mês em foco (ano × 12 + mês). Sem escolha no seletor, usa o último mês COMPLETO da planilha: um mês pela metade distorceria a comparação com a meta e com os meses cheios.', """
VAR _escolhido = ISCROSSFILTERED ( 'Meses Volumes' )
VAR _sel = MAX ( 'Meses Volumes'[MesIdx] )
VAR _ult = CALCULATE ( MAX ( 'Volumes BI'[Data] ), ALL ( 'Volumes BI' ) )
VAR _idx = YEAR ( _ult ) * 12 + MONTH ( _ult )
VAR _fechado = _ult = EOMONTH ( _ult, 0 )
RETURN
    IF ( _escolhido, _sel, IF ( _fechado, _idx, _idx - 1 ) )
""", fmt='0')

for nome, doc, col, ag, k in [
        ('Vol do Mês', 'Volume médio diário (m³/d) dos clientes no mês em foco.', 'Volume m³/d', media, 0),
        ('Vol Mês Anterior', 'Volume médio diário (m³/d) no mês anterior ao mês em foco.', 'Volume m³/d', media, 1)]:
    m(nome, doc, "VAR _i = [Vol Mês Idx]%s\nRETURN\n    %s" % (' - 1' if k else '', ag(col, do_mes('_i'))), fmt='#,0')

m('Vol Vazão do Mês', 'Vazão média (L/s) dos clientes no mês em foco.',
  "VAR _i = [Vol Mês Idx]\nRETURN\n    " + media('Vazão L/s', do_mes('_i')), fmt='#,0.0')

for nome, col, tx in [('Blend', 'Blend', 'do Blend'), ('Perdas', 'Perdas', 'das Perdas')]:
    m('Vol %s do Mês' % nome, 'Média %s no mês em foco, ponderada pela vazão do dia (fração).' % tx,
      "VAR _i = [Vol Mês Idx]\nRETURN\n    " + pond(col, do_mes('_i')), fmt='0.0%')
    m('Vol %s Mês Anterior' % nome, 'Média %s no mês anterior ao mês em foco, ponderada pela vazão do dia (fração).' % tx,
      "VAR _i = [Vol Mês Idx] - 1\nRETURN\n    " + pond(col, do_mes('_i')), fmt='0.0%')

m('Vol Dias do Mês', 'Dias com leitura de vazão no mês em foco.',
  "VAR _i = [Vol Mês Idx]\nRETURN\n    CALCULATE ( COUNTROWS ( 'Volumes BI' ), " + do_mes('_i') + " )", fmt='0')

m('Vol Última Data', 'Última data com leitura dentro do mês em foco.',
  "VAR _i = [Vol Mês Idx]\nRETURN\n    CALCULATE ( MAX ( 'Volumes BI'[Data] ), " + do_mes('_i') + " )", fmt='Short Date')

for dias in (7, 30):
    m('Vol Média %dd' % dias, 'Volume médio (m³/d) dos últimos %d dias, até a última leitura do mês em foco.' % dias, """
VAR _fim = [Vol Última Data]
RETURN
    CALCULATE (
        AVERAGE ( 'Volumes BI'[Volume m³/d] ),
        'Volumes BI'[Data] > _fim - %d,
        'Volumes BI'[Data] <= _fim
    )
""" % dias, fmt='#,0')

print('medidas de apoio:', len(MEDIDAS))
