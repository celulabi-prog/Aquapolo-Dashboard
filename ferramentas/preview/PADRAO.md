# Padrão visual das páginas secundárias

As páginas **Energia**, **Indicadores Químicos** e **Volumes** seguem a moldura da **Visão Geral v2**.
Quem mexer numa delas mantém o que está aqui, para as páginas continuarem parecendo uma coisa só.

## Moldura da página (1920 × 1080)

| Faixa | Posição | O que é |
| --- | --- | --- |
| Cabeçalho | y de 0 a 104 | Imagem de fundo da página (`fundo_pagina_<página>.png`, feita por `fundo_padrao.py`): logos, "Painel Operacional", o subtítulo da página e a foto aérea. Nenhum visual cobre o lado esquerdo. |
| Filtros | x de 1233 a 1904, y de 5 a 99 | Os filtros da página (segmentações nativas) e a caixa do período, sempre no cabeçalho, à direita. Nenhum filtro fica no meio da página. |
| Conteúdo | x de 16 a 1904, y de 112 a 952 | Os blocos da página. Margem de 16 px, vão de 12 a 28 px entre blocos. |
| Situação | y de 960 a 1024 | À esquerda (x 16, largura 356), o **estado dos dados**: o mesmo visual da Visão Geral v2, com a medida `[HTML v2 Dados]`. O resto da faixa (x 384 a 1904) é o resumo da página. |
| Legenda | y de 1032 a 1072 | Uma linha com as marcas de situação e como ler os gráficos da página. |

- O visual do estado dos dados ocupa a faixa inteira (x 16, y 960, 1888 × 64, por cima, `z` alto): o detalhe dele abre à
  direita, por cima do resumo. Por isso o resumo da página não tem nada que dependa do mouse.
- A cor de fundo da página é `PAG` e a imagem de fundo é a da página, já registrada em `report.json`.

## Cores, letras e peças

Tudo vem de `estilo_v2.py` e de `molde_v2.py`. Não invente cor nem tamanho novo sem necessidade.

- **Fundo e blocos:** `PAG` (página), `PAINEL` (miolo dos blocos), `LINHA` (contorno), `DIV` (linha entre itens). Blocos com
  borda de 1 a 2 px e canto de 3 px, sem sombra e sem degradê chamativo.
- **Texto:** `TEXTO`, `SEC` (unidades e rótulos) e `CLARO`. Fonte Segoe UI, com números tabulares (`FONTE`).
- **Tamanhos (as páginas são vistas numa TV, de longe):** nada visível abaixo de 20 px, inclusive nos SVG (eixos e rótulos
  de gráfico), na legenda e nas segmentações. Rótulo e unidade 20 a 22; nome do indicador 24 a 26; título de bloco 30 a 32;
  valor a partir de 40. Se não couber, corte o texto secundário em vez de diminuir a letra. As abas que abrem ao passar
  o mouse podem ser menores, porque não aparecem na TV.
- **Peças comuns em tamanho de TV** (`molde_v2.py`): `variacao(t, 'linha_tv' | 'cartao_tv' | 'heroi_tv')`, `MARCA_TV`,
  `marca_cont(forma, cor, tam=20)`, `contador(marca, t, tam=(44, 24))`, `medidor(..., tam_txt=20)` e
  `_par_heroi(..., tam_rot=22, tam_sob=20)`. A Visão Geral v2 usa as formas `linha_v2` e `cartao_v2`: variação sem
  seta (o sinal do número já dá o sentido); só a Entrega mantém a seta.
- **Exceção:** a segmentação Data das Visões Gerais fica em 14 px, porque duas datas dd/mm/aaaa não cabem maiores em 274 px.
- **Situação:** `DENTRO` (verde), `ATENCAO` (amarelo) e `FORA` (vermelho), com a mesma regra de sempre: dentro da meta, até
  10% fora, além disso. As marcas são as da v2: círculo, triângulo, losango e anel (sem meta).
- **Medidor:** faixa verde = meta, ponteiro = valor (`medidor()` em `molde_v2.py`). É a barra padrão de todo indicador com meta.
- **Variação:** seta, número e "melhorou" ou "piorou" (`variacao()`), sem cor. Variação que arredonda para zero sai sem seta e sem palavra.
- **Aba ao passar o mouse:** `.ind` e `.dc` (`DICA_CSS` e `dica()`): o indicador ganha contorno e abre a aba com o período, a meta e a comparação.
  A aba abre dentro do retângulo do próprio visual.
- **Sem gráficos de linha poluídos:** a operação pediu para tirar. Prefira medidor, variação e tabela.

## Regras que evitam erro

- Nada de **aspas duplas** no HTML: ele vira literal de string no DAX. Use aspas simples e entidades (`&#8212;`).
- Coordenada de SVG sempre com `FORMAT ( x, "0.0", "en-US" )`; número para a tela com `"pt-BR"`.
- Visuais HTML com folga interna (`padding`) zero, sem título, sem fundo, sem borda e sem sombra (`painel()` em `pagina_op.py`).
- Segmentações no estilo de `seletor()` em `pagina_op.py`: lista suspensa, fundo `BOTAO`, letra de 20 px nestas páginas.
- A área de um visual recebe o mouse mesmo onde é transparente: um visual por cima de outro tira dele o mouse.
- Zero na planilha é "sem leitura" e datas futuras ficam de fora. Toda página lê a planilha pela tabela **Dados BI**
  (ou **Volumes BI**), nunca os `.parquet`.
