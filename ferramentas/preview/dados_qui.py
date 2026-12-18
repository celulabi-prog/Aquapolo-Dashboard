# -*- coding: utf-8 -*-
"""Refaz em Python (pandas) as contas das medidas 'Qui ...' da página Indicadores Químicos,
direto na planilha, para conferir os números do Power BI. A planilha só é lida.

    python dados_qui.py                       # o último mês com leitura
    python dados_qui.py 2026-11               # outro mês
    python dados_qui.py 2026-11 "C:\\caminho\\Dados BI - Copia.xlsx"

As regras são as de gerar_qui.py (mexeu numa, mexa na outra):
  dia com leitura   o consumo total (Químicos (Kg/m³)) é diferente de zero e o dia já passou
  consumo total     média dos dias com leitura, ponderada pelo volume dos clientes
  consumo do químico  a mesma média ponderada, com os dias de consumo zero e os negativos; ficam de
                    fora só os picos acima de FATOR_PICO vezes a mediana dos dias positivos do químico
  autonomia         a última leitura positiva do mês, até o último dia com leitura de químicos
"""
import io, pathlib, re, sys
import pandas as pd
import indicadores_op as IX
import dados_op

REPO = pathlib.Path(__file__).resolve().parents[2]
TABELA_QUIMICOS = REPO / 'Dashboard - Aquapolo.SemanticModel' / 'definition' / 'tables' / 'Químicos.tmdl'
QUIM = next(i for i in IX.CONSUMO if i['k'] == 'quimicos')
TOTAL, PESO, META_TOTAL = QUIM['coluna'], IX.PESO, QUIM['meta_max']
FATOR_PICO = 50          # o mesmo de gerar_qui.py


def quimicos():
    """As linhas da tabela Químicos do modelo: (ordem, nome, coluna de consumo, coluna de autonomia, alvo)."""
    txt = io.open(TABELA_QUIMICOS, encoding='utf-8').read()
    linhas = re.findall(r'\{\s*(\d+),\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*([\d.]+)\s*\}', txt)
    return [dict(ordem=int(o), nome=n, consumo=c, autonomia=a, alvo=float(al)) for o, n, c, a, al in linhas]


def ponderada(v, peso):
    """Soma de valor x volume dividida pela soma do volume, nos dias em que há os dois."""
    p = peso.reindex(v.index).dropna()
    return float((v[p.index] * p).sum() / p.sum()) if len(p) and p.sum() else None


def situacao(v, alvo):
    if v is None:
        return 'sem leitura'
    return 'acima do alvo' if v > alvo else ('atenção' if v >= alvo * (1 - IX.TOLERANCIA) else 'abaixo do alvo')


def calcular(longa, mes=None, hoje=None):
    hoje = pd.Timestamp(hoje).normalize() if hoje is not None else pd.Timestamp.now().normalize()
    longa = longa[longa['Data'] <= hoje]
    serie = lambda col: longa[longa['Indicador'] == col].set_index('Data')['Valor'].sort_index()
    total, peso = serie(TOTAL), serie(PESO)
    total = total[total != 0]                                   # os dias com leitura
    ini = pd.Timestamp(mes + '-01') if mes else total.index.max().replace(day=1)
    no_mes = lambda s, i=None: s[(s.index >= (i or ini)) & (s.index < (i or ini) + pd.offsets.MonthBegin(1))]
    fim = no_mes(total).index.max()
    ant = ini - pd.offsets.MonthBegin(1)
    ate_fim = lambda s, de: s[(s.index >= de) & (s.index <= fim)]
    r = {'ini': ini, 'fim': fim, 'dias': len(no_mes(total)),
         'total': ponderada(ate_fim(total, ini), peso), 'total_ant': ponderada(no_mes(total, ant), peso),
         'total_ano': ponderada(ate_fim(total, ini.replace(month=1)), peso), 'quimicos': []}
    for q in quimicos():
        c = serie(q['consumo'])
        limite = FATOR_PICO * c[c > 0].median()
        c = c[c.index.isin(total.index)]                        # só os dias com leitura
        vale = c if pd.isna(limite) else c[c.abs() <= limite]
        a = serie(q['autonomia'])
        a = a[a > 0]
        am, aa = ate_fim(a, ini), no_mes(a, ant)
        v = float(am.iloc[-1]) if len(am) else None
        r['quimicos'].append(dict(
            q, mes=ponderada(ate_fim(vale, ini), peso), ant=ponderada(no_mes(vale, ant), peso),
            ano=ponderada(ate_fim(vale, ini.replace(month=1)), peso), picos=len(ate_fim(c, ini)) - len(ate_fim(vale, ini)),
            aut=v, aut_data=am.index[-1] if len(am) else None, aut_min=float(am.min()) if len(am) else None,
            aut_ant=float(aa.iloc[-1]) if len(aa) else None, situacao=situacao(v, q['alvo'])))
    return r


if __name__ == '__main__':
    arg = sys.argv[1:]
    r = calcular(dados_op.ler(arg[1]) if len(arg) > 1 else dados_op.ler(), arg[0] if arg else None)
    n = dados_op.num
    print('Mês exibido: %s a %s (%d dias com leitura)' % (r['ini'].strftime('%d/%m/%Y'), r['fim'].strftime('%d/%m/%Y'), r['dias']))
    print('Consumo unitário total: %s kg/m³ | mês anterior %s | acumulado do ano %s | meta ≤ %s'
          % (n(r['total'], 3), n(r['total_ant'], 3), n(r['total_ano'], 3), n(META_TOTAL, 2)))
    print('%-16s %9s %9s %9s %6s | %9s %6s %9s %9s  %s' % ('Químico', 'g/m³ mês', 'anterior', 'ano', 'picos',
                                                           'autonomia', 'alvo', 'mínima', 'anterior', 'situação'))
    for q in r['quimicos']:
        print('%-16s %9s %9s %9s %6d | %9s %6s %9s %9s  %s' % (
            q['nome'], n(q['mes'], 1), n(q['ant'], 1), n(q['ano'], 1), q['picos'], n(q['aut'], 1), n(q['alvo']),
            n(q['aut_min'], 1), n(q['aut_ant'], 1), q['situacao']))
