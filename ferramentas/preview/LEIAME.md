# Geradores das páginas Painel Operacional e Volumes

O HTML dos painéis é escrito **uma vez só**, num molde. O mesmo molde serve a dois usos:

| | entrada | saída |
| --- | --- | --- |
| `preview*.py` | números reais da base | um PNG de 1920×1080 com a página renderizada |
| `gerar*.py` | pedaços de DAX | as medidas do Power BI (`.tmdl`) |
| `pagina*.py` | as posições de `estilo*.py` | os visuais da página (PBIR) |

Como o molde é o mesmo, **o que aparece no preview é o que o Power BI desenha**. Dá para
ajustar espaçamento, cor e tipografia olhando a imagem, sem abrir o Power BI a cada tentativa.

## Instalação

```
pip install pandas pyarrow playwright pillow
python -m playwright install chromium
```

O `preview_v2.py` também funciona sem o Playwright: se ele não estiver instalado, o print é tirado
pelo Edge do Windows.

## Painel Operacional (página Visão Geral)

```
python preview_op.py     # gera preview_op.png — olhe antes de gerar o resto
python fundo_op.py       # refaz o PNG de fundo (a faixa do cabeçalho)
python gerar_op.py       # reescreve Medidas HTML.tmdl
python pagina_op.py      # reescreve os visuais da página Visão Geral
python dados_op.py       # só imprime os números, sem desenhar nada
python dados_op.py 2026-09-14    # idem, como o painel estaria nesse dia
python dados_op.py 2026-09-14 7  # idem, com o seletor Período em Semanal (7 dias)
```

A página lê a planilha `G:\OME\Operacao\BI\Dados BI - Copia.xlsx` (só leitura). No Power BI ela entra
pela tabela **Dados BI**; aqui, por `dados_op.ler()`, que faz a mesma arrumação.

| Arquivo | Papel |
| --- | --- |
| `estilo_op.py` | paleta e grade da página — medidas tiradas do print de referência |
| `indicadores_op.py` | **os 23 indicadores**: nome, unidade, ícone, coluna da planilha, meta, tipo de conta (média, ponderada ou mediana) e casas decimais. É o arquivo que se mexe no dia a dia |
| `molde_op.py` | o HTML de cada painel, cartão e linha, a aba que abre ao passar o mouse num indicador, e os ícones SVG. Só texto, nenhuma conta |
| `dados_op.py` | lê a planilha e refaz em Python as contas das medidas. Para se a planilha não tiver mais alguma coluna de `indicadores_op.py` |
| `prep_op.py` | formata os dados reais para o molde (lado do preview) |
| `fundo_op.py` | recorta a faixa do cabeçalho e monta o PNG de fundo |
| `gerar_op.py` | monta em DAX as medidas de cada indicador (`... Período`), as medidas HTML dos painéis e as das duas caixas do cabeçalho (`HTML Período` e `HTML Status`), e escreve o TMDL |
| `pagina_op.py` | escreve os visuais e a página no formato PBIR: os painéis, o rodapé, as duas caixas do cabeçalho (período exibido e indicador de atualização) e a segmentação **Período**. Só grava os visuais da própria lista, sem apagar a pasta |
| `preview_op.py` | monta a página e tira o print |
| `cabecalho_painel.png` | a faixa do cabeçalho (1920×156): foto aérea e logos. **Versionada** |
| `referencia_painel.png` | o print do layout de referência (1600×900). Fora do git, por tamanho |

### Mudanças mais comuns

- **Trocar a meta, a unidade, o ícone ou a casa decimal de um indicador:** `indicadores_op.py`.
- **Renomearam uma coluna na planilha:** acerte o `coluna=` do indicador em `indicadores_op.py`
  (tem de ser o título da linha 2, letra por letra). Enquanto não acertar, o indicador mostra `—`.
- **Tirar ou acrescentar um indicador de um painel:** mesma lista, em `EEBC`, `TMBR`, `OR`,
  `CONSUMO` ou `VOLUMES`. As linhas se redistribuem sozinhas na altura do painel.
- **Cor, fonte, espaçamento:** `molde_op.py` (aparência) ou `estilo_op.py` (paleta e grade).
- **Regra de cor ou escala da barra:** `TOLERANCIA` e `ESCALA` no topo de `indicadores_op.py`.
- **O que aparece na aba do indicador:** `dica()` em `molde_op.py`. A aba tem pouco espaço: nos
  cartões ela não pode passar da linha dos números.
- **Indicador sem meta:** fica sem cor e sem percentual. Com `escala=` (o valor que enche a barra)
  ele ganha uma barra azul; sem isso, só o contorno.

### Abas, mouse e folga dos visuais

- A aba de cada indicador abre **dentro do retângulo do próprio visual** (um visual HTML não desenha
  fora dele): nas linhas, embaixo ou em cima da linha; nos cartões, no alto do painel.
- **A área de um visual recebe o mouse mesmo onde é transparente.** Um visual por cima de um
  indicador tira dele o mouse, e a aba não abre. Por isso os visuais das duas caixas do cabeçalho
  só descem até o fim do título dos painéis (`H_DET` em `estilo_op.py`).
- Todos os visuais HTML ficam com a folga interna (`padding`) em zero. Com a folga padrão do Power BI,
  uns 16 px de cada lado, o conteúdo fica mais estreito que no preview e os nomes são cortados.

O preview mostra o seletor **Período** como está pintado no cabeçalho ("Mensal"): no Power BI ele
é uma lista suspensa nativa, que fica por cima da pintura. As opções do seletor ficam na tabela
**Período Painel** do modelo, e a opção que já vem marcada, em `PERIODO_PADRAO` de `pagina_op.py`.
O controle de datas da opção **Datas exatas** também é nativo e não aparece no preview; para ver
os números de um intervalo, use `dados_op.calcular(de='2026-11-01', ate='2026-11-10')`.

Depois de `gerar_op.py` ou `pagina_op.py`, feche e reabra o `.pbip` no Power BI Desktop.
Se os visuais ficarem vazios, clique com o botão direito em **Medidas HTML**, no painel
Dados, e escolha **Atualizar dados**.

## Visão Geral v2 (fluxo com destaque no lugar)

Página nova, ao lado da Visão Geral, que continua como está. Os arquivos têm o sufixo `_v2` e
nenhum deles grava em `Medidas HTML.tmdl` nem na pasta da página atual.

```
python prep_v2.py           # confere as regras (frase do desvio, situação, ponteiro, variação), sem ler a planilha
python preview_v2.py        # gera preview_v2.png com os dados reais (precisa da unidade G:)
python preview_v2.py hoje   # idem, com os números do print de 03/11 a 18/11, sem ler a planilha
python preview_v2.py t3     # casos fictícios t1 a t7: os extremos do destaque (tudo fora, nada fora...)
python fundo_v2.py          # refaz o PNG de fundo (cabeçalho de 104 px e os tubos entre as colunas)
python gerar_v2.py          # reescreve Medidas HTML v2.tmdl
python pagina_v2.py         # reescreve os visuais da página visao_geral_v2
```

| Arquivo | Papel |
| --- | --- |
| `estilo_v2.py` | paleta, grade e posição de cada visual; `ABSOLUTOS` (frase do desvio em unidade) |
| `molde_v2.py` | o HTML de cada peça: medidor, variação, linha, bloco, nó do trem, cartão, entrega, abas. A forma (calma, atenção, fora) entra como argumento |
| `prep_v2.py` | as regras em Python e o HTML do preview; guarda os casos de teste |
| `gerar_v2.py` | as mesmas regras em DAX e as 9 medidas `HTML v2 ...` (uma por visual), na tabela **Medidas HTML v2** |
| `pagina_v2.py` | os 11 visuais e o `page.json` da página **Visão Geral v2** |
| `fundo_v2.py` | o PNG de fundo `fundo_visao_geral_v2.png` |
| `preview_v2.py` | monta a página e tira o print |
| `confere_v2.py` | compara o texto de cada medida, pedido ao motor do Power BI, com o HTML do `prep_v2` |
| `referencia_v2/` | o protótipo aprovado, para comparar com o preview |

Como funciona o destaque: cada indicador fica sempre no mesmo lugar, na ordem do processo. A linha
tem peso de altura 1 (dentro da meta), 1,5 (atenção) ou 2 (fora); a que está em destaque mostra o
valor maior e o desvio em palavras. Toda linha traz, sob o medidor, a variação sobre o período
anterior; não há gráficos de linha (devolutiva de dezembro de 2026). Como a forma depende do dado, o
`gerar_v2.py` chama o molde uma vez por forma e o DAX escolhe com `SWITCH` sobre a situação.

### Mudanças mais comuns na v2

- **Meta, unidade, casas decimais, coluna da planilha:** continuam em `indicadores_op.py`, e valem
  para as duas páginas. Depois, `python gerar_op.py` e `python gerar_v2.py`.
- **Que indicador fica em qual coluna ou grupo de utilidades:** `COLUNAS` e `GRUPOS`, no topo de `prep_v2.py`.
- **Frase do desvio em unidade (hoje só a Idade do Lodo, em dias):** `ABSOLUTOS` em `estilo_v2.py`.
- **Peso e altura mínima das linhas, tamanho das letras:** `linha()` em `molde_v2.py`.
- **Cor, grade, posição dos visuais:** `estilo_v2.py`.
- **Quando a variação ganha a palavra "melhorou" ou "piorou":** `sentido()` em `indicadores_op.py`
  (meta em faixa e `var_neutra=True` ficam sem a palavra).

Toda regra existe duas vezes, em `prep_v2.py` e em `gerar_v2.py` (os comentários dizem qual espelha
qual). Mexeu numa, mexa na outra e rode a conferência:

```
python confere_v2.py consultas q.dax    # grava 47 consultas DAX
(rodar cada uma no motor do Desktop e gravar a resposta da consulta N em q.dax.N.out)
python confere_v2.py comparar q.dax     # tem de terminar em TUDO IGUAL
```

As segmentações Período e datas da v2 são cópias próprias: a escolha feita numa página não muda a outra.

## Página Volumes

A página lê só a planilha `Dados BI - Copia.xlsx` (parâmetro `ArquivoVolumesBI`, tabela **Volumes BI**): vazão dos
clientes, Blend e Perdas. As metas vêm de `indicadores_op.py`. O visual segue o padrão da Visão Geral v2
(`PADRAO.md`): a paleta e a moldura vêm de `estilo_v2.py` e as peças comuns (medidor, variação, marcas, aba do
indicador, contadores), de `molde_v2.py`.

```
python preview.py                                              # gera preview.png com a planilha do G: e o mês padrão
python preview.py "C:\\caminho\\Dados BI - Copia.xlsx" 2026-11    # outra planilha e outro mês de referência
python preview.py - 2026-07 saida.png                          # "-" = planilha do G:; grava em saida.png
python dados.py "C:\\caminho\\Dados BI - Copia.xlsx"              # só imprime os números
python gerar.py                   # reescreve Medidas Volumes.tmdl
python pagina3.py                 # reescreve os visuais e o page.json da página Volumes
```

Como o `preview_v2.py`, o `preview.py` funciona sem o Playwright: se ele não estiver instalado, o print é tirado
pelo Edge do Windows.

| Arquivo | Papel |
| --- | --- |
| `estilo.py` | grade da página: posição de cada visual (`POS`), colunas, alturas e as medidas internas dos blocos. A paleta é a de `estilo_v2.py` |
| `molde.py` | o HTML de cada bloco: caixa do período, cartões, resumo, histórico, diagnóstico, colunas por mês, faixa de situação, legenda e a aba de cada mês. Só texto, nenhuma conta |
| `dados.py` | lê a planilha e refaz em Python as contas das medidas |
| `prep.py` | formata os dados reais para o molde (lado do preview) e guarda, em Python, as regras de apresentação |
| `apoio.py` | medidas DAX de apoio (mês em foco, metas, volume, Blend e Perdas do mês, médias de 7 e 30 dias). **É onde ficam as contas** |
| `gerar.py` | monta as 11 medidas `HTML Vol ...` em DAX (uma por visual) e escreve o TMDL. Só desenha: busca os números nas medidas `Vol ...` |
| `pagina3.py` | escreve os 13 visuais e o `page.json` no formato PBIR. A pasta de visuais da página é refeita do zero |
| `preview.py` | monta a página sobre a imagem de fundo e tira o print |

Os visuais: a caixa do período (`html_periodo`), os três cartões, o resumo, o histórico, o diagnóstico, o Blend e
as Perdas por mês, a faixa de situação (`html_faixa`), o estado dos dados (`html_dados`, que usa a medida
`HTML v2 Dados` da Visão Geral v2), a legenda e o seletor de mês (`slicer_mesano`, nativo).

- **Seletor de mês:** fica no cabeçalho, sobre o visual da caixa do período, que desenha o rótulo "Mês de
  referência". Sai sem nada marcado ("Tudo"): nesse estado vale o último mês completo, e a caixa **Período
  exibido** diz qual é. O preview desenha o seletor como uma caixa aproximada.
- **A caixa do período é mais alta que o cabeçalho** (`H_CXP`): o detalhe dela abre embaixo, sobre os cartões. Por
  isso os cartões do topo não têm aba (um visual por cima tira o mouse do que está embaixo).
- **Abas:** cada indicador do resumo, cada linha do histórico e cada coluna do Blend e das Perdas é um `.ind` com a
  sua aba `.dc`, que abre dentro do retângulo do próprio visual: no histórico, embaixo das 6 primeiras linhas e em
  cima das outras (`ABRE_ABAIXO`); nas colunas, à direita na metade esquerda do bloco e à esquerda na outra.
- **Colunas do mês a mês:** são HTML, não SVG (cada mês precisa receber o mouse). A altura máxima de uma coluna é
  `ALTO_PLOT`, em `estilo.py`; mexeu na altura do bloco (`H_VAR`), ela se ajusta sozinha.

`dados.py` e `apoio.py` fazem as mesmas contas, uma em Python e outra em DAX: volume e vazão são média simples
dos dias do mês; Blend e Perdas, média ponderada pela vazão do dia. Do mesmo jeito, `prep.py` e `gerar.py` guardam
as mesmas regras de apresentação (situação, cor, seta e palavra da variação, lado em que a aba abre). Mexeu em
uma, mexa na outra: o HTML que o motor do Power BI devolve para cada medida tem de ser igual, letra por letra, ao
do `prep.py`.

## Página Indicadores Químicos

A página lê só a planilha `Dados BI - Copia.xlsx`, pela tabela **Dados BI**, e segue a moldura de `PADRAO.md`. Os arquivos
têm o sufixo `_qui`. Não há preview em Python: o HTML é pedido ao motor do Power BI (veja "Como testar", abaixo).

```
python dados_qui.py            # refaz as contas em pandas e imprime os números do último mês
python dados_qui.py 2026-11    # idem, de outro mês
python gerar_qui.py            # reescreve Medidas Químicos.tmdl
python pagina_qui.py           # reescreve os visuais da página Indicadores Químicos
python fundo_padrao.py quimicos    # refaz o PNG de fundo (o mesmo script das outras páginas secundárias)
```

| Arquivo | Papel |
| --- | --- |
| `gerar_qui.py` | a posição dos visuais, as contas em DAX (`Qui ...`) e as 6 medidas `HTML Qui ...` (uma por visual), com as peças de `molde_v2.py`: medidor, variação, marcas e aba de detalhe. Escreve a tabela **Medidas Químicos** |
| `pagina_qui.py` | os 8 visuais e o `page.json` da página: os 6 visuais HTML da página, o estado dos dados (a medida `[HTML v2 Dados]`, da Visão Geral v2) e a lista suspensa **Mês** |
| `dados_qui.py` | as mesmas contas em pandas, direto na planilha, para conferir os números |

O que **não** é gerado, e se edita no próprio modelo (os dois têm `EDITAR AQUI` ou comentário na partição):

- tabela **Químicos** (`Químicos.tmdl`): a ordem, o nome, a coluna de consumo, a coluna de autonomia e a autonomia alvo de cada químico.
  A página percorre essa tabela: acrescentar ou tirar um químico não pede mudança nos scripts.
- tabela **Meses** (`Meses.tmdl`): os meses com leitura; o mais recente aparece como "Último mês".

### Mudanças mais comuns nos químicos

- **Autonomia alvo, coluna da planilha, nome ou ordem de um químico:** tabela **Químicos**, no modelo.
- **Meta do consumo unitário total:** `meta_max` do indicador `quimicos` em `indicadores_op.py` (vale também para a Visão Geral);
  depois, `python gerar_op.py`, `python gerar_v2.py` e `python gerar_qui.py`.
- **Quando uma leitura de consumo é descartada como pico:** `FATOR_PICO`, em `gerar_qui.py` e em `dados_qui.py`.
- **Posição e tamanho dos visuais:** `POS`, `SELETOR` e `H_CART`, no começo de `gerar_qui.py`; depois, `python pagina_qui.py`.
- **Aparência das linhas, dos cartões e das abas:** as funções `medida_...` de `gerar_qui.py`. As cores e as peças vêm de
  `estilo_v2.py` e de `molde_v2.py`.

As contas existem duas vezes, em DAX (`gerar_qui.py`) e em pandas (`dados_qui.py`). Mexeu numa, mexa na outra.

### Como testar sem reabrir o Power BI

```
python gerar_qui.py teste C:\uma\pasta\de\teste
```

grava nessa pasta uma cópia de `Medidas Químicos.tmdl` em que as tabelas **Químicos** e **Meses** se chamam `QuiT` e `MesT`, e
um `teste_qui.json` com a definição DAX das duas (`defs`) e a posição de cada visual. Com isso dá para pedir o HTML de cada medida
ao motor de um Power BI Desktop já aberto, numa consulta `DEFINE TABLE ... MEASURE ... EVALUATE ROW ( "h", [HTML Qui Consumo] )`,
sem salvar nem reabrir o `.pbip`. A troca de nome existe porque o motor não deixa redefinir, numa consulta, uma tabela que já
está no modelo. Para simular o seletor, filtre `'MesT'[Início] = DATE ( 2026, 11, 1 )`.

## Página Energia

As contas da Energia (pasta `Base` de `Medidas Energia.tmdl`) são escritas direto no TMDL. O desenho é gerado:

```
python gerar_en.py          # reescreve as medidas de desenho (pastas SVG e HTML) em Medidas Energia.tmdl
python pagina_en.py         # reescreve os visuais e o page.json da página pagina_energia
```

| Arquivo | Papel |
| --- | --- |
| `estilo_en.py` | posição e tamanho de cada visual, na moldura de `PADRAO.md` |
| `gerar_en.py` | o HTML e o SVG de cada bloco, em DAX; as metas das perdas e do consumo unitário ficam nos trechos `EDITAR AQUI` |
| `pagina_en.py` | os visuais HTML, as três segmentações do cabeçalho e o `page.json` |

As metas das áreas e as colunas da planilha ficam na tabela **Energia Área** do modelo.

## Padrão das páginas secundárias

Energia, Indicadores Químicos e Volumes seguem a moldura da Visão Geral v2, descrita em `PADRAO.md`. O fundo de cada
uma (o cabeçalho com o subtítulo da página) é feito por `python fundo_padrao.py`.

## Regra que vale para todos

Nada de **aspas duplas** no HTML dos moldes. Ele vira literal de string no DAX, e uma aspa
dupla solta quebra a medida inteira. Use aspas simples nos atributos e entidades HTML
(`&#916;`, `&#8211;`) no lugar de caracteres que possam atrapalhar.
