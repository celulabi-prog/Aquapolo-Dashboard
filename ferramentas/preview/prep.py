# -*- coding: utf-8 -*-
"""Converte os dados reais em texto pronto para o molde (lado do preview).

Espelha gerar.py: toda regra de apresentação daqui (situação em letra, variação com seta e
palavra, cores, posição das abas) existe lá em DAX. Mexeu num, mexa no outro. As contas
(volume, Blend, Perdas, médias) ficam em dados.py e em apoio.py.
"""
import pandas as pd
from estilo import *
import molde
import molde_v2 as M
import prep_v2 as P2
import indicadores_op as IX
from dados import num, rot, META_VOL, TETO_BLEND, TETO_PERDAS, DIAS_CHEIO

TRACO = molde.TRACO
M3D = ' ' + molde.M3D
IND = {i['k']: i for i in IX.VOLUMES}
ABAIXO = 'Abaixo da meta'            # como a página chama o volume fora da meta
W_SIT = 160


def nulo(v):
    return v is None or pd.isna(v)


def pc(v):
    """0,173 -> '17,3%'. No DAX: FORMAT ( v, "0.0%", "pt-BR" ); sem leitura vira travessão."""
    return TRACO if nulo(v) else IX.br(v * 100, 1) + '%'


def da_meta(v, ref):
    """O valor sobre a meta, em % inteiro."""
    return TRACO if nulo(v) else IX.br(v / ref * 100, 0) + '% da meta'


# ---------------------------------------------------------------- situação
def sit_piso(v, ref):
    return 'n' if nulo(v) else IX.cor_de(v, ref, None, 'maior', 'd', 'a', 'f', 'n')


def sit_teto(v, ref):
    return 'n' if nulo(v) else IX.cor_de(v, None, ref, 'menor', 'd', 'a', 'f', 'n')


def cor_sit(s, calmo=SEC, dentro=DENTRO):
    return {'f': FORA, 'a': ATENCAO, 'd': dentro}.get(s, calmo)


def txt_sit(s, fora=IX.SITUACAO[2]):
    return {'d': IX.SITUACAO[0], 'a': IX.SITUACAO[1], 'f': fora}.get(s, IX.SITUACAO[3])


def marca(s):
    return M.MARCA.get(s, M.MARCA['s'])


def borda_sit(s):
    return cor_sit(s) if s in 'af' else LINHA


def fundo_sit(s, calmo=PAINEL):
    return molde.TINTA_SIT.get(s, calmo)


# ---------------------------------------------------------------- variação
def com_sinal(d, casas, zero):
    """FORMAT ( d, "+0.0;-0.0;0.0" ): o zero sai sem sinal."""
    return zero if d == 0 else ('+' if d > 0 else '-') + IX.br(abs(d), casas)


def var_txt(dl, pct):
    """O número da variação, arredondado na casa que aparece. dl: fração (pct) ou pontos (p.p.)."""
    dr = P2.arred(dl, 3 if pct else 1)
    return dr, (com_sinal(dr * 100, 1, '0,0') + '%') if pct else (com_sinal(dr, 1, '0,0') + ' p.p.')


def variacao(dl, pct, sentido, forma):
    """Seta, número e palavra. Quem chama trata o caso sem mês anterior (dl None)."""
    dr, txt = var_txt(dl, pct)
    if dr == 0:
        return M.variacao({'seta': 'M3 8h10', 'var': txt, 'rot': ''}, forma)
    boa = (dr < 0) if sentido == 'menor' else (dr > 0)
    palavra = '' if sentido is None else ('melhorou' if boa else 'piorou')
    return M.variacao({'seta': M.SETA['+' if dr > 0 else '-'], 'var': txt, 'rot': palavra}, forma)


def var_vol(v, a):
    """Variação do volume, em fração. Só existe se o mês anterior tem volume."""
    return None if nulo(v) or nulo(a) or a == 0 else (v - a) / a


def var_pp(v, a):
    """Variação de Blend e Perdas, em pontos. Só existe se os dois meses têm leitura."""
    return None if nulo(v) or nulo(a) else (v - a) * 100


def medidor(k, v, ref, s, W):
    """O medidor da v2. Ele quer o valor na unidade do cadastro; como só a razão sobre a meta
    importa, entra o valor na proporção da meta do cadastro."""
    ind = IND[k]
    return P2.medidor(None if nulo(v) else v / ref * IX.referencia(ind), ind, s, W)


def paineis(c):
    mes, ant = c['mes'], c['ant']
    foco = c['foco']
    r, r_ant = c['rot'], c['rot_ant']
    vol = mes['vol']
    s_vol = sit_piso(vol, META_VOL)
    v_ant = ant['vol'] if ant else None

    # --------------------------------------------------------------- cabeçalho
    ini = pd.Timestamp(year=(foco - 1) // 12, month=(foco - 1) % 12 + 1, day=1)
    fim = mes['fim']
    periodo = molde.periodo({
        'rotulo': 'Período exibido' + molde.PONTO + r,
        'valor': ini.strftime('%d/%m') + ' a ' + fim.strftime('%d/%m'),
        'completo': ini.strftime('%d/%m/%Y') + ' a ' + fim.strftime('%d/%m/%Y') + molde.PONTO + str(mes['dias']) + ' dias com leitura',
        'nota': ('Mês escolhido no seletor.' if c['escolhido'] else 'Sem escolha no seletor: vale o último mês completo.')
                + (' Mês parcial.' if mes['dias'] < DIAS_CHEIO else '')
                + '<br>Última leitura de vazão na planilha: ' + c['ult_txt'] + '.'})

    # ----------------------------------------------------------------- cartões
    meta = molde.card_meta({'meta': num(META_VOL), 'meta_ls': num(META_VOL / 86.4, 1)})
    dl = var_vol(vol, v_ant)
    volume = molde.card_volume({
        'rot': r, 'rot_ant': r_ant, 'vol': num(vol), 'ls': num(mes['ls'], 1),
        'variacao': variacao(dl, True, 'maior', 'heroi') if dl is not None else molde.SEM_ANT_CARTAO,
        'ant': ('volume anterior ' + num(v_ant) + M3D) if dl is not None else '&nbsp;'})
    situacao = molde.card_situacao({
        'borda': borda_sit(s_vol), 'fundo': fundo_sit(s_vol), 'cor': cor_sit(s_vol), 'marca': marca(s_vol),
        'texto': txt_sit(s_vol, ABAIXO), 'meta': 'Meta &#8805; ' + num(META_VOL) + M3D,
        'parcial': ('<br>Mês parcial: %d dias com leitura' % mes['dias']) if mes['dias'] < DIAS_CHEIO else '',
        'pct': da_meta(vol, META_VOL), 'medidor': medidor('clientes', vol, META_VOL, s_vol, W_SIT)})

    # ------------------------------------------------------------ resumo do mês
    def linha_resumo(n, k, v, a, ref, pct):
        ind = IND[k]
        s = sit_piso(v, ref) if pct else sit_teto(v, ref)
        d = var_vol(v, a) if pct else var_pp(v, a)
        val = (lambda x: TRACO if nulo(x) else num(x)) if pct else pc
        meta_txt = ('&#8805; ' if pct else '&#8804; ') + val(ref)
        onde = 'left:12px;margin:3px 0;' + ('top:100%' if n == 1 else 'bottom:100%')
        dica = M.dica({'nome': ind['nome'], 'unidade': molde.M3D if pct else '', 'meta': meta_txt, 'cor': cor_sit(s),
                       'situacao': txt_sit(s, ABAIXO if pct else IX.SITUACAO[2]), 'periodo': r,
                       'pct': TRACO if nulo(v) else IX.br(v / ref * 100, 0) + '%',
                       'valor': val(v), 'ant': val(a), 'ant_periodo': r_ant}, onde)
        return molde.linha_resumo({
            'borda': cor_sit(s) if s in 'af' else 'transparent', 'fundo': fundo_sit(s, 'transparent'),
            'marca': marca(s), 'nome': ind['nome'], 'meta': ('Meta ' if pct else 'Teto ') + meta_txt + (M3D if pct else ''),
            'valor': val(v), 'unidade': M3D if pct else '', 'cor_valor': cor_sit(s, TEXTO, TEXTO),
            'pct': da_meta(v, ref), 'cor_pct': cor_sit(s, SEC, CLARO), 'medidor': medidor(k, v, ref, s, W_MED),
            'variacao': variacao(d, pct, IX.sentido(ind), 'linha') if d is not None else molde.SEM_ANT_LINHA, 'dica': dica})

    res = molde.resumo({'rot': r}, (
        linha_resumo(1, 'clientes', vol, v_ant, META_VOL, True)
        + linha_resumo(2, 'blend', mes['blend'], ant['blend'] if ant else None, TETO_BLEND, False)
        + linha_resumo(3, 'perdas', mes['perdas'], ant['perdas'] if ant else None, TETO_PERDAS, False)))

    # ---------------------------------------------------------------- histórico
    piso = min(h['vol'] for h in c['hist']) * 0.94
    faixa = max(max(h['vol'] for h in c['hist']) - piso, 0.0001)
    lh = ''
    for pos, h in enumerate(c['hist']):
        s = sit_piso(h['vol'], META_VOL)
        d = var_vol(h['vol'], h['ant'])
        dias = str(h['dias'])
        aba = molde.aba(
            {'titulo': h['rot'], 'sub': dias + ' dias com leitura' + (molde.PONTO + 'mês parcial' if h['dias'] < DIAS_CHEIO else ''),
             'cor': cor_sit(s), 'situacao': txt_sit(s, ABAIXO)},
            'left:12px;margin:3px 0;' + ('top:100%' if pos < ABRE_ABAIXO else 'bottom:100%'),
            molde.celula('Volume', num(h['vol']) + M3D, da_meta(h['vol'], META_VOL))
            + molde.celula('Vazão', num(h['ls'], 1) + ' L/s')
            + molde.celula('Em ' + rot(h['i'] - 1), (num(h['ant']) + M3D) if d is not None else TRACO,
                           var_txt(d, True)[1] if d is not None else TRACO)
            + molde.celula('Blend', pc(h['blend']), da_meta(h['blend'], TETO_BLEND))
            + molde.celula('Perdas', pc(h['perdas']), da_meta(h['perdas'], TETO_PERDAS)))
        lh += molde.linha_historico({
            'borda': AZUL if h['foco'] else 'transparent', 'fundo': molde.TINTA_FOCO if h['foco'] else 'transparent',
            'marca': marca(s), 'rot': h['rot'], 'cor_rot': TEXTO if h['foco'] else CLARO,
            'peso': '700' if h['foco'] else '400',
            'larg': IX.br(55 + (h['vol'] - piso) / faixa * 45, 0),
            'vol': num(h['vol']), 'ls': num(h['ls'], 1),
            'blend': pc(h['blend']), 'cor_blend': cor_sit(sit_teto(h['blend'], TETO_BLEND), SEC, TEXTO),
            'perdas': pc(h['perdas']), 'cor_perdas': cor_sit(sit_teto(h['perdas'], TETO_PERDAS), SEC, TEXTO),
            'dias': molde.parcial(dias) if h['dias'] < DIAS_CHEIO else dias,
            'variacao': variacao(d, True, None, 'linha') if d is not None else molde.SEM_VAR, 'dica': aba})
    n = len(c['hist'])
    hist = molde.historico({
        'contexto': str(n) + (' mês' if n == 1 else ' meses') + ' até ' + r,
        'media': num(c['media']), 'media_ls': num(c['media'] / 86.4, 1) if c['media'] else '',
        'min': num(c['min']['vol']) if c['min'] else '', 'min_mes': c['min']['rot'] if c['min'] else '',
        'max': num(c['max']['vol']) if c['max'] else '', 'max_mes': c['max']['rot'] if c['max'] else ''}, lh)

    # --------------------------------------------------------------- diagnóstico
    d_meta = c['at'] - 1
    ate = 'até ' + fim.strftime('%d/%m')
    ld = ''.join(molde.linha_diagnostico(x) for x in [
        {'rotulo': 'Meta contratual', 'valor': num(META_VOL), 'lado': num(META_VOL / 86.4, 1) + ' L/s'},
        {'rotulo': 'Média dos últimos 7 dias', 'sub': ate, 'valor': num(c['w7']), 'lado': num(c['w7'] / 86.4, 1) + ' L/s'},
        {'rotulo': 'Média dos últimos 30 dias', 'sub': ate, 'valor': num(c['w30']), 'lado': num(c['w30'] / 86.4, 1) + ' L/s'},
        {'rotulo': 'Desvio contra a meta contratual', 'sub': r, 'unidade': False,
         'valor': ('+' if d_meta >= 0 else '-') + IX.br(abs(d_meta) * 100, 1) + '%', 'cor': cor_sit(s_vol),
         'lado': 'acima da meta' if d_meta >= 0 else 'abaixo da meta'},
        {'rotulo': 'Maior mês do ano', 'sub': c['pico']['rot'], 'valor': num(c['pico']['vol']),
         'lado': num(c['pico']['vol'] / 86.4, 1) + ' L/s'},
        {'rotulo': 'Menor mês do ano', 'sub': c['vale']['rot'], 'valor': num(c['vale']['vol']),
         'lado': num(c['vale']['vol'] / 86.4, 1) + ' L/s'}])
    frase = ('Em ' + molde.forte(r) + ', o volume está '
             + molde.forte(pc(abs(d_meta)) + (' acima' if d_meta >= 0 else ' abaixo'), cor_sit(s_vol))
             + ' da meta contratual. O Blend ficou em ' + molde.forte(pc(mes['blend']), cor_sit(sit_teto(mes['blend'], TETO_BLEND)))
             + ' (teto ' + pc(TETO_BLEND) + ') e as Perdas em '
             + molde.forte(pc(mes['perdas']), cor_sit(sit_teto(mes['perdas'], TETO_PERDAS))) + ' (teto ' + pc(TETO_PERDAS) + ').')
    diag = molde.diagnostico({'contexto': r + ' contra a meta', 'frase': frase}, ld)

    # ----------------------------------------------------- Blend e Perdas por mês
    def mensal(nome, chave, teto):
        ms = c['meses']
        qtd = len(ms)
        topo = max([x[chave] for x in ms if not nulo(x[chave])] + [teto]) * 1.15
        col = ''
        for pos, x in enumerate(ms):
            v = x[chave]
            a = x['ant'][chave] if x['ant'] else None
            em_foco = x['i'] == foco
            s = sit_teto(v, teto)
            d = var_pp(v, a)
            aba = molde.aba(
                {'titulo': nome + molde.PONTO + x['rot'], 'sub': '', 'cor': cor_sit(s), 'situacao': txt_sit(s)},
                'top:4px;' + ('left:100%;margin-left:4px' if pos * 2 < qtd else 'right:100%;margin-right:4px'),
                molde.celula('Média do mês', pc(v), da_meta(v, teto))
                + molde.celula('Em ' + rot(x['i'] - 1), pc(a), var_txt(d, False)[1] if d is not None else TRACO))
            base = {'mes': x['rot'], 'cor_mes': TEXTO if em_foco else SEC, 'peso': '700' if em_foco else '400', 'dica': aba}
            if nulo(v):                        # mês sem leitura: só o nome do mês
                col += molde.coluna_vazia(base)
                continue
            col += molde.coluna_mes(dict(
                base, txt=pc(v), cor_txt=cor_sit(s) if s in 'af' else (TEXTO if em_foco else CLARO),
                h=M.r1(max(v / topo * ALTO_PLOT, 1)), cor=cor_sit(s), op='1' if em_foco else '0.45'))
        return molde.painel_mensal({
            'titulo': nome + ' por mês', 'contexto': 'até ' + r + molde.PONTO + 'ponderado pela vazão',
            'teto': pc(teto), 'yt': M.r1(molde.BASE_TETO + teto / topo * ALTO_PLOT)}, col)

    # ------------------------------------------------------ faixa de situação
    sits = [s_vol, sit_teto(mes['blend'], TETO_BLEND), sit_teto(mes['perdas'], TETO_PERDAS)]

    def contador(forma, rotulo, cor):
        qtd = sits.count('n' if forma == 's' else forma)
        apag = forma == 's'
        zero = qtd == 0
        cn = cor if forma in 'af' else (SEC if apag else TEXTO)
        return M.contador(M.marca_cont(forma, TRAC if zero else cor),
                          {'n': str(qtd), 'cor_n': TRAC if zero else cn, 'rotulo': rotulo,
                           'cor_r': SEC if (zero or apag) else TEXTO, 'peso': '700' if forma == 'f' else '600'})

    faixa_sit = molde.faixa({'rot': r, 'total': str(len(sits))},
                            contador('f', 'fora da meta', FORA) + contador('a', 'em atenção', ATENCAO)
                            + contador('d', 'dentro da meta', DENTRO) + contador('s', 'sem leitura', SEC))

    return {'periodo': periodo, 'meta': meta, 'volume': volume, 'situacao': situacao,
            'resumo': res, 'historico': hist, 'diagnostico': diag,
            'blend': mensal('Blend', 'blend', TETO_BLEND), 'perdas': mensal('Perdas', 'perdas', TETO_PERDAS),
            'faixa': faixa_sit, 'legenda': molde.legenda()}
