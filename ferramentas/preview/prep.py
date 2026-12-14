# -*- coding: utf-8 -*-
"""Converte os dados reais em texto pronto para o molde (lado do preview)."""
from estilo import *
import molde
import indicadores_op as IX
from dados import num, pct, pp, META_VOL, TETO_BLEND, TETO_PERDAS, DIAS_CHEIO, cor_vol, cor_teto

SETA_CIMA, SETA_BAIXO, TRACO = '&#9650;', '&#9660;', '&#8212;'
TXT_SIT = {'verde': 'Dentro da meta', 'amarelo': 'Atenção', 'vermelho': 'Abaixo da meta', 'cinza': 'Sem leitura'}


def seta(v):
    return SETA_CIMA if (v is not None and v >= 0) else SETA_BAIXO


def cor_var(v):
    """Volume: subir é bom (verde), cair é ruim (vermelho)."""
    return CINZA if v is None else (VERDE if v >= 0 else VERMELHO)


def cor_var_menos(v):
    """Blend e perdas: cair é bom."""
    return CINZA if v is None else (VERDE if v <= 0 else VERMELHO)


def pc(v):                                    # 0,173 -> '17,3%'
    return pct(v, 1, sinal=False)


def paineis(c):
    mes = c['mes']
    sit = cor_vol(mes['vol'])
    parcial = mes['dias'] < DIAS_CHEIO
    cab = molde.cabecalho({'ult': c['ult_txt']})
    meta = molde.card_meta({'meta': num(META_VOL), 'meta_ls': num(META_VOL / 86.4, 1)})
    ant = c['ant']
    vol = molde.card_volume({
        'rot': c['rot'], 'rot_ant': c['rot_ant'], 'vol': num(mes['vol']), 'ls': num(mes['ls'], 1),
        'ant': num(ant['vol']) if ant else TRACO, 'var_mes': pct(c['var_mes']) if c['var_mes'] is not None else TRACO,
        'cor_var': cor_var(c['var_mes']), 'seta_var': seta(c['var_mes']) if c['var_mes'] is not None else ''})
    sub = 'Meta &#8805; ' + num(META_VOL) + ' m&#179;/d'
    if parcial:
        sub += ' &#183; mês parcial, ' + str(mes['dias']) + ' dias'
    situacao = molde.card_situacao({
        'cor': COR[sit], 'icone': '&#10003;' if sit == 'verde' else '&#33;', 'texto': TXT_SIT[sit], 'sub': sub})

    # ------------------------------------------------------------ resumo do mês
    def linha(nome, meta_txt, valor, at, cor, var, cor_v):
        sem = at is None                      # sem leitura no mês: barra vazia e travessão
        return molde.linha_resumo({
            'nome': nome, 'meta': meta_txt, 'valor': valor, 'cor': COR[cor],
            'larg': '0' if sem else '%.0f' % (max(0.0, min(at / 1.3, 1.0)) * 100),
            'pct': TRACO if sem else '%.0f%%' % (at * 100), 'var': var, 'cor_var': cor_v})

    def razao(v, ref):
        return None if v is None else v / ref
    linhas = (
        linha('Clientes', 'Meta &#8805; ' + num(META_VOL) + ' m&#179;/d', num(mes['vol']) + ' m&#179;/d',
              c['at'], sit, (seta(c['var_mes']) + ' ' + pct(c['var_mes'])) if c['var_mes'] is not None else TRACO,
              cor_var(c['var_mes']))
        + linha('Blend', 'Teto &#8804; ' + pc(TETO_BLEND), pc(mes['blend']), razao(mes['blend'], TETO_BLEND),
                cor_teto(mes['blend'], TETO_BLEND),
                (seta(c['var_blend']) + ' ' + pp(c['var_blend'])) if c['var_blend'] is not None else TRACO, CLARO)
        + linha('Perdas', 'Teto &#8804; ' + pc(TETO_PERDAS), pc(mes['perdas']), razao(mes['perdas'], TETO_PERDAS),
                cor_teto(mes['perdas'], TETO_PERDAS),
                (seta(c['var_perdas']) + ' ' + pp(c['var_perdas'])) if c['var_perdas'] is not None else TRACO,
                cor_var_menos(c['var_perdas'])))
    res = molde.resumo({'rot': c['rot']}, linhas)

    # ---------------------------------------------------------------- histórico
    piso = min(h['vol'] for h in c['hist']) * 0.94
    faixa = max(max(h['vol'] for h in c['hist']) - piso, 0.0001)
    lh = ''
    for h in c['hist']:
        lh += molde.linha_historico({
            'rot': h['rot'], 'vol': num(h['vol']), 'ls': num(h['ls'], 1),
            'blend': pc(h['blend']), 'perdas': pc(h['perdas']), 'dias': str(h['dias']),
            'larg': '%.0f' % (55 + (h['vol'] - piso) / faixa * 45),
            'fundo': '#16304f' if h['foco'] else 'transparent',
            'cor_rot': BRANCO if h['foco'] else SEC,
            'cor_blend': COR[cor_teto(h['blend'], TETO_BLEND)], 'cor_perdas': COR[cor_teto(h['perdas'], TETO_PERDAS)],
            'cor_dias': AMARELO if h['dias'] < DIAS_CHEIO else SEC,
            'cor_var': cor_var(h['var']),
            'var': (seta(h['var']) + ' ' + pct(h['var'])) if h['var'] is not None else TRACO})
    hist = molde.historico({
        'contexto': str(len(c['hist'])) + ' meses', 'media': num(c['media']), 'media_ls': num(c['media'] / 86.4, 1),
        'min': num(c['min']['vol']), 'min_mes': c['min']['rot'],
        'max': num(c['max']['vol']), 'max_mes': c['max']['rot']}, lh)

    # --------------------------------------------------------------- diagnóstico
    d_meta = c['at'] - 1
    ld = ''.join(molde.linha_diagnostico(x) for x in [
        {'rotulo': 'Meta contratual', 'valor': num(META_VOL), 'lado': num(META_VOL / 86.4, 1) + ' L/s'},
        {'rotulo': 'Média dos últimos 7 dias', 'sub': 'até ' + mes['fim'].strftime('%d/%m'),
         'valor': num(c['w7']), 'lado': num(c['w7'] / 86.4, 1) + ' L/s'},
        {'rotulo': 'Média dos últimos 30 dias', 'sub': 'até ' + mes['fim'].strftime('%d/%m'),
         'valor': num(c['w30']), 'lado': num(c['w30'] / 86.4, 1) + ' L/s'},
        {'rotulo': 'Desvio vs. meta contratual', 'sub': c['rot'], 'unidade': False,
         'valor': seta(d_meta) + ' ' + pct(d_meta), 'cor': cor_var(d_meta)},
        {'rotulo': 'Maior mês do ano', 'sub': c['pico']['rot'], 'valor': num(c['pico']['vol']),
         'lado': num(c['pico']['vol'] / 86.4, 1) + ' L/s'},
        {'rotulo': 'Menor mês do ano', 'sub': c['vale']['rot'], 'valor': num(c['vale']['vol']),
         'lado': num(c['vale']['vol'] / 86.4, 1) + ' L/s'}])
    frase = ('Em <b style=\'color:#fff\'>' + c['rot'] + '</b>, o volume está <b style=\'color:' + COR[sit] + '\'>'
             + pct(abs(d_meta), 1, sinal=False) + (' acima' if d_meta >= 0 else ' abaixo') + '</b> da meta contratual. '
             + 'O blend ficou em <b style=\'color:' + COR[cor_teto(mes['blend'], TETO_BLEND)] + '\'>' + pc(mes['blend'])
             + '</b> (teto ' + pc(TETO_BLEND) + ') e as perdas em <b style=\'color:' + COR[cor_teto(mes['perdas'], TETO_PERDAS)]
             + '\'>' + pc(mes['perdas']) + '</b> (teto ' + pc(TETO_PERDAS) + ').')
    diag = molde.diagnostico({'contexto': 'mês ref. vs meta', 'frase': frase}, ld)

    # ----------------------------------------------------- blend e perdas por mês
    def mensal(titulo, chave, teto, rotulo):
        ms = c['meses']
        n = len(ms)
        topo = max([x[chave] for x in ms if x[chave] is not None] + [teto]) * 1.15
        gw = (molde.LARG_SVG - 16) / n
        bw = min(gw * 0.5, 54)
        col = ''
        for k, x in enumerate(ms):
            cx = 8 + (k + 0.5) * gw
            foco = x['i'] == c['foco']
            cor_mes, peso = (BRANCO if foco else SEC), ('700' if foco else '400')
            if x[chave] is None:               # mês sem leitura: só o nome do mês
                col += molde.coluna_vazia({'cx': '%.0f' % cx, 'mes': x['rot'], 'cor_mes': cor_mes, 'peso': peso})
                continue
            h = max(x[chave] / topo * molde.ALTO_PLOT, 1)
            y = molde.BASE_Y - h
            cor = COR[cor_teto(x[chave], teto)]
            col += molde.coluna_mes({
                'x': '%.0f' % (cx - bw / 2), 'y': '%.0f' % y, 'w': '%.0f' % bw, 'h': '%.0f' % h, 'cx': '%.0f' % cx,
                'yr': '%.0f' % (y - 7), 'cor': cor, 'op': '0.95' if foco else '0.5', 'txt': pc(x[chave]),
                'mes': x['rot'], 'cor_mes': cor_mes, 'peso': peso})
        ym = molde.BASE_Y - teto / topo * molde.ALTO_PLOT
        return molde.painel_mensal({
            'titulo': titulo, 'contexto': 'até ' + c['rot'] + ' &#183; ponderado pela vazão',
            'ym': '%.0f' % ym, 'yt': '%.0f' % (ym - 5), 'meta': rotulo + ' ' + pc(teto)}, col)

    return {'cabecalho': cab, 'meta': meta, 'volume': vol, 'situacao': situacao,
            'resumo': res, 'historico': hist, 'diagnostico': diag,
            'blend': mensal('BLEND POR MÊS', 'blend', TETO_BLEND, 'teto'),
            'perdas': mensal('PERDAS POR MÊS', 'perdas', TETO_PERDAS, 'teto')}
