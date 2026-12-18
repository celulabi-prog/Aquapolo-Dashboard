# Dashboard - Aquapolo

Relatório do Power BI salvo como projeto PBIP: o relatório está em PBIR e o modelo semântico em TMDL.

## Como abrir

1. Abra `Dashboard - Aquapolo.pbip` no Power BI Desktop.
2. O repositório não traz dados. Nenhuma página usa mais as tabelas `fato_indicadores` e `dim_indicadores` (as páginas Entrega e Qualidade e Tratamento Biológico, que as usavam, foram removidas), mas elas continuam no modelo e o Atualizar ainda lê a base do parâmetro `PastaBase`, em `C:\Aquapolo\Base_PowerBI\`, um caminho igual em todos os computadores. Essa pasta precisa ter `fato_indicadores.parquet` e `dim_indicadores.parquet`. Há duas formas de montá-la:
   - **Recomendado:** sincronize a pasta compartilhada `Base_PowerBI` do OneDrive e crie um atalho para ela no Prompt de Comando, uma vez só:
     `mkdir C:\Aquapolo` e depois `mklink /J C:\Aquapolo\Base_PowerBI "<caminho da Base_PowerBI no seu OneDrive>"`. Assim a base se atualiza sozinha.
   - **Manual:** crie a pasta e copie os arquivos para ela sempre que houver uma extração nova.
3. As páginas **Visão Geral**, **Visão Geral v2** (indicadores de processo), **Energia** e **Indicadores Químicos** não usam essa base: elas leem a planilha `G:\OME\Operacao\BI\Dados BI - Copia.xlsx`, na rede da Aquapolo (parâmetro `ArquivoDadosBI`). O caminho é o da rede, igual em todos os computadores, e não depende da pasta de cada máquina. O Power BI só lê a planilha, nunca grava nela.
4. A página **Volumes** lê a mesma planilha (parâmetro `ArquivoVolumesBI`, tabela **Volumes BI**). Entre na VPN antes de atualizar, porque o `G:` só existe com ela conectada.
5. Clique em **Atualizar**.
6. Se os visuais HTML da página **Visão Geral** aparecerem vazios, clique com o botão direito na tabela **Medidas HTML**, no painel Dados, e escolha **Atualizar dados**.

## Painel operacional

A página **Visão Geral** é o painel operacional, em tema escuro, com 23 indicadores em cinco painéis: **Qualidade EEBC**, **Performance TMBR**, **Performance OR**, **Consumo de Químicos e Energia** e **Volumes**, mais a faixa de rodapé com a legenda (como ler as cores, a meta, a barra e o Δ Per.).

- São **8 visuais HTML Content** (visual personalizado do AppSource): um por painel, um para o rodapé e dois para as caixas do cabeçalho (período exibido e indicador de atualização). Cada painel desenha todas as suas linhas ou cartões de uma vez. Os outros dois são segmentações nativas do Power BI: o seletor **Período** e o controle de datas.
- **Seletor Período** (canto superior direito): escolhe o tamanho do período de todos os indicadores. As opções ficam na tabela **Período Painel**: Diário (1 dia), Semanal (7), Mensal (30, a opção que já vem marcada), Trimestral (90) e **Datas exatas**. A caixa, o ícone e a palavra "Período" são da imagem de fundo; a lista suspensa fica por cima do "Mensal" pintado.
- **Datas exatas**: com essa opção marcada, vale o intervalo do controle de datas que fica logo acima do seletor (duas caixas, de e até; as duas iguais dão um dia só). O intervalo é o mesmo para todos os indicadores, e o Δ Per. compara com o intervalo imediatamente anterior, do mesmo tamanho. Sem mexer nas datas, o intervalo é todo o histórico. Com qualquer outra opção marcada, o controle de datas não tem efeito. As datas disponíveis ficam na tabela **Datas Painel**, que vai do primeiro ao último dia com leitura na planilha.
- **Período exibido** (caixa ao lado do seletor): mostra de que dia a que dia vai o período marcado, contado até a última leitura da planilha, por exemplo "20/10 a 18/11". Com Datas exatas, mostra o intervalo escolhido. Ao passar o mouse, mostra as datas com o ano. O período de cada indicador fica na aba do próprio indicador, porque cada um conta os dias até a sua própria última leitura e alguns terminam um ou mais dias antes.
- **Aba do indicador**: ao passar o mouse num indicador, abre uma aba com o que o número compara: as datas do período exibido, a meta e quanto o valor representa dela e, nos cartões, o período anterior com o valor dele (é o que o Δ Per. compara). A regra de cálculo de cada indicador está logo abaixo, em **Valor**.
- **Indicador de atualização** (primeira caixa do cabeçalho): diz se os dados estão **Em dia** (última leitura há até 1 dia), **Pendentes** (até 3 dias) ou **Atrasados** (mais que isso). Ao passar o mouse, mostra a data dos dados, quando a planilha foi salva, quando o Power BI foi atualizado e o que falta fazer. Os limites ficam em `ATRASO_EM_DIA` e `ATRASO_PENDENTE`, em `indicadores_op.py`.
- A imagem `fundo_painel_operacional.png` é o fundo da página e contém **só o cabeçalho** — a foto aérea e os logos GS Inima / Sabesp. Nenhum número está na imagem.
- **Fonte:** a planilha `Dados BI - Copia.xlsx`, carregada na tabela **Dados BI** com uma linha por dia e por indicador (`Data`, `Indicador`, `Valor`), mais duas datas iguais em todas as linhas, que alimentam o indicador de atualização: `Planilha salva em` e `Carregado em`. A consulta só arruma a estrutura: descarta a linha dos grupos, usa a linha 2 como nome das colunas, vira as colunas em linhas e joga fora o que não é número (`-`, vazio e `#N/D`).
- **Atenção:** a planilha é feita de fórmulas que buscam outras planilhas, e o Power BI lê o último valor que o Excel calculou. Os números só mudam depois que alguém abre a planilha no Excel, deixa os vínculos atualizarem e salva.
- As medidas ficam em **Medidas HTML**. Na pasta `Painel Operacional\Indicadores` há uma medida por indicador (`DQO Período`, `Químicos Período`, `Químicos Período Anterior`...), que é onde a planilha é tratada. As seis medidas de HTML (`HTML Painel EEBC`, `HTML Painel TMBR`, `HTML Painel OR`, `HTML Painel Consumo`, `HTML Painel Volumes` e `HTML Rodapé`) só buscam esses números e desenham.
- **Valor:** o período marcado no seletor, contado para trás a partir da última leitura do indicador. Regras do tratamento:
  - **Zero é "sem leitura".** Na planilha, o PROCV/PROCX devolve 0 quando a célula de origem está vazia. A exceção é Retrolavagens, em que zero é leitura de verdade.
  - **Datas futuras ficam de fora.** A planilha já traz as linhas até jan/2027.
  - **Leituras diretas:** média simples.
  - **Químicos, Energia, Energia OR, Blend e Perdas:** média ponderada pelo volume de clientes do dia, que equivale a somar o consumo e dividir pelo volume somado (a conta da base antiga).
  - **Energia - Biológico e Coagulante:** mediana dos valores positivos. A planilha só traz a razão do dia, e um dia com divisor perto de zero estouraria a média (o Coagulante tem dias milhares de vezes acima do normal).
- **Δ Per.:** variação em relação ao período anterior, do mesmo tamanho (nos cartões de consumo e volumes).
- **Meta:** a de cada indicador (`meta_min` / `meta_max`) em `ferramentas/preview/indicadores_op.py`, porque a planilha não traz metas. Aparece como **≤ teto** (quanto menor, melhor), **≥ piso** (quanto maior, melhor) ou **a – b** (faixa: Idade do Lodo, Alimento/Microorganismo, Fluxo). Para mudar uma meta, altere lá e rode `python gerar_op.py`.
- **Cores e barra:** verde dentro da meta, amarelo até 10% fora, vermelho além disso, cinza sem dado. A barra enche até 160% da meta e o tracejado marca os 100%; na faixa há um tracejado em cada limite. Nos cartões, o percentual ao lado da meta é o valor dividido por ela.
- **Indicador sem meta:** não tem cor de status nem percentual. Com o campo `escala` (o valor que enche a barra), ganha uma barra azul; sem ele, só o contorno. Hoje os 23 indicadores têm meta.

Esta página **não é editada à mão**. Ela é gerada pelos scripts de `ferramentas/preview/`, a partir de um molde HTML único — veja o `LEIAME.md` de lá. Mexer no `visual.json` ou na medida direto no Power BI funciona, mas o próximo `python pagina_op.py` ou `python gerar_op.py` desfaz.

### Visão Geral v2

A página **Visão Geral v2** é uma segunda versão do painel operacional, com os mesmos 23 indicadores e as mesmas contas. A Visão Geral continua como está; as duas ficam lado a lado até a escolha de qual fica.

- **Fluxo do processo:** o trem EEBC → TMBR → OR → Clientes, com o Blend sobre o desvio da OR. Os consumos ficam sob a etapa a que pertencem (Coagulante e Energia - Biológico sob o TMBR, Energia OR e Blend sob a OR) e Químicos, Energia e Perdas como totais da planta.
- **Destaque no lugar:** cada indicador fica sempre na mesma posição. O que está em atenção ou fora da meta cresce onde está, com o valor maior e o desvio em palavras ("41% acima do teto", "8,6 vezes o teto", "1 dia acima da faixa"); os demais da mesma etapa encolhem. A moldura do bloco e o nó da etapa ficam vermelhos quando há indicador fora.
- **Medidor:** a faixa verde é a meta e o ponteiro é o valor. Quando o valor passa do fim da escala, aparece a seta com dois cortes.
- **Variação:** todo indicador mostra a variação sobre o período anterior (o período de mesmo tamanho, logo antes). A palavra "melhorou" ou "piorou" só aparece quando subir ou descer tem sentido: fica de fora nas metas em faixa e no Blend. Na entrega aos clientes, aparecem também o valor do período anterior e a diferença para a meta.
- **Sem gráficos de linha:** os minigráficos de tendência saíram, a pedido da operação (devolutiva de dezembro de 2026), que achou a tela poluída com eles.
- **Faixa de situação:** fica embaixo, acima da legenda. Mostra quantos indicadores estão fora, em atenção, dentro e sem meta, e o estado dos dados (em dia, pendentes ou atrasados, pelos mesmos limites da Visão Geral).
- **Abas:** ao passar o mouse num indicador, abre a aba com o período, a meta e, nos consumos e volumes, o período anterior. No período do cabeçalho, abre o detalhe embaixo; no estado dos dados, ao lado, por cima das contagens.
- **Seletor Período e datas:** são cópias próprias desta página. O que se escolhe aqui não muda a Visão Geral, e vice-versa.
- **Medidas:** tabela **Medidas HTML v2**, com 9 medidas `HTML v2 ...`, uma por visual. Elas não refazem número nenhum: buscam as medidas `... Período` e `... Período Anterior` de **Medidas HTML**.

Também é gerada por script (`*_v2.py` em `ferramentas/preview/`; veja o `LEIAME.md` de lá) e não deve ser editada à mão.

### O que mudou em relação à base antiga (parquet)

Comparando na mesma data (14/09/2026, o fim da base antiga), 12 indicadores dão exatamente o número da base antiga, e Condutividade e Dureza ficam a menos de 0,2% (um dia de dado diferente entre as duas fontes). Os outros mudam porque a planilha traz outra informação:

| Indicador | Diferença | Motivo |
| --- | --- | --- |
| **NH3** | cerca de 60% menor | a planilha usa a análise de laboratório; a base usava a leitura online da EEBC |
| **TMP, Permeabilidade, Turbidez** | pior trem do dia, e não a média dos 8 | a planilha já traz o maior TMP, a menor permeabilidade e a maior turbidez |
| **Energia OR** | cerca de 70% menor | a planilha divide pelo volume de clientes; a base dividia pelo permeado da OR. A meta de 0,50 foi definida para a conta antiga |
| **Energia - Biológico, Coagulante** | em geral de 5% a 10%, às vezes mais | a base somava o consumo e dividia pela soma do divisor; a planilha só traz a razão do dia, e a mediana é o que mais se aproxima |
| **Perdas** | em geral abaixo de 2% | ponderada pelo volume de clientes, porque a planilha não traz o volume de entrada |
| **Blend** | agora tem valor | a planilha traz o indicador |

### Metas da devolutiva de dezembro de 2026

As metas abaixo foram trocadas pelas referências do painel que a operação usa. Valem para a Visão Geral e para a v2, porque as duas leem `indicadores_op.py`.

| Indicador | Antes | Agora |
| --- | --- | --- |
| Retrolavagens | ≤ 12 | 8 a 20 |
| Alimento/Microorg. | 0,08 a 0,16 | 0,08 a 0,10 |
| TMP | ≤ 0,60 | -0,6 a 0,6 |
| Químicos | ≤ 0,12 | ≤ 0,14 |
| Energia - Biológico | sem meta | ≤ 6,2 |
| Coagulante | ≤ 17,0 | ≤ 14,8 |
| Blend | sem meta | ≤ 30,0 |

- **A confirmar com a operação:** a devolutiva traz só a referência 0,10 para o Alimento/Microorg.; o piso de 0,08 é o que já estava.
- **Blend:** tem teto, mas subir não é ruim por si só. Por isso a variação dele sai sem "melhorou" ou "piorou" (campo `var_neutra`).

## Página Volumes

Painel dos três indicadores do grupo VOLUMES da planilha `Dados BI - Copia.xlsx`: **Clientes** (vazão em L/s, mostrada também em m³/d, × 86,4), **Blend** e **Perdas**. A planilha não traz volume por cliente, então a página mostra o total dos clientes. Não usa mais o parquet.

- **Fonte:** tabela **Volumes BI**, com uma linha por dia que tenha vazão (`Data`, `Vazão L/s`, `Volume m³/d`, `Blend`, `Perdas`, `MesIdx`, mais as duas datas de carga). Zero e texto viram "sem leitura", e os dias futuros da planilha ficam de fora. A tabela solta **Meses Volumes** só serve ao seletor. As outras páginas não leem esta tabela.
- **Visual:** a página segue o padrão da Visão Geral v2 (`ferramentas/preview/PADRAO.md`): o mesmo cabeçalho (imagem `fundo_pagina_volumes.png`), a mesma paleta, o medidor (faixa verde = meta, ponteiro = valor), a variação com seta e "melhorou" ou "piorou", as marcas de situação (círculo, triângulo, losango) e nenhuma letra abaixo de 16 px.
- **Mês de referência:** seletor no cabeçalho, à direita, ao lado da caixa **Período exibido**, que mostra o mês em uso (do dia 1º à última leitura dele). Sem escolha, vale o último mês **completo**; o mês em andamento aparece na lista e fica marcado como parcial (menos de 25 dias). Com o mouse na caixa, aparecem as datas com o ano, os dias com leitura e a última leitura de vazão da planilha.
- **Cartões:** meta contratual (26.950 m³/d, 311,9 L/s), volume médio do mês com a variação sobre o mês anterior e a situação do volume, com o percentual da meta e o medidor: dentro da meta no piso, atenção até 10% abaixo e abaixo da meta além disso.
- **Resumo do mês:** Clientes, Blend e Perdas, cada um contra a sua meta (piso de 26.950 m³/d; tetos de 30% e 18%), com a marca de situação, o percentual da meta, o medidor e a variação sobre o mês anterior (em p.p. para Blend e Perdas). O indicador em atenção ou fora da meta ganha a cor da situação.
- **Histórico mensal:** até 13 meses, um por linha, com a situação do volume, volume, vazão, Blend, Perdas, dias com leitura e variação sobre o mês anterior. Média, mínimo e máximo só contam meses com 25 dias ou mais.
- **Diagnóstico:** média dos últimos 7 e 30 dias, até a última leitura do mês em foco, desvio contra a meta, maior e menor mês **do ano do mês em foco** e a frase que resume o mês.
- **Blend e Perdas por mês:** colunas coloridas pela situação, com o tracejado do teto. O mês de referência fica em destaque.
- **Faixa inferior:** à esquerda, o estado dos dados (o mesmo bloco da Visão Geral v2, medida `HTML v2 Dados`); ao lado, quantos dos três indicadores do mês estão fora da meta, em atenção, dentro da meta e sem leitura; embaixo, a legenda.
- **Passar o mouse:** cada indicador do resumo, cada mês do histórico e cada coluna do Blend e das Perdas ganha contorno e abre uma aba com o detalhe (mês anterior, meta, percentual da meta). Os cartões do topo não têm aba: é sobre eles que abre o detalhe da caixa do período.
- **Variação que arredonda para zero** sai sem seta, sem sinal e sem palavra (`0,0 p.p.`). No Blend a variação não ganha "melhorou" nem "piorou" (subir não é ruim por si só).
- **Sem leitura:** se Blend ou Perdas não tiverem leitura no mês, o resumo, o histórico e a frase do diagnóstico mostram travessão, e o gráfico mensal deixa só o nome do mês, sem coluna.
- **Contas:** volume e vazão são média simples dos dias; Blend e Perdas são médias ponderadas pela vazão do dia. As metas não vêm da planilha: ficam em `ferramentas/preview/indicadores_op.py`, as mesmas da Visão Geral.
- A página é gerada pelos scripts de `ferramentas/preview/` (veja o `LEIAME.md` de lá) e não deve ser editada à mão.

## Página Indicadores Químicos

- **Fonte:** só a planilha `Dados BI - Copia.xlsx`, pela tabela **Dados BI** (parâmetro `ArquivoDadosBI`). A página não usa mais a planilha `Consumo de quimicos EPAI.xlsm` (tabela **Químicos Diário**, removida) nem os arquivos `.parquet`. As colunas usadas são as dos grupos **Consumo de químicos** (g/m³) e **Autonomia químicos** (dias), mais `Químicos (Kg/m³)`, o consumo unitário total, e `Clientes (L/s)`, o peso das médias.
- **Moldura:** a de `ferramentas/preview/PADRAO.md`, igual à da Visão Geral v2: fundo `fundo_pagina_quimicos.png`, filtro no cabeçalho, estado dos dados e resumo na faixa inferior, e a legenda. São 7 visuais **HTML Content** e 1 segmentação.
- **Mês** (lista suspensa no cabeçalho, à direita): escolhe o mês exibido. "Último mês" é o mês mais recente com leitura e acompanha a planilha sozinho a cada atualização; é a opção que já vem marcada. Sem nada marcado, as medidas também usam o último mês com leitura. A caixa ao lado mostra o mês e as datas da primeira à última leitura.
- **Cartões:** consumo unitário total (kg/m³, com a meta, o medidor e a variação sobre o mês anterior), menor autonomia (o químico com menos dias de estoque) e quantos químicos estão abaixo do alvo de autonomia.
- **Consumo por químico (g/m³):** o valor do mês, o do mês anterior, a barra azul com a participação do químico na soma dos oito e a variação sobre o mês anterior. Não existe meta de consumo por químico, por isso a variação sai sem "melhorou" ou "piorou".
- **Autonomia dos químicos (dias):** os dias de estoque na última leitura do mês, o medidor contra o alvo (a faixa verde é o alvo, o ponteiro é o valor) e a situação. A linha em atenção ou abaixo do alvo ganha cor.
- **Abas:** ao passar o mouse num cartão ou num químico, abre a aba de detalhe. No consumo: o mês, o mês anterior, o acumulado do ano e a participação. Na autonomia: a leitura, o alvo, a menor autonomia do mês e a do fim do mês anterior.
- **Dia com leitura:** dia em que `Químicos (Kg/m³)` é diferente de zero e que já passou. Na planilha, zero no total é célula vazia na origem, e as linhas futuras já existem.
- **Consumo unitário total:** média dos dias com leitura, ponderada pelo volume entregue aos clientes (equivale a somar o consumo e dividir pelo volume somado). É a mesma conta do indicador Químicos da Visão Geral; a diferença é só o período, que aqui é o mês do calendário.
- **Consumo de cada químico:** a mesma média ponderada. Entram todos os dias com leitura, inclusive os de consumo zero (dia sem dosagem: o Ácido Cítrico só é usado nas limpezas) e os negativos (ao que tudo indica, acertos de estoque: compensam o dia vizinho e também entram no total da planilha). Ficam de fora só os **picos**: leitura acima de 50 vezes a mediana dos dias com consumo do químico, que é erro de planilha (divisão por um volume perto de zero). Hoje há um, o Vitec 5100 de 27/11/2026 (5.227 g/m³, contra uma mediana de 2,4); a aba do químico avisa quando alguma leitura ficou fora da conta. O fator fica em `FATOR_PICO`, em `gerar_qui.py`. A soma dos oito químicos fica perto do consumo total, mas não bate exatamente (em dezembro de 2026, 127 g/m³ contra 116): pelo que os números mostram, IK-220 e Vitec 5100 são calculados na planilha sobre outro volume. A confirmar com a operação.
- **Autonomia:** a última leitura positiva do mês, até o último dia com leitura de químicos (zero e negativo não são leitura).
- **Metas:** a planilha não traz metas. A autonomia alvo de cada químico fica na tabela **Químicos** (comentário `EDITAR AQUI`): PAC > 3 dias, Soda > 5 dias e os demais > 15 dias. A meta do consumo unitário total (≤ 0,14 kg/m³) é a do indicador Químicos em `ferramentas/preview/indicadores_op.py`, a mesma da Visão Geral.
- **Situação:** dentro da meta ou acima do alvo, atenção (até 10% fora) e fora, com as mesmas cores e marcas da Visão Geral v2.
- **Comparações:** com o mês anterior e com o acumulado do ano, porque a planilha só traz o ano corrente. Não há mais comparação com o mesmo mês do ano anterior.
- **O que saiu:** estoque (kg e L), consumo em kg por dia, previsão de término, os gráficos de evolução e a página de dica **Detalhe do químico**: a planilha nova não traz esses dados. Os químicos são os 8 da planilha: entrou o Vitec 5100 e não há mais Vitec 1400 nem RoClean.
- **Para mudar a lista, a ordem, a coluna da planilha ou a autonomia alvo de um químico:** edite a tabela **Químicos**; a página se ajusta sozinha.
- As medidas ficam na tabela **Medidas Químicos** (`Qui ...` para as contas e `HTML Qui ...` para os visuais). A tabela e os visuais são gerados por `gerar_qui.py` e `pagina_qui.py`, de `ferramentas/preview/` (veja o `LEIAME.md` de lá), e não devem ser editados à mão.
- **Depois de atualizar o repositório:** abra o `.pbip` e clique em **Atualizar**. Se os visuais da página ficarem vazios, clique com o botão direito nas tabelas **Químicos**, **Meses** e **Medidas Químicos**, no painel Dados, e escolha **Atualizar dados**: as três são tabelas calculadas e mudaram de definição.

## Página Energia

- Página **Energia** (`definition/pages/pagina_energia`), na moldura da **Visão Geral v2** (veja `ferramentas/preview/PADRAO.md`): o cabeçalho é a imagem de fundo `fundo_pagina_energia.png`, os filtros ficam no topo, à direita, e a faixa de baixo traz o estado dos dados, o resumo e a legenda. São 8 visuais **HTML Content** e 3 segmentações.
- **Filtros (no cabeçalho):** a caixa **Mês de referência** mostra o mês em uso e, ao lado dela, ficam as segmentações **Ano**, **Mês** e **Área**.
  - **Ano** e **Mês** são de escolha única e ficam sem nada marcado. Sem escolha, vale o último mês com leitura de energia. Ao passar o mouse na caixa, ela mostra quantos dias do mês têm leitura, de que dia a que dia, e se o mês veio dos filtros ou é o último com leitura.
  - **Área** aceita uma área, várias (Ctrl + clique) ou **Selecionar tudo**. Filtra o gráfico de colunas e destaca as fatias na rosca. Os blocos de cima e a tabela mostram sempre as 6 áreas.
- **Conteúdo:**
  - **Planta:** o consumo unitário de energia do mês em destaque (kWh/m³), com a porcentagem da meta, o medidor, a variação sobre o mês anterior, o valor do mês anterior e o acumulado do ano.
  - **Consumo específico por área** e **Perdas da unidade:** uma linha por indicador, com a marca de situação, a meta, o valor, o medidor e a variação sobre o mês anterior. A linha fora da meta ou em atenção ganha cor e o desvio em palavras ("18% acima da meta"). O título do bloco diz quantos estão fora, em atenção, dentro da meta e sem meta.
  - **Comparativo mensal:** três painéis lado a lado, com as colunas por área (mês exibido e mês anterior), a tabela de variação (por área e para a planta: o mês, o mês anterior, a variação e o acumulado do ano) e a rosca de participação.
- **Faixa de baixo:** à esquerda, o **estado dos dados** (o mesmo visual da Visão Geral v2, com a medida `HTML v2 Dados`). No resto da faixa, o **resumo**: quantas áreas estão fora da meta, em atenção, dentro da meta e sem meta, a energia estimada das 6 áreas e a perda total do mês. Embaixo, a **legenda**.
- **Fonte:** a planilha `Dados BI - Copia.xlsx`, pela tabela **Dados BI** (parâmetro `ArquivoDadosBI`). A página não usa mais os arquivos `.parquet`. As colunas usadas são as dos grupos **Consumo de energia** (EEBC, MBR, SOP, OR, EEAUX e EEAC, em kWh/m³) e **Perdas** (Filtro Disco, Lodo, Azud, Rejeito OR e Selagem), mais `Energia (KWh/m³)` e `Perdas %` para os totais.
- **Medidas:** ficam na tabela **Medidas Energia**. As contas estão na pasta `Base` e são escritas direto no arquivo `.tmdl`. O desenho (pastas `SVG` e `HTML`) é gerado por script, como nas outras páginas do padrão:
  - `ferramentas/preview/gerar_en.py` regrava as medidas de desenho (`python gerar_en.py`), com as peças de `molde_v2.py` e as cores de `estilo_v2.py`. Ele não toca nas medidas da pasta `Base`.
  - `ferramentas/preview/pagina_en.py` regrava os visuais e o `page.json` da página (`python pagina_en.py`). As posições ficam em `estilo_en.py`.
  - Mexer na medida ou no `visual.json` direto no Power BI funciona, mas a próxima rodada dos scripts desfaz. Mude nos scripts.
- **Valor do mês:** média dos dias com leitura, ponderada pelo volume entregue aos clientes no dia (medida `En Valor`). É a mesma conta da Visão Geral para Energia e Perdas. Zero e datas futuras ficam de fora: na planilha, zero é célula vazia na origem.
- **Energia em MWh (rosca, resumo e abas):** é uma estimativa. A planilha traz só o consumo específico, então a energia do dia é o consumo (kWh/m³) vezes o volume entregue (L/s × 86,4). As 6 áreas somam cerca de 96% da energia total da planta.
- **Metas:** a planilha não traz metas. As das áreas ficam na tabela **Energia Área** (`Target_Max` e `Target`). As das perdas e a do consumo unitário da planta (0,98) ficam em `gerar_en.py`, nos trechos `EDITAR AQUI` de `CONTA_PERDAS` e `CONTA_PLANTA`: altere lá e rode `python gerar_en.py`.
  - Hoje têm meta: EEBC (< 0,07), EEAC (< 0,41), Perda Total (< 18) e Perda Filtro Disco (< 6), os mesmos valores da base antiga.
  - A **OR** ficou sem meta: a de 0,50 foi definida para a energia por m³ de permeado, e a coluna `OR (kWh/m³)` da planilha é por m³ entregue (cerca de 3,5 vezes menor). A confirmar com a operação.
- **Situação:** dentro da meta (círculo verde), atenção até 10% acima (triângulo amarelo), fora da meta além disso (losango vermelho) e sem meta (anel). É a mesma regra da Visão Geral.
- **Medidor:** é o da Visão Geral v2. A faixa verde é a meta e o ponteiro é o valor; o trilho vai até 160% da meta e, além disso, o medidor vira uma seta. Indicador sem meta ganha uma barra azul, na escala do maior valor do bloco.
- **Variação:** seta, número e "melhorou" ou "piorou" (menos consumo e menos perda é melhor), sem cor. A variação só aparece quando o mês anterior tem ao menos 5 dias com leitura; a que arredonda para zero sai sem seta e sem palavra.
- **Comparações:** são com o mês anterior e com o acumulado do ano, porque a planilha só traz o ano corrente. Não há comparação com o mesmo mês do ano anterior.
- **Rosca:** participação de cada área na energia estimada das 6 áreas no mês. As cores das fatias vêm da tabela **Energia Área** (`Cor` e `CorTexto`).
- **Abas ao passar o mouse:** feitas só com CSS (`:hover`) dentro de cada visual HTML Content, no padrão `.ind` / `.dc` da Visão Geral v2. Um visual não desenha fora do próprio retângulo, por isso cada aba abre dentro do seu bloco.
  - **Linha de área:** valor do mês, situação, mês anterior e acumulado do ano (com a variação), meta, energia estimada, média diária, volume entregue e participação.
  - **Linha de perda:** valor do mês, situação, mês anterior e acumulado do ano (com a variação), meta, parcela da perda total, dias com leitura e a menor e a maior leitura diária.
  - **Coluna de uma área:** os dois meses, a variação, a meta e a marca de situação. **Fatia da rosca:** a energia, a participação e o consumo específico da área, no centro da rosca.
  - As abas ficam ocultas por padrão. Se o CSS não carregar, a página funciona sem elas.
- As tabelas `Energia Ano`, `Energia Mês` e `Energia Área` são calculadas e desconectadas do modelo. Para mudar a coluna da planilha, a meta ou a cor de uma área, altere `Energia Área`.

## Estrutura

| Caminho | Conteúdo |
| --- | --- |
| `Dashboard - Aquapolo.pbip` | Arquivo que abre o projeto |
| `Dashboard - Aquapolo.Report/` | Relatório (PBIR). Os visuais do painel operacional ficam em `definition/pages/a822121ef6e9b05473aa/visuals/`: `painel_*`, `rodape`, `status`, `periodo`, `seletor_periodo` e `datas` |
| `Dashboard - Aquapolo.SemanticModel/` | Modelo semântico (TMDL). As medidas do painel ficam em `definition/tables/Medidas HTML.tmdl` e a consulta da planilha em `definition/tables/Dados BI.tmdl` |
| `ferramentas/preview/` | Scripts que geram o painel operacional e a página Volumes: molde HTML único, preview em PNG, medidas DAX e visuais PBIR |
| `fundo_painel_operacional.png` | Fundo da página Visão Geral (1920×1080): só o cabeçalho, o resto é cor chapada |
| `fundo_pagina_quimicos.png` | Imagem de fundo da página Indicadores Químicos (1920×1080), feita por `fundo_padrao.py` |
| `Dashboard - Aquapolo.SemanticModel/definition/tables/Medidas Químicos.tmdl` | Medidas da página Indicadores Químicos. As tabelas de apoio dela são `Químicos` (os químicos e a autonomia alvo) e `Meses` (o seletor Mês) |

## Diagramas e skill `diagram-design`

- `docs/diagramas/fluxo-alimentacao-powerbi.html` (e o `.png` ao lado): fluxo atual de alimentação do Power BI, da pasta `Base_PowerBI` do OneDrive até o relatório, incluindo os scripts de `ferramentas/preview/`. Foi montado a partir do `expressions.tmdl`, das partições das tabelas e do `relationships.tmdl`. A origem dos `.parquet` e da planilha EPAI não está documentada aqui; quem souber, complete o diagrama.
- `docs/diagramas/fluxo-alimentacao-visao-geral.html` (e o `.png` ao lado): novo fluxo de alimentação da página **Visão Geral**, que não segue mais o diagrama acima. Vai das 10 planilhas da operação à planilha `Dados BI.xlsx` na VPS, passa pelo Power Query (tabela `Dados BI`), pelas medidas de cada indicador e pelas medidas HTML, e chega à página. Foi montado a partir do `expressions.tmdl`, da partição da tabela `Dados BI`, do `Medidas HTML.tmdl` e de `ferramentas/preview/`.
- A skill `.claude/skills/diagram-design` ([cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design), MIT, commit em `UPSTREAM_COMMIT`) faz diagramas editoriais em HTML + SVG com exportação PNG. Já está com as cores do Aquapolo (`references/style-guide.md`). No Claude Code, peça em português, por exemplo: "faça um diagrama ER do modelo semântico". Para conferir: `python .claude/skills/diagram-design/scripts/verify_geometry.py <arquivo>`; para exportar PNG: `pip install playwright`, `python -m playwright install chromium` e `python .claude/skills/diagram-design/scripts/export_png.py <arquivo.html> <saida.png> 2`.

## Regras de Git e GitHub (pessoas e agentes)

Cinco pessoas trabalham neste repositório, cada uma com a própria conta do GitHub. A branch `main` é protegida: só recebe mudanças por pull request com 1 aprovação, e a regra vale também para administradores.

### Antes de começar

1. Confira se está na conta certa: `gh auth status` deve mostrar a conta de quem está operando a máquina. Não use a conta de outra pessoa.
2. Confira o autor dos commits: `git config user.name` e `git config user.email` devem ser os dessa mesma pessoa. Se estiverem errados, corrija só neste repositório: `git config user.name "Nome"` e `git config user.email "email@dominio"`.
3. Atualize a `main` local: `git switch main` e depois `git pull`.

### Fluxo de trabalho

1. Crie uma branch a partir da `main`: `git switch -c <tipo>/<descricao-curta>`. Use `feat/` para algo novo, `fix/` para correção e `docs/` para documentação. Exemplo: `feat/medida-turbidez`.
2. Faça commits pequenos, com mensagens em português que digam o que mudou.
3. Antes de abrir o PR, traga as novidades da `main`: `git fetch origin` e depois `git rebase origin/main`.
4. Envie a branch com `git push -u origin <branch>` e abra o PR com `gh pr create`. Na descrição, diga o que mudou e quais páginas ou tabelas foram mexidas.
5. Outra pessoa revisa e aprova. Ninguém aprova o próprio PR.
6. O merge é feito por **squash** ou **rebase**, porque o merge commit está desativado. A branch é apagada automaticamente depois do merge.

### Proibido

- Commitar ou fazer push direto na `main`.
- Usar `git push --force` na `main`. Na própria branch, use só `--force-with-lease`, e apenas se ninguém mais estiver trabalhando nela.
- Pular hooks ou verificações (`--no-verify`).
- Alterar as regras de proteção da branch ou a visibilidade do repositório.
- Commitar dados. O repositório é **público**: a pasta `Base_PowerBI/`, os arquivos `.parquet`, `.csv`, `.xlsx` e `.xlsm`, `.pbi/cache.abf` e `.pbi/localSettings.json` nunca entram no git (já estão no `.gitignore`). A base é distribuída pela pasta compartilhada do OneDrive. Credenciais e senhas também não.
- Mudar o parâmetro `PastaBase` (`expressions.tmdl`). Ele é `C:\Aquapolo\Base_PowerBI\` para todos; se a sua base estiver em outro lugar, use o atalho do passo 2 de **Como abrir**.

### Evitar conflitos no PBIP

Os arquivos do Power BI não fazem merge bem quando duas pessoas mexem na mesma coisa.

- Combine no grupo antes de editar uma página (`definition/pages/<id>/`) ou uma tabela do modelo (`definition/tables/*.tmdl`) em que outra pessoa já está trabalhando.
- Feche o Power BI Desktop antes de fazer `pull`, `rebase` ou trocar de branch. Abra o projeto de novo depois.
- Se houver conflito em arquivo `.json` ou `.tmdl`, resolva com cuidado: mantenha a sintaxe válida e abra o projeto no Power BI Desktop para conferir antes de continuar.
