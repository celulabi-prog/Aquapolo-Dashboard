# -*- coding: utf-8 -*-
"""Refaz em Python as contas das medidas 'Vol ...', para o preview.

Espelha o que o Power BI faz com a planilha: a tabela 'Volumes BI' (a consulta M) e as
medidas DAX de 'Medidas Volumes'. A planilha só é lida, nunca gravada.

    python dados.py                        # números do mês em foco
    python dados.py "C:\\caminho\\planilha.xlsx" 2026-11
"""
import sys
import pandas as pd
import indicadores_op as IX

ARQUIVO = r'G:\OME\Operacao\BI\Dados BI - Copia.xlsx'    # o mesmo do parâmetro ArquivoVolumesBI
ABA = 'Dados BI'
MES_PT = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
COLUNAS = {'Clientes (L/s)': 'ls', 'Blend %': 'blend', 'Perdas %': 'perdas'}
DIAS_CHEIO = 25            # mês com menos dias que isso é "parcial"

# As metas saem do cadastro do painel operacional (a planilha não traz metas).
_ind = {i['k']: i for i in IX.VOLUMES}
META_VOL = _ind['clientes']['meta_min'] * 86.4          # 26.950 m³/d
TETO_BLEND = _ind['blend']['meta_max'] / 100.0           # 30%
TETO_PERDAS = _ind['perdas']['meta_max'] / 100.0         # 18%


def rot(i):
    return '%s/%02d' % (MES_PT[(i - 1) % 12], ((i - 1) // 12) % 100)


def num(v, casas=0):
    return '—' if v is None or pd.isna(v) else IX.br(v, casas)


def pct(v, casas=1, sinal=True):
    if v is None or pd.isna(v):
        return '—'
    return (('%+.*f' if sinal else '%.*f') % (casas, v * 100)).replace('.', ',') + '%'


def pp(v):
    if v is None or pd.isna(v):
        return '—'
    return ('%+.1f' % (v * 100)).replace('.', ',') + ' p.p.'


def ler(arquivo=ARQUIVO):
    """A consulta M da tabela 'Volumes BI': um dia por linha, só dia com vazão; zero é 'sem leitura'."""
    bruto = pd.read_excel(arquivo, sheet_name=ABA, header=None)
    nomes = [str(c).strip() for c in bruto.iloc[1]]
    t = bruto.iloc[2:].copy()
    t.columns = ['Data'] + nomes[1:]
    t = t[['Data'] + list(COLUNAS)].rename(columns=COLUNAS)
    for c in COLUNAS.values():
        t[c] = pd.to_numeric(t[c], errors='coerce').where(lambda s: s != 0)
    t['Data'] = pd.to_datetime(t['Data'], errors='coerce')
    t = t[t['Data'].notna() & t['ls'].notna()].copy()
    t['vol'] = t['ls'] * 86.4
    t['mes'] = t['Data'].dt.year * 12 + t['Data'].dt.month
    return t.reset_index(drop=True)


def _pond(w, col):
    w = w[w[col].notna()]
    return float((w[col] * w['ls']).sum() / w['ls'].sum()) if len(w) else None


def mes(t, i):
    w = t[t['mes'] == i]
    if not len(w):
        return None
    return {'vol': float(w['vol'].mean()), 'ls': float(w['ls'].mean()), 'blend': _pond(w, 'blend'),
            'perdas': _pond(w, 'perdas'), 'dias': len(w), 'fim': w['Data'].max()}


def mes_foco(t, escolhido=None):
    """'Vol Mês Idx': o mês escolhido ou, sem escolha, o último mês COMPLETO."""
    if escolhido is not None:
        return escolhido
    ult = t['Data'].max()
    idx = ult.year * 12 + ult.month
    return idx if ult == ult + pd.offsets.MonthEnd(0) else idx - 1


def cor_vol(v):
    return IX.cor_de(v, META_VOL, None, 'maior', 'verde', 'amarelo', 'vermelho', 'cinza')


def cor_teto(v, teto):
    return IX.cor_de(v, None, teto, 'menor', 'verde', 'amarelo', 'vermelho', 'cinza')


def calcular(arquivo=ARQUIVO, escolhido=None):
    t = ler(arquivo)
    foco = mes_foco(t, escolhido)
    m = {i: mes(t, i) for i in sorted(t['mes'].unique())}
    c = m[foco]
    ant = m.get(foco - 1)
    ult_geral = t['Data'].max()

    def var_vol(i):
        a, b = m.get(i), m.get(i - 1)
        return (a['vol'] / b['vol'] - 1) if a and b and b['vol'] else None

    def var_pp(i, k):
        a, b = m.get(i), m.get(i - 1)
        return (a[k] - b[k]) if a and b and a[k] is not None and b[k] is not None else None

    hist = []
    for i in range(foco - 12, foco + 1):
        if i in m:
            hist.append({'i': i, 'rot': rot(i), **m[i], 'var': var_vol(i), 'foco': i == foco,
                         'ant': m[i - 1]['vol'] if i - 1 in m else None})      # volume do mês anterior, para a aba do mês
    cheios = [h for h in hist if h['dias'] >= DIAS_CHEIO]
    fim = c['fim']
    w7 = t[(t['Data'] > fim - pd.Timedelta(days=7)) & (t['Data'] <= fim)]['vol'].mean()
    w30 = t[(t['Data'] > fim - pd.Timedelta(days=30)) & (t['Data'] <= fim)]['vol'].mean()
    # maior e menor mês só do ano do mês em foco (mesma regra do DAX: INT((MesIdx - 1) / 12))
    todos_cheios = [{'rot': rot(i), 'vol': x['vol']} for i, x in m.items()
                    if x['dias'] >= DIAS_CHEIO and (i - 1) // 12 == (foco - 1) // 12]
    pico = max(todos_cheios, key=lambda x: x['vol'])
    vale = min(todos_cheios, key=lambda x: x['vol'])

    return {
        'foco': foco, 'escolhido': escolhido is not None, 'rot': rot(foco), 'rot_ant': rot(foco - 1), 'ult': ult_geral,
        'ult_txt': ult_geral.strftime('%d/%m/%Y'),
        'mes': c, 'ant': ant, 'var_mes': var_vol(foco),
        'var_blend': var_pp(foco, 'blend'), 'var_perdas': var_pp(foco, 'perdas'),
        'at': c['vol'] / META_VOL, 'hist': hist,
        'media': sum(h['vol'] for h in cheios) / len(cheios) if cheios else None,
        'min': min(cheios, key=lambda h: h['vol']) if cheios else None,
        'max': max(cheios, key=lambda h: h['vol']) if cheios else None,
        'w7': w7, 'w30': w30, 'pico': pico, 'vale': vale,
        # 'ant': o mês anterior (None se a planilha não o tem), para a aba de cada coluna do mês a mês
        'meses': [{'i': i, 'rot': rot(i), **x, 'ant': m.get(i - 1)} for i, x in m.items() if i <= foco][-13:],
    }


if __name__ == '__main__':
    arq = sys.argv[1] if len(sys.argv) > 1 else ARQUIVO
    esc = None
    if len(sys.argv) > 2:
        a, mm = sys.argv[2].split('-')
        esc = int(a) * 12 + int(mm)
    c = calcular(arq, esc)
    print('mês em foco:', c['rot'], '| última leitura:', c['ult_txt'], '| dias no mês:', c['mes']['dias'])
    print('volume %s m³/d  %s L/s | vs %s: %s' % (num(c['mes']['vol']), num(c['mes']['ls'], 1), c['rot_ant'], pct(c['var_mes'])))
    print('meta %s  atingimento %s' % (num(META_VOL), pct(c['at'] - 1)))
    print('blend %s  perdas %s' % (pct(c['mes']['blend'], sinal=False), pct(c['mes']['perdas'], sinal=False)))
    print('7d %s  30d %s' % (num(c['w7']), num(c['w30'])))
    print('pico %s (%s) | menor %s (%s)' % (num(c['pico']['vol']), c['pico']['rot'], num(c['vale']['vol']), c['vale']['rot']))
    for h in c['hist']:
        print(' ', h['rot'], num(h['vol']), num(h['ls'], 1), pct(h['blend'], sinal=False), pct(h['perdas'], sinal=False), h['dias'], pct(h['var']))
