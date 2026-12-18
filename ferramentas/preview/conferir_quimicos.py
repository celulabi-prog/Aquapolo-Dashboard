# -*- coding: utf-8 -*-
"""Números esperados da página Indicadores Químicos, direto da planilha (para conferir com o Power BI).

Refaz em Python as contas das medidas de 'Medidas Químicos': valor do mês ponderado pelo volume entregue
no dia (coluna Clientes L/s), zero fora, autonomia na última leitura até o fim do mês. A planilha só é lida.

    python conferir_quimicos.py "C:\\caminho\\Dados BI - Copia.xlsx"            # último mês com dado
    python conferir_quimicos.py "C:\\caminho\\Dados BI - Copia.xlsx" 2026-11    # outro mês
"""
import sys
import pandas as pd
import dados_op

ARQUIVO = r'G:\OME\Operacao\BI\Dados BI - Copia.xlsx'
TOTAL = 'Químicos (Kg/m³)'
META_TOTAL = 0.14                      # devolutiva de dezembro de 2026; 'Meta Consumo Unitário Total'
TOL = 0.10
# (nome na página, coluna de consumo, coluna de autonomia, alvo em dias): é a tabela 'Químicos' do modelo
QUIMICOS = [
    ('PAC', 'PAC (g/m³)', 'PAC (d)', 3), ('Soda', 'Soda (g/m³)', 'Soda (d)', 5),
    ('Hipoclorito', 'Hipoclorito (g/m³)', 'Hipoclorito (d)', 15), ('Ácido Cítrico', 'Cítrico (g/m³)', 'Cítrico (d)', 15),
    ('Purate', 'Purate (g/m³)', 'Purate (d)', 15), ('Ácido Sulfúrico', 'Sulfúrico (g/m³)', 'Sulfúrico (d)', 15),
    ('IK - 220', 'IK-220 (g/m³)', 'IK-220 (d)', 15), ('Vitec 5100', 'Vitec 5100 (g/m³)', 'Vitec 5100 (d)', 15)]


def serie(longa, coluna):
    s = longa[(longa['Indicador'] == coluna)].set_index('Data')['Valor']
    return s[s != 0]


def valor(longa, coluna, ini, fim, peso):
    """'Qu Valor': média ponderada pelo volume entregue no dia, só em dias com leitura do indicador."""
    s = serie(longa, coluna)
    w = s[(s.index >= ini) & (s.index <= fim)]
    p = peso.reindex(w.index).dropna()
    return float((w[p.index] * p).sum() / p.sum()) if len(p) and p.sum() else None


def f(v, c=1):
    return '—' if v is None or pd.isna(v) else dados_op.IX.br(v, c)


def main(arq, mes=None):
    longa = dados_op.ler(arq)
    peso = serie(longa, 'Clientes (L/s)')
    ult = serie(longa, TOTAL).index.max()
    ref = pd.Timestamp(mes + '-01') if mes else ult.replace(day=1)
    fim = min(ref + pd.offsets.MonthEnd(0), ult)
    ant_ini = ref - pd.DateOffset(months=1)
    ant_fim = ant_ini + pd.offsets.MonthEnd(0)
    ano_ini = pd.Timestamp(year=ref.year, month=1, day=1)
    print('Período: %s a %s | última leitura: %s' % (ref.strftime('%d/%m/%Y'), fim.strftime('%d/%m/%Y'), ult.strftime('%d/%m/%Y')))
    t, ta = valor(longa, TOTAL, ref, fim, peso), valor(longa, TOTAL, ant_ini, ant_fim, peso)
    print('\nConsumo unitário total: %s kg/m³ | mês anterior %s | meta < %s' % (f(t, 3), f(ta, 3), f(META_TOTAL, 2)))
    print('\n%-16s %9s %9s %9s %8s %8s | %8s %6s %-8s %s' % ('Químico', 'mês', 'mês ant.', 'ano', '7 d', '30 d', 'autonom.', 'alvo', 'status', 'término'))
    rows = []
    for nome, cc, ca, alvo in QUIMICOS:
        a = serie(longa, ca); a = a[a.index <= fim]
        d = a.index.max() if len(a) else None
        aut = float(a.loc[d]) if d is not None else None
        st = None if aut is None else ('verde' if aut >= alvo else 'amarelo' if aut >= alvo * (1 - TOL) else 'vermelho')
        c = serie(longa, cc); c = c[c.index <= fim]; dl = c.index.max() if len(c) else None
        c7 = valor(longa, cc, dl - pd.Timedelta(days=6), dl, peso) if dl is not None else None
        c30 = valor(longa, cc, dl - pd.Timedelta(days=29), dl, peso) if dl is not None else None
        rows.append((nome, aut, alvo))
        print('%-16s %9s %9s %9s %8s %8s | %8s %6s %-8s %s' % (
            nome, f(valor(longa, cc, ref, fim, peso)), f(valor(longa, cc, ant_ini, ant_fim, peso)),
            f(valor(longa, cc, ano_ini, fim, peso)), f(c7), f(c30), f(aut), alvo, st or '—',
            (d + pd.Timedelta(days=aut)).strftime('%d/%m/%Y') if d is not None else '—'))
    com = [r for r in rows if r[1] is not None]
    menor = min(com, key=lambda r: r[1])
    print('\nMenor autonomia: %s com %s dias (alvo > %s)' % (menor[0], f(menor[1]), menor[2]))
    print('Químicos abaixo do alvo: %d de %d' % (sum(1 for r in com if r[1] < r[2]), len(com)))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else ARQUIVO, sys.argv[2] if len(sys.argv) > 2 else None)
