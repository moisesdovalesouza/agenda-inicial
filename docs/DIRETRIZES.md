# Agenda Inicial — diretrizes

Regras de desenho, comportamento e trabalho, decididas com o Moisés. Valem para toda mudança na agenda. Quem altera o app lê isto antes. Quando uma decisão nova for tomada, ela é registrada aqui.

## 1. Princípios

- **Praticidade acima de completude.** Se uma função precisa de guia de uso para funcionar, ela falhou. O app ensina pelo próprio desenho: dicas curtas num ⓘ, títulos nos botões e um tutorial de boas-vindas.
- **O Pacote Inicial é um só.** Agenda, Termo, Pesquisa, Página Inicial e msagem usam a mesma conta Google (Supabase do Termo Inicial), o mesmo perfil e as mesmas conexões. O visual segue o do Termo Inicial.
- **Os dados são da pessoa.** A pasta Documentos/Agenda Inicial guarda `dados/` e `arquivos/`, que nunca vão para o repositório. Nenhum dado pessoal entra no código publicado. Senhas e chaves secretas são sempre digitadas pela própria pessoa; o app lê só a chave pública.
- **O automático só preenche o vazio.** Trocar o que a pessoa escolheu é sempre com ela.

## 2. Visual

- **Sóbrio, como se seguisse uma norma técnica:**
  - alinhamento em grade de 24 px;
  - distâncias, margens e tamanhos de fonte uniformes;
  - hierarquia clara de títulos;
  - cantos pouco arredondados (2 px);
  - sem cores fortes.
- **Cores:** amarelo sóbrio (destaque), preto e cinzas. Modo claro e escuro sempre, mais o automático.
- **Dois layouts, não um só que se adapta** (inspiração: Notion):
  - **computador:** barra lateral;
  - **celular:** abas embaixo (Hoje, Calendário, +, Avisos, Menu), folhas que sobem de baixo e ⋯ em cada registro.
  - **Nada por cima do que se escreve:** no celular, enquanto se digita numa folha, ela sobe acima do teclado e da barra de formatação.
  - A detecção é automática (telefone = celular; tablet = computador), com escolha manual em Configurações › Aparência › Layout. A classe `html.cel` separa os dois.
- **Recuo dos níveis:** `--pas` vale 24 px no computador e 12 px no celular. As linhas-guia verticais ligam cada item ao de cima.
- **Símbolo na primeira linha:** em linhas cujo texto pode quebrar (registros, pendências, itens), o símbolo fica na altura da primeira linha do texto, nunca centrado no bloco.
- **Avisos do Hoje ficam todos no alto** (pasta, ponto, convites, pendências), antes do registro do dia, para não sumirem num dia com muitos registros.
- **"Toque" no celular, "clique" no computador** nos textos de instrução das páginas (`CEL ? 'Toque' : 'Clique'`).
- **Calendário no celular:** o dia cheio mostra só "+N" ao lado dos pontos, numa linha só.
- Botão que é link (`a.btn`) não tem sublinhado; na barra de cima do celular, rótulo curto ("Termo").
- **iPhone sem ampliar ao escrever** (1.49.1): os campos usam letra de 14 px, e o Safari ampliaria a página ao tocar neles. Só no iOS (iPhone e iPad) o viewport leva `maximum-scale=1`, que tira esse aumento sem bloquear a pinça; no Android e no computador, o viewport fica como está (lá bloquearia a pinça). Teste em `testes/teste_revisao_celular.py`.
- **Cartões no celular não espremem o nome:** em linhas com nome e selos (cartões de Projetos), no celular os selos vão para a linha de baixo e o nome e o resumo quebram a linha, em vez de cortar com reticências.
- **Referências discretas na linha própria no celular:** o número do processo e o cliente dos itens do Termo ficam numa linha abaixo do título, sem o "·" de separação (no computador, seguem na mesma linha, depois do "·").
- **Textos que dependem do aparelho dizem a verdade dele** (1.66.2): o subtítulo de Configurações diz onde os dados ficam (`ondeFicaSalvo()`: pasta e nuvem, só o aparelho e a nuvem, ou só o aparelho — no celular não há pasta); a dica de instalar usa o mesmo passo da janela de instalar (`passoInstalar()`: Safari no iPhone e iPad, menu ⋮ no Android, barra de endereço no computador).
- **Preferências por aparelho:** tamanho do texto (zoom), layout e espaço entre registros (Compacto ou Arejado; o Arejado põe uma linha de 24 px entre registros principais, com os itens de dentro juntos).

## 3. Transições

Valem para o app inteiro.

- **Curtas e discretas.** Servem só para mostrar o que mudou: de onde veio, para onde foi. Nada de quique, elástico, escala exagerada ou atraso decorativo.
- **Resposta imediata.** A transição começa no mesmo instante do clique; nada espera para "ver se vem outro clique". Mexer só no que mudou: abrir e fechar itens altera só as linhas daquele registro, sem redesenhar a página.
- **Tempos e curva** (constante `EASE` no código e `--ease` no CSS: `cubic-bezier(.2,0,0,1)`, que desacelera ao chegar):
  - **180–200 ms:** movimento de registros, troca de página, abrir e fechar itens;
  - **220 ms:** folhas do celular e janelas;
  - **120–140 ms:** realces (passar o mouse, botões, abas), menus, sininho e saídas.
- **O que se move:**
  - **Registros:** os que mudam de posição (prioridade, mover, arrastar, concluir indo para o fim) deslizam até o lugar novo (técnica FLIP em `render()`); os novos surgem com um leve esmaecer de 3 px.
  - **Abrir e fechar itens:** os itens de dentro crescem ou encolhem com altura e opacidade, e o que está abaixo acompanha num movimento só.
  - **Páginas:**
    - trocar de página: o conteúdo surge subindo 4 px;
    - ir ao dia ou mês seguinte: o conteúdo entra 12 px pela direita; ao anterior, pela esquerda.
  - **Janelas:** o fundo esmaece e a caixa sobe 6 px (24 px no celular); ao fechar, esmaecem.
  - **Folhas do celular:** sobem e descem de baixo.
  - **Menus e sininho:** surgem com esmaecer de 2 px.
  - **Avisos (toast):** sobem 6 px.
  - **Leitor:** esmaece ao abrir.
  - **Botões, links, abas e itens de menu:** cor e fundo mudam com suavidade.
- **Use só transform e opacity** (e altura, apenas nas linhas que abrem e fecham). Nunca anime cores do tema inteiro nem a troca entre claro e escuro.
- **Sem transição:** listas com mais de 300 linhas (o deslizar) e quando o sistema pede menos movimento (`prefers-reduced-motion`, que desliga tudo).

## 4. Registros

### Tipos
- **Principais:** Tarefa (•), Evento (○) e Nota (–).
- **Só em subregistros, com valor de nota** (itens de lista: não contam como tarefa e não são riscados):
  - **Caixa de seleção:** um clique marca ou desmarca só a caixa. O registro de cima mostra o total marcado (☐ 2/5).
  - **Item numerado:** o número é só rótulo e clicar nele não faz nada. A numeração conta os itens numerados seguidos no mesmo nível. O estilo (1. 2. 3., A. B. C., I. II. III. ou 1.1 1.2 1.3) é escolhido no ⋯ e vale para a sequência toda. Dentro de um item numerado, a contagem continua (3. → 3.1).
  - Se um desses itens subir para o primeiro nível, vira Nota.
- **O tipo e a prioridade se escolhem só por botão.** Nada se converte pelo texto digitado (o "o " que virava evento foi retirado). A exceção é o horário no começo da linha ("14h"), que continua valendo.

### Níveis
- Até 5 níveis abaixo do registro principal.
- **Tab** ou **Alt →** põem o registro dentro do de cima; **Shift+Tab** ou **Alt ←** voltam.
- **Alt ↑ / Alt ↓** movem o registro.
- **Ctrl ← / Ctrl →** foram evitados de propósito: no texto, pulam de palavra em palavra.

### Edição
- **Um clique** no texto abre ou fecha os itens de dentro (se houver), na hora. Não edita. Se o clique fizer parte de um duplo clique, o abrir/fechar é desfeito sem animação e entra a edição.
- **Para editar:**
  - **duplo clique** no texto;
  - ou o lápis no quadro de ações do registro;
  - no toque: **tocar e segurar** (450 ms). O foco é dado ao soltar, para o teclado do celular abrir.
- **Enter:**
  - no fim do texto, abre um registro novo logo abaixo, no mesmo nível e do mesmo tipo;
  - no meio do texto, só salva;
  - num registro vazio, volta um nível; no primeiro nível, encerra.
- Registro novo deixado em branco some sozinho.
- **Formatação:** `**negrito**`, `*itálico*`, `~~tachado~~`, `==marca-texto==`.
  - No computador: barrinha flutuante ao selecionar, além de Ctrl+B e Ctrl+I.
  - No celular: barra acima do teclado.
  - O Google Agenda recebe o texto sem as marcas.
  - Fora da lista de registros (sininho, Avisos, notificações do sistema, avisos rápidos e trechos da pesquisa), o texto vai **limpo, sem as marcas** (`semFmt`), com o símbolo do tipo do registro. Teste em `testes/teste_textos.py`.
  - **Campos de texto livre mostram a formatação na leitura e as marcas só ao escrever** (`notasFormatadas()`): anotações do dia, notas da lista, descrição do projeto e título do evento. Um clique (ou toque) abre o campo com as marcas; ao sair, volta formatado. Campo novo desse tipo entra na lista de `notasFormatadas()`. Teste em `testes/teste_revisao.py`.
  - Na estrutura das telas, os seletores de estilo pegam só o filho direto (`.pjt>b`), para o `<b>` do negrito dentro do texto não herdar bloco ou corte de linha.

### Prioridade
- Marca-se e tira-se **só pelo quadro de ações** (☆). O asterisco ao lado do registro apenas indica.
- Registros prioritários vão para o **topo do seu grupo** (opção em Configurações › Aparência, ligada por padrão). Quando a opção "concluídos no fim" está ligada, os concluídos vão para o fim antes de valer a prioridade.

### Mover
- **Arrastar pelo símbolo.** A barra-guia mostra o destino; em cinza, o destino não é permitido.
- Se a tela for redesenhada no meio (por exemplo, pela sincronização), o redesenho espera o fim do arraste.
- Soltar fora da janela ou perder o foco cancela, e o registro fica onde estava.

### Quando (data e horário)
- **Um botão só no quadro de ações (relógio).** Ele reúne data, início, "+ término" e "+ outra data de término"; os dois últimos ficam escondidos até serem pedidos. No celular, abre numa folha.
- **Mudar a data:**
  - tarefa: agenda (o original fica marcado como agendado e a cópia vai para o dia novo);
  - evento: só muda de dia.
- **"Criar evento no calendário"** transforma o registro em evento. Clicar no horário de um registro também abre o Quando.

### Eventos
- **Cada evento tem uma página.** Ela se abre pelo botão do quadro de ações, pelo Calendário ou por uma citação, e traz:
  - título;
  - quando (data, início, término e data de término);
  - lugar;
  - link da reunião virtual, com o botão Entrar;
  - convidados (e-mails);
  - descrição, com formatação, @ e #tag;
  - registros vinculados;
  - anexos;
  - "Marcar como realizado" e "Excluir".
- **Tudo se salva enquanto se digita, sem redesenhar a página,** para o cursor seguir de um campo a outro.
- **Registro vinculado:**
  - o que cita o evento (@), no texto ou na descrição;
  - o que foi vinculado pelo ⋯ do registro ("Vincular a evento…") ou por "Vincular registro" na página do evento;
  - os itens de dentro do evento.
- **Na lista do dia:** o evento mostra "Entrar na reunião", o lugar e o número de convidados. Um registro vinculado mostra o chip do evento.
- **Calendário:** os eventos ficam em destaque, com faixa e horário, e clicar abre a página. Os eventos de vários dias continuam (→) nos dias seguintes, também na página do dia. As tarefas e notas aparecem discretas, com o botão "Só eventos" para escondê-las.
- **Google Agenda:** pela conta Google (ver Conexões). O evento vai com título, horário, data de término, lugar, link da reunião, convidados e descrição. Convite por e-mail aos convidados só sai se a caixa "Enviar convite por e-mail" do evento estiver marcada. Os convidados têm sugestões: colegas da equipe e Contatos do Google.

### Citações (@)
- **Um @ só para tudo.** Abre um menu com seções (Eventos, Arquivos e Cadernos; Pessoas na etapa 3) que filtra enquanto se digita.
  - "@evento", "@arquivo" ou "@caderno" antes do nome filtra uma seção.
  - Os eventos de hoje e os próximos vêm primeiro; os arquivos, pelos mais recentes.
- **Escolhido o item, o @ e o que foi digitado somem.** No lugar entra uma peça única com o símbolo do tipo e o nome atual: clicar abre o item, e o Backspace apaga a peça inteira.
- **Como é guardada:**
  - no texto: `@[Nome](tipo:id)`;
  - nos cadernos em Markdown: `[Nome](agenda:tipo/id)`;
  - as menções antigas de arquivo (`../arquivos/...`) continuam valendo.
- **O # é só para tags.** O "##" colado no nome ainda abre o menu, sem ser anunciado (costume antigo dos cadernos). O "## " com espaço continua sendo subtítulo nos cadernos.

### Listas
- Itens com caixa de seleção, até 5 níveis; concluir um item conclui os subitens.
- **No computador:** o texto se edita direto. Enter cria o próximo, Tab / Shift+Tab mudam o nível, **Alt ↑ / Alt ↓** trocam o item de lugar com o irmão (levando os subitens) e **Alt ← / Alt →** mudam o nível. As ferramentas da lista ficam na barra de cima.
- **No celular, editar o texto do item é tocar e segurar** (450 ms), como nos registros (decisão do Moisés, 08/12); um toque rápido não abre o teclado. O "Editar o texto" do ⋯ também vale.
- **No celular:** cada item tem o **⋯** à direita, que abre uma folha com Editar o texto, Concluir/Reabrir, Adicionar subitem, Recolher/Mostrar subitens, **Subir / Descer** e **Voltar um nível / Virar subitem** (lado a lado, em dois pares) e Excluir. O que não vale para o item fica apagado, sem sumir, para os botões não mudarem de lugar.
- As ações da lista inteira (ocultar e limpar concluídos, levar para hoje, PDF, excluir) ficam no **⋯ do alto** no celular.
- Os itens que mudam de lugar deslizam até o lugar novo, como os registros.
- Testes em `testes/teste_listas.py`.

### Pendências (decisão do Moisés, 08/12)
- **Nada é migrado sozinho.** A tarefa aberta de um dia que passou fica no dia dela, sem aparecer na lista de hoje.
- **Aviso:** o sininho ("N pendências de dias anteriores", uma vez por dia) e um aviso em Hoje com o botão "Resolver" levam à página **Pendências** (também na barra lateral e no Menu, com a contagem, só quando houver).
- **Na página, cada pendência tem a sua decisão:** migrar para hoje, para o próximo dia útil ou para outra data (agendar), concluir, cancelar, excluir ou ver no dia. "Migrar todas para hoje" pede confirmação.
- **Migrar sempre deixa rastro:** o original fica com ">" (migrada) ou "<" (agendada) e a data de destino; os itens de dentro em aberto vão juntos.
- No celular, os botões têm nome curto (Hoje, a data do próximo dia útil, Data, Concluir, Cancelar, Excluir, Ver).
- Testes em `testes/teste_pendencias.py` e `testes/teste_revisao_hoje.py` (aviso no alto do Hoje, símbolo na primeira linha).

### Banco de pendências e períodos (pedido do Moisés, 17/12; 1.65.0)
- **Um registro pode ser para um período em vez de um dia:** mês, semana (segunda a sexta), intervalo de dias ou sem data. Vale para tarefas e eventos, e também para os passos de projeto. Notas, projetos e itens do Termo ficam de fora.
- **Dados:** o mês continua como no Registro futuro (`e.month` sem `e.date`, sem migrar nada). Semana, intervalo e sem data ficam em `e.janela = { tipo: 'semana' | 'intervalo' | 'aberto', de, ate }`, com `e.date` vazio. Semana e intervalo também guardam `e.month` do início, para aparecer no Registro futuro com o rótulo. Agendar para um dia apaga `e.janela`.
- **Onde se escolhe:** no Quando, abas Dia, Mês, Semana, Intervalo e Sem data. "Nova pendência" (página Pendências e o + do celular) abre o mesmo, sem a aba Dia. Na página Pendências, o campo "Nova pendência sem data" cria direto com Enter.
- **Hoje:** a faixa "Neste período: N" fica no alto, com o que está no período agora (o último dia em destaque) e os botões Hoje, Data e Concluir; no celular, só o ⋯. Sem data não entra na faixa, só a contagem ("Mais N sem data em Pendências."). Quando um período passa sem agendar, o aviso do alto diz "N pendências ficaram para trás".
- **Página Pendências:** grupos Neste período, Mais adiante, Sem data e Ficaram para trás (este junta os períodos que passaram e as tarefas de dias anteriores, como antes). O ⋯ de cada linha traz Mudar o período, Cancelar e Excluir.
- **Concluir uma pendência** registra como feita hoje. **Agendar** tira do período e põe no dia.
- **Projeto:** bloco "Planejamento" na página do projeto, com os passos que têm período, nos mesmos grupos, e um campo para planejar um passo novo (Sem data, Esta semana, Próxima semana, Este mês, Próximo mês). Período que passa do prazo final: avisa e aceita.
- Testes em `testes/teste_pendencias_periodo.cjs` (lógica, sem navegador: `node testes/teste_pendencias_periodo.cjs`).
- **Linhas de período (`.jrow`) seguem a regra do símbolo na primeira linha** (1.66.1): no computador, símbolo, rótulo e botões ficam centrados a 16 px do alto da linha (a primeira linha do texto), também com o texto em duas linhas; no celular, o símbolo e o ⋯ acompanham a primeira linha. Em Pendências, as linhas de dia (`.prow`) e as de período começam na mesma coluna (sem recuo lateral). As opções de mês e semana (Nova pendência e Quando) usam `accent-color: var(--accent)`, como as outras caixas. Teste de tela em `testes/teste_revisao_pendencias.py` (Hoje, Pendências, Nova pendência e Planejamento; 1440 e 390 px, claro e escuro).

### Subregistro com data própria (decisão do Moisés em 09/12)
- Um subregistro pode ter a sua data pelo **Quando** (agora disponível em qualquer registro aberto). Continua ligado ao principal (`e.dataPropria`).
- **No dia do subregistro:** o principal aparece **esmaecido por cima** (só leitura; clicar leva ao dia dele), com "→ data", e embaixo só o que é daquele dia (`contextosDoDia`). Vale para registros da Agenda e do Termo (ex.: o preparo da audiência no dia dele, com a audiência por cima).
- **No dia do principal:** todos os subregistros, com a data própria ao lado.
- Mover o principal leva junto os subregistros sem data própria; os que têm data própria ficam.
- **Pendências:** subregistro vencido entra, com o principal à frente ("Audiência ›"); levar para hoje, próximo dia útil ou outra data só muda a data própria (não migra nem tira do principal).
- Testes em `testes/teste_contexto.py`.

### Projetos (decisões do Moisés em 09/12)
- **Projeto é um registro principal** (`type: 'projeto'`, símbolo ◇): nome, início (`e.inicio`, padrão: o dia em que foi criado), prazo final opcional (`e.date`; sem ele, "em curso"; o botão "Tirar o prazo final" limpa), descrição (`e.desc`) e vínculos (`e.vinculos`: cadernos, listas, arquivos, itens do registro futuro).
- **Passos** são subregistros com data própria: aparecem nos seus dias com o projeto esmaecido por cima; no prazo final, o projeto aparece no dia. Passo depois do prazo final: avisa e aceita. Passos com período ficam no bloco Planejamento.
- **Menu Projetos:** "Com prazo final" (pelo prazo, com "faltam N dias", progresso das tarefas e próximo passo), "Em curso" e "Concluídos". **Página do projeto:** início, prazo final, progresso, vínculos, descrição e passos por data, com o campo de passo novo (tipo, texto, data).
- **Faixa discreta no Hoje:** projetos com prazo final nos próximos 7 dias (ou atrasados) e projetos em curso com passo para o dia.
- Funcionam em todas as agendas e no modo Todas as agendas (com o selo). Testes em `testes/teste_projetos.py`.
- **Faixa no Calendário (1.57.0):** cada projeto é uma faixa do início ao prazo final (`calProjetos`, `calFaixa`), em pistas fixas para seguir na mesma altura de um dia ao outro (as pistas vazias da semana ficam como espaço). No computador: faixa cinza discreta de 18 px que encosta nas bordas da célula, com o símbolo ◇ e o nome no dia do início e no começo de cada semana, "Prazo final" em amarelo no último dia; clicar abre o projeto. Em curso (sem prazo final): do início até hoje, com o fim aberto (esmaece); concluído: esmaecido. Projetos do Termo (audiência ou reunião com tarefas ligadas) também. No máximo 2 pistas por semana; o resto entra no "+N". O projeto não se repete como item no prazo final. **No celular:** linha de 3 px embaixo do número (amarela no prazo final), sem nome e sem clique próprio (tocar abre o dia). Teste em `testes/teste_projeto_calendario.py`.
- **Nome da faixa por cima dos dias seguintes (1.66.2):** no computador, o nome do projeto vai do dia em que aparece até o fim do trecho na semana (`--n` dias, medidos em `cqw` do `.cal`), por cima das células seguintes, em vez de cortar na largura de um dia; se o trecho acaba no prazo final, para antes do "Prazo final" (`--pjr`); o que não cabe termina em reticências. Clicar no nome, mesmo sobre o dia seguinte, abre o projeto. Por isso as células do calendário não cortam o conteúdo (`overflow: visible`). Teste em `testes/teste_revisao_calendario.py`.
- Próximo: demandas do Termo como projetos do escritório (todas as que têm algo aberto); audiência com tarefas ligadas como projeto pequeno, com início na primeira tarefa ligada (normalmente avisar o cliente) e prazo final no compromisso.

### Todas as agendas (modo, decisão do Moisés em 09/12)
- **Não é uma página: é um modo**, escolhido no seletor de agendas ("Todas as agendas"). Com ele ligado, todas as telas (Hoje, Calendário, Registro futuro, Pendências, Listas, Cadernos, Arquivos, Tags) juntam a pessoal e os ambientes, e cada registro principal leva um **selo discreto** com o nome da agenda. Escolher uma agenda no seletor desliga o modo. O modo fica lembrado no aparelho (`agendaInicial.todas`).
- **Tudo funciona como numa agenda só:** editar, concluir, migrar, subitens, arrastar e excluir. Cada mudança vai para a agenda de onde o registro veio.
  - subitem e cópia migrada ficam na agenda do registro de origem;
  - item arrastado para dentro de um registro de outra agenda passa para a agenda dele;
  - registro novo: vai para a agenda escolhida no registro rápido (Pessoal sempre presente; vem marcada a última usada, `agendaInicial.ultimaAgenda`) ou, ao criar com Enter a partir de um registro, para a agenda dele.
- **Como é feito:** `S` vira uma agenda composta com os mesmos objetos de cada agenda (`TODAS.tag` diz de quem é cada um). No `save()`, `todasDistribuir()` devolve a cada agenda o que é dela: a aberta salva e sincroniza como sempre (`dadosReais()`); as outras gravam a cópia deste aparelho (ou a cópia da nuvem, se ainda não foram abertas aqui) e mandam o que mudou pela fila `agendaInicial.filaOutras`.
- **Sincronização com o modo ligado:** a nuvem muda os objetos no lugar; o que chega depois da última montagem continua na agenda; o que a nuvem apaga não volta. Cadernos e arquivos de outra agenda abrem na própria agenda (o modo é desligado), para nunca enviar caderno sem o texto.
- Agenda de ambiente ainda não aberta no aparelho entra pela cópia da nuvem (`agendaInicial.previa@<id>`).
- Testes em `testes/teste_modo_todas.py`.

### Escritórios do Termo Inicial (etapa 2, decisões do Moisés em 09/12)
- **Cada escritório é uma agenda** (id `esc_<id>`), escolhida no seletor como a pessoal e os ambientes, e entra no modo "Todas as agendas" com o selo do escritório. A página-espelho de antes saiu.
- **O registro principal é o do Termo:** prazos, tarefas, audiências, reuniões, revisões, atos, medidas e recebimentos entram como registros, com o tipo à frente e, discretos, o número do processo e o cliente. Só existem na memória (`e.termo`): nunca são gravados nem enviados à nuvem da Agenda (`jsonAgenda`, `cloudItems`).
- **Tarefas do Termo ligadas a um item** (preparar audiência, comunicar ao cliente…) aparecem como subregistros dele, com a data própria ao lado.
- **A Agenda é um organizador autônomo:** subregistros, notas, listas, cadernos, arquivos, @ e tudo o mais que você criar no escritório ficam só na Agenda (sincronizados como num ambiente), sem criar nada no Termo. Se o item do Termo sai (concluído), o que estava dentro dele fica no dia.
- **Ações que vão ao Termo:** o símbolo conclui a tarefa, cumpre o prazo (pede a anotação, como no Termo) e registra a revisão; audiências e reuniões abrem os detalhes. A rota usa a mesma regra das telas do Termo (`src/lib/acoes`) e confere antes se o item ainda está como foi visto; se mudou, nada é gravado, a Agenda avisa e relê. Depois de cada ação, relê o escritório.
- **Editar no Termo (etapa 3, 09/12):** o lápis do item (ou o duplo clique / tocar e segurar no título) edita o que dá sem mexer em cálculos do Termo e salva lá: tarefa (título, data, responsável, prioridade, descrição), reunião (assunto, data, hora, local, link, participantes, pauta), audiência (data, hora, local, link) e prazo (responsável; as datas são calculadas no Termo). Vai só o que mudou, com o título/data/hora vistos para a conferência.
- **Hierarquia do Termo é fixa:** item do Termo e os subregistros vindos de lá não mudam de lugar nem de nível (`moverEntrada`, `moverVertical`, `indentEntry` recusam). Os subregistros criados na Agenda dentro deles funcionam como qualquer registro e não vão ao Termo.
- **Organização automática:** além das ligações gravadas no Termo, tarefas da mesma demanda que preparam um compromisso (preparar, comunicar/avisar o cliente, confirmar, intimar testemunha…) ficam dentro da audiência ou reunião mais próxima (até 30 dias depois); peças (petição, contestação, réplica, recurso…) dentro do prazo (`src/lib/agenda-inicial/organizar.ts`, no Termo).
- Configuração pronta: proprietário e sócios veem tudo; os demais, o que é seu mais as audiências e reuniões. Itens do Termo não entram nas Pendências da Agenda.
- **Feito no Termo, marcado na Agenda** (pedido do Moisés, 15/12; 1.51.0): a Agenda lê o escritório com `feitos: true` e o Termo devolve também o que já foi feito no período (tarefa concluída, prazo cumprido, ato feito, audiência ou reunião realizada, parcela paga), com `feito: true`. Esses itens entram como concluídos (×, riscados), sem prioridade, sem edição e fora das Pendências; o feito antes do período lido não volta. Tocar no × de uma tarefa concluída reabre no Termo (`tarefa-reabrir`); nos outros, abre os detalhes. A marcação chega na próxima leitura do escritório (a cada 5 minutos com a agenda aberta, ou ao abrir). Sem `feitos` (tela Agenda do Termo, versões antigas da Agenda), nada muda. Compromisso realizado com tudo feito deixa de ser projeto.
- Na rede da Cagece o Termo não abre: fica a última leitura, sem ações (decisão: a Cagece não é escritório).
- Testes em `testes/teste_escritorio.py` (Agenda) e `route.test.ts` da rota (Termo).

## 5. Arquivos

- **Clicar no nome abre o arquivo direto no programa do computador** (protocolo `agendainicial://`).
  - Sem ativação, aparece uma janela com o ativador baixável (`.cmd`, sem administrador), "Já ativei" e "Abrir no leitor da agenda" (com "sempre").
  - A escolha "programa ou leitor" fica em Configurações. No celular, abre sempre o leitor.
- **Pesquisa:** primeiro no nome, depois nas informações e, em segundo plano, no conteúdo. Os achados entram no fim, sem reordenar.
- Cadernos criados pela agenda não aparecem como arquivos.
- **Caderno aberto:** o título é um campo que quebra a linha (títulos longos ficam inteiros à vista). No celular, a barra de formatação fica numa linha só, que rola para o lado, sem a dica de teclado (# e @).
- **Mesmo objeto, mesmo desenho:** um caderno aparece com o mesmo cartão (`nbCard`) em Cadernos e na página da tag; listas fora da barra lateral aparecem em linhas de 32 px com o ícone de 16 px e a contagem de itens abertos.
- **Leitor interno:** tudo é lido no próprio aparelho, nada é enviado.
  - Formatos: PDF, Word (.docx), Excel (.xlsx, .xls, .ods), PowerPoint (.pptx), LibreOffice (.odt, .odp), RTF, CSV/TSV, e-mail (.eml), JSON/XML, imagens (inclusive SVG), áudio, vídeo, texto e .zip.
  - Documentos aparecem como folha de papel branca, também no modo escuro.
  - CSV: separador adivinhado (; , tab |), acentos em UTF-8 ou Windows-1252, números brasileiros alinhados à direita.
  - E-mail: corpo isolado (sem scripts) e sem buscar imagens da internet; aviso discreto com o botão "Mostrar imagens".
  - Arquivos de dentro de um .zip e anexos de e-mail abrem no mesmo leitor; o botão Voltar (ou Esc) retorna.
  - Formatos antigos sem leitor (.doc, .ppt, .msg, .pub, .vsd): mensagem curta, "Abrir no programa" no computador e "Baixar uma cópia" sempre.
  - Testes em `testes/teste_leitor.py`.
  - **No celular, o leitor ocupa a tela toda** (sem moldura) e a barra mostra só o nome do arquivo, o zoom (− +), compartilhar, baixar e **Fechar, sempre à vista**. O que é do computador (abrir no programa, mostrar na pasta, janela própria), a extensão e o caminho ficam escondidos. Teste em `testes/teste_revisao_leitor.py`.
- **Sem a pasta (celular, outro computador): o arquivo vem da nuvem para o leitor da agenda** (1.48.0). `fileOf()` baixa pelo `nuvemBaixar()`: OneDrive pelo `@microsoft.graph.downloadUrl` do Graph; Google Drive por `alt=media`, com o acesso de ≈1 h que o Termo entrega. Os últimos 6 ficam na memória enquanto o app está aberto.
  - O botão de nuvem (no alto do leitor e na linha do arquivo) continua abrindo no Drive ou no OneDrive. Os botões do programa do computador só aparecem com a pasta.
  - Arquivo que ainda não subiu: mensagem dizendo para abrir a agenda no computador onde ele foi anexado (ele sobe sozinho).
  - Pesquisa no conteúdo também nos arquivos da nuvem, até 15 MB cada e nunca com economia de dados ligada; o texto fica guardado no aparelho (IndexedDB) e não é baixado de novo.
  - No celular com a nuvem ligada, Arquivos não mostra o aviso da pasta. Testes em `testes/teste_nuvem_celular.py`.

## 6. Conexões

- **Uma seção só, em Configurações › Conexões.** Tudo o que liga a agenda a outra ferramenta fica numa lista: conta Google, chave da rede do trabalho, pasta Documentos, sincronização, abrir arquivos no computador e notificações do sistema.
- **Sincronização: uma conta só para tudo** (decisão de 03/12).
  - Escolhe-se a conta uma vez: **Google** ou **Microsoft**.
  - Com Google, caixas para **anexos no Google Drive**, **eventos no Google Agenda** e **colegas da equipe nos Contatos do Google**. Um clique em "Conectar conta Google" abre a tela do Google uma única vez, com o que estiver marcado.
  - Com Microsoft, só os anexos (OneDrive, conectado no Termo Inicial). Agenda e contatos ficam com a conta Google.
  - A credencial fica cifrada no servidor do Termo Inicial (`/api/agenda-inicial/google` para conectar; `/api/agenda-inicial/nuvem` entrega acesso de ≈1 h, inclusive `gagenda` para o Google Agenda e os Contatos). A mesma conta passa a valer no Termo. Na rede do trabalho, o acesso passa pela ponte; conectar a conta, só fora dela.
  - **Google Agenda sem Apps Script:** a agenda fala direto com o Google. A agenda do Google é escolhida numa lista (a com o nome de antes, "Cagece", é escolhida sozinha) ou criada ("Agenda Inicial"). Eventos enviados pelo antigo script (id com "@") são reconhecidos pelo iCalUID e continuam ligados.
  - **Contatos:** os colegas da equipe vão para o marcador "Equipe · Agenda Inicial" (o app só mexe nos contatos que criou), uma vez por dia ou pelo botão "Levar os colegas agora".
  - **Anexos:** sobem na hora em que são anexados; se a nuvem não estiver pronta, ficam pendentes e são reenviados sozinhos.
  - Cada linha mostra o ponto de situação (verde ligado, amarelo falta, vermelho erro ou bloqueado, cinza opcional), o nome, a situação em uma linha e o botão.
  - O que precisa de passos (Google Agenda, escolha da nuvem, colar a chave) abre embaixo da própria linha, sem levar para outra página.
  - Na lista, os botões são neutros; o amarelo fica para o assistente.
  - O que não vale no aparelho some (o ativador no celular) ou fica sem botão (a pasta onde o navegador não grava).
- **Assistente "Conectar tudo":** passa por cada conexão em sequência, com Pular, Voltar e pontos de progresso. Sempre disponível pelo botão da seção. Se a conexão sair da página (login do Google), o assistente volta ao mesmo passo.
- **Oferecido uma vez em cada aparelho, na primeira abertura** (no fim do tutorial, ou depois da primeira sincronização), **e só se nada deste aparelho estiver ligado** (pasta, abrir arquivos, notificações).
  - Conta nova: "Conectar tudo" completo.
  - Conta já usada em outro aparelho: **"Conectar este aparelho"**. O que é da conta vem sozinho pela sincronização (anexos, agenda e contatos) e aparece como "Já conectado"; pede-se só o que falta e depende do aparelho.
  - **A pasta Documentos (Explorador) é sempre indicada à mão em cada computador.** Abrir arquivos e notificações também são por aparelho (o navegador e o Windows exigem o clique da pessoa).
  - Aparelhos já usados antes da 1.32 não recebem a oferta.
- **Tutorial em aparelho novo:** espera a primeira sincronização (até 30 s; sem internet ou com erro, segue), porque a marca "tutorial feito" vem da nuvem. Não reabre se já estiver na tela. Teste em `testes/teste_aparelho_novo.py`.
- **Conexão nova entra nessa lista** (definição `CX` no código), com situação, botão e, se preciso, o detalhe.

## 7. Proteção dos dados (decisão de 09/12, depois da perda de registros migrados)

- **Só se apaga na nuvem o que a pessoa apagou.** Cada exclusão feita por uma ação neste aparelho entra no diário `SYNC.apagados` (comparando a agenda entre um `save()` e outro). Na sincronização, o que sumiu da agenda **sem** estar no diário não é apagado: sai de `SYNC.sent` e a agenda é lida de novo da nuvem inteira, e o registro volta.
- **Trocas da agenda inteira não apagam nada:** cópia da pasta (Documentos sincronizado entre computadores), outra aba ou janela gravando uma versão mais antiga, importação. Depois de cada troca, `marcarBase()`.
- **Com a nuvem ligada, a pasta é só cópia:** a agenda nunca é substituída pelo arquivo da pasta (antes, `checkDiskChanged` substituía e a sincronização apagava na nuvem o que faltava no arquivo; foi a causa provável da perda de 08–09/12).
- **Lixeira:** o que é apagado fica 30 dias neste aparelho (`agendaInicial.lixeira[@ambiente]`). Configurações › Dados e arquivos › **Recuperar registros apagados** mostra a Lixeira e, no computador com a pasta, as cópias diárias (`dados/backups`) dos últimos 21 dias; o recuperado volta também para os outros aparelhos.
- "Levar para o ambiente" marca de propósito tudo o que sai da agenda de origem como apagado.
- A janela "Recuperar registros apagados" mostra cada linha em colunas: caixa, símbolo do registro, data e texto, e a origem (Lixeira ou cópia da pasta) à direita (`label.recrow`, que precisa vencer o `label.chk`).
- Testes em `testes/teste_perda.py`.

### Equipe sem ambientes (decisão do Moisés em 10/12)
- Na agenda pessoal, a página Equipe sem nenhum ambiente explica como começar e tem o botão **Criar ambiente** ali mesmo (sem conta: **Entrar com o Google**).
- Convites recebidos aparecem na página, com **Ver convite**; com ambientes ou convites, o Criar ambiente vai para o alto da página.
- Testes em `testes/teste_equipe.py`.

## 8. Como trabalhar

- **Antes de cada etapa grande,** explicar de forma esquematizada e esperar a aprovação. Para ajustes pedidos diretamente, fazer.
- **Testar antes de publicar** ("teste antes, teste antes"):
  - Playwright, com `localStorage agendaInicial.conta = 'teste'` (pula a entrada e o tutorial);
  - telas mexidas em 1440 px e em 390 px (iPhone), no claro e no escuro, sem erros no console;
  - rodar os testes antigos (pasta `testes/`, com o servidor local na porta 8765).
- **Publicar:**
  - subir `APP_RELEASE` em index.html e o `CACHE` em sw.js;
  - registrar as novidades com `python3 ferramentas/versao.py <versão> "nota 1" "nota 2"` (linguagem simples; o que vem antes dos dois-pontos vira o título na tela de Novidades). O script põe as notas da versão anterior no histórico; não edite `notes` à mão;
  - fazer commit e push na main (GitHub Pages);
  - conferir se o versao.json publicado mostra a versão nova.
- **Banco:**
  - migração em `supabase/`, testada no PGlite com as do Termo Inicial;
  - nunca aplicar sozinho: o Moisés aplica.
- **Novidades** em ordem de versão, da mais nova para a mais antiga (versões publicadas fora de ordem não embaralham a tela).
- **Testes que fingem uma conta** (`CLOUD.user` de mentira) iniciam antes o cliente do Supabase (`await cloudClient()`) e respondem a nuvem com uma rota falsa: o cliente avisa "sem sessão" ao iniciar e zeraria a conta no meio do teste.
- **Registro das decisões:** novas regras vêm para este arquivo. O andamento e o plano ficam em `claude/agenda-inicial-planejamento.md`, no projeto do claude.ai.

## Modo embutido (dentro do Termo Inicial) — 1.45.0
- O Termo serve a Agenda no próprio endereço (`/apps/agenda-inicial/index.html?embutido=1`) e a mostra numa moldura, com o menu dela na barra lateral do Termo ("‹ AGENDA INICIAL").
- `EMB` só vale com `?embutido=1` **e** dentro de uma moldura; aberta direto, nada muda. Sem service worker no modo embutido.
- A Agenda esconde a barra lateral e as abas do celular e manda ao Termo (`fonte: 'pacote-app'`): `pronto`, `menu` (só quando muda; ids `v:<tela>`, `l:<lista>`, `a:<ação>` — amb-menu, list-new, m-novo), `local` (`#tela` ou `#escritorio=<id>&v=<tela>`, para o "abrir fora") e `abrir-no-termo` (links para termoinicial.vercel.app, menos /api).
- Recebe do Termo (`fonte: 'termo'`, só da janela-mãe e da mesma origem): `tema` (não é gravado nas configurações), `ir` e `contexto` (escritório em uso).
- Login: o Google não abre em moldura; `cloudLogin` abre uma janela (`?embutido=1&login=1`) que entra, guarda a sessão (mesma origem) e fecha; a moldura recarrega. Uma vez por computador.
- Pasta Documentos e notificações precisam ser autorizadas de novo dentro do Termo (outro endereço para o navegador).

## Projetos do Termo — 1.46.0
- Montados na hora a partir dos itens do Termo na agenda do escritório (`termoProjetos()`), sem gravar nada.
- **Compromisso** (audiência ou reunião) com tarefa do Termo ligada: prazo final = data do compromisso; início = data da primeira tarefa ligada (normalmente avisar o cliente).
- **Demanda** com algo aberto: projeto em curso com os itens dela.
- Aparecem em Projetos (seção "Do Termo Inicial"), na faixa de projetos do Hoje (compromissos com prazo final em 7 dias) e abrem na tela `tproj`, com "Abrir no Termo". Os seus subregistros dentro dos itens contam como passos; a hierarquia do Termo não muda.

## Sincronização, prioridade, mover e @ — 1.46.2
- **Impressão digital estável** (`hashObj`: chaves em ordem). A nuvem (jsonb) devolve as chaves em outra ordem; antes, perfil, ponto e Google pareciam sempre alterados, eram reenviados a cada sincronização e a versão de um aparelho apagava a do outro. `syncMigrarHash()` converte o que já foi enviado sem reenviar (SYNC.hv = 2).
- **Leitura com 3 minutos de folga** sobre `SYNC.pulled` (transações que terminam fora de ordem); o que já está igual é ignorado. Sincroniza a cada 30 s com a tela aberta. Teste `testes/teste_sync_ordem.py`.
- **Prioridade no topo também para projetos e passos:** no Hoje, os grupos de projeto/principal com algo prioritário em aberto vêm logo após os prioritários do dia; projeto ganha "Prioridade" na janela; lista de Projetos e faixa põem os prioritários primeiro; a página do projeto tem a seção Prioridades.
- **Mover:** dentro de um registro de outro dia (projeto ou principal por cima), o registro fica no seu dia como subregistro com data própria; irmãos de um passo com data própria são os do mesmo dia; a posição vale dentro do bloco de prioridade (e dos concluídos, se no fim), com aviso.
- **@ nos campos simples** (registro rápido, subregistro, passo do projeto, registro futuro, descrição do projeto): o campo mostra "@Nome" e, ao registrar, vira a citação (`comRefs`). Na descrição do projeto entra a marca da citação.
- **Vínculos do projeto** em linhas de 32 px (ícone, tipo, nome com reticências). Teste `testes/teste_prioridade_mover.py`.

## Aparelhos sem login do Google (conexão por código) — 1.49.0, migração 0008
- Substitui a chave única da ponte (gerar outra derrubava o computador do trabalho). Cada aparelho tem a sua chave, criada nele mesmo; no banco ficam só os resumos (`agendainicial_chaves`, agora várias por pessoa, com nome e último envio).
- Num aparelho conectado com o Google: Configurações › Conexões › Aparelhos sem login do Google › **Gerar código** (8 letras, 15 minutos, uso único; `agendainicial_codigo`). A mesma linha lista os aparelhos e permite desconectar (`agendainicial_aparelhos`, `agendainicial_aparelho_remover`).
- No aparelho novo (tela de entrar › "Na rede do trabalho…" ou Conexões): digita o código; a ponte chama `agendainicial_ponte_parear` (a ponte já repassa qualquer `agendainicial_ponte_*`), que troca o código pela chave do aparelho. A chave longa antiga continua aceita.
- Chave recusada: aviso claro e campo para um código novo. Teste `testes/teste_ponte_chave.py`.

## Etapa 3, passo 1 — @ Pessoas e envio (1.50.0, migração 0007 aplicada em 14/12)
- Colegas vêm de `inicial_partilha('pessoas')` (na rede do trabalho, `agendainicial_ponte_partilha`), guardados em `agendaInicial.pessoas` e renovados a cada 10 min junto com a sincronização (`pessoasPuxar`). Sem colegas, o @ não mostra Pessoas.
- No @ dos registros (e nos campos simples que viram registro), a seção **Pessoas** vem primeiro: foto, nome e função, com "entra direto" (designado) ou "pedido". Numa agenda de ambiente, só os membros dele; na pessoal, todos os colegas (sempre pedido). Filtro "@pessoa nome". Não vale em cadernos nem na descrição do projeto.
- Guardado como `@[Nome](pes:uuid)`; a peça mostra a foto e o nome atual.
- **Envio:** ao salvar, `partilhasEnviar()` (1,5 s depois) manda cada registro com pessoas cujo texto, data, hora ou pessoas mudaram (`e.envio.h`), com o ambiente da agenda do registro (`ambDaAgenda`). O banco decide pedido × designado. Aviso "Pedido enviado para…" ou "Designado para…" só para quem é novo. Sem conexão, tenta de novo na próxima sincronização; pessoa fora do ambiente: aviso e não reenvia.
- Itens do Termo não enviam. Teste `testes/teste_partilhas_mencao.py`.
- Passos seguintes: caixa (pedidos com Aceitar/Recusar no sininho e no Hoje, designados entrando no dia com o selo "de Fulano", concluir avisando o outro lado) e Arquivos › Compartilhados comigo.

## Etapa 3, passo 2 — caixa de entrada das menções (1.52.0)
- `partilhasPuxar()` lê a caixa (`partilhaRpc('caixa', { desde })`) a cada sincronização; guarda em `agendaInicial.partilhas` (`PART.itens`).
- **Pedido pendente:** faixa "Pedido(s) para você" no Hoje, com Aceitar / Recusar (`ped-sim`, `ped-nao` → `responder`). O sininho recebe o aviso pelo banco.
- **Aceito ou designado:** vira registro (`partAplicar`) na agenda de onde veio (ambiente do envio; sem ambiente, a pessoal). Se essa agenda não estiver aberta (ou com Todas as agendas ligado), entra quando for aberta (`trocarAmbiente`). O registro leva `e.partilha = { id, de, deNome, modo, h, st }`, o selo tracejado "de Fulano" e os subitens de primeiro nível; o banco é avisado (`aplicado`).
- **Reenvio** muda o texto, a data e a hora da cópia (o texto é de quem enviou). **Cancelado** por quem enviou: selo "cancelado" e aviso.
- **Concluir/reabrir:** ao salvar, `partEstadosEnviar()` manda `concluir`/`reabrir` da cópia e também do registro de origem de quem enviou; quando o outro lado conclui, a cópia conclui (e reabre).
- **Quem enviou** vê no registro de origem um selo por pessoa: "Ana: aceitou / recusou / concluiu / aguardando".
- Teste `testes/teste_partilhas_caixa.py`.

## Altura dos campos — 1.52.1 (aprovado pelo Moisés em 14/12)
- **Celular:** campos de uma linha (`input.inp`, `select.inp`, registro rápido) com **36 px** e letra de **16 px** (bons para o dedo; o iPhone não amplia). Os botões e tipos ao lado dos campos (registro rápido, passo do projeto, Conexões, tela de entrar) também com 36 px. Exceção: o seletor da barra do caderno fica com 28 px, para a barra caber numa linha.
- **Computador:** todos os campos com 28 px (`--row`); o registro rápido, que tinha 30, passou a 28.
- O `maximum-scale=1` do iPhone continua, por causa dos registros editados no próprio texto (letra do tamanho escolhido).

## Pasta no celular (1.52.2)
- No telefone (`FS_TEL`, pelo navegador) a pasta não é usada: `fsSupported` fica falso e o estado é `unsupported`. O celular não guarda a autorização da pasta e pedia de novo a cada abertura. Lá os dados ficam no aparelho e na nuvem, e os arquivos abrem pelo Drive/OneDrive. Não voltar a pedir a pasta no telefone. Teste `testes/teste_pasta_celular.py`.

## Etapa 3, passo 3 — listas e cadernos compartilhados (1.53.0, sem migração)
- **Compartilhar:** botão de pessoas na barra da lista e do caderno (no celular, "Compartilhar com colegas" no ⋯ da lista; no caderno, o mesmo botão na barra). A janela mostra "Com quem está" (com **Parar**) e os colegas que faltam (`pessoasDaAgenda` da agenda do objeto); sem colegas, explica e leva à Equipe.
- Vai pela mesma caixa da etapa 3 (`partilhaRpc('enviar', { tipo: 'lista' | 'caderno' })`; o banco grava `modo: 'compartilhado'`, estado `aceito`, aviso "compartilhou … com você"). Cópia em `item`: lista `{ nome, resumo, itens: [{ t, d, n }], notas }`; caderno `{ nome, resumo, md, cortado }` (texto até 150 mil caracteres).
- O dono guarda `o.compart = { para, h }`. **O que mudar chega sozinho:** depois de cada `save()`, `compReenviar()` reenvia o que mudou (sem novo aviso no sininho). Excluir a lista ou o caderno para de compartilhar com todos.
- **Selo nos seus compartilhados:** "· 👥 Ana e João" na linha de baixo do título da lista e do caderno (abre a janela) e o símbolo de pessoas no cartão do caderno.
- **Quem recebe:** Arquivos › **Compartilhados comigo** (linhas de 32 px; 48 px no celular), com nome formatado, quem enviou, ambiente e data. Abre a tela `compart`, **só leitura** (caixas desligadas; caderno sem edição), com **Tirar da minha lista** (`cancelar` → recusado; o original continua com quem enviou). O aviso do sininho de compartilhamento abre direto o item.
- No título da barra de cima, o nome vai sem as marcas (`semFmt`).
- Falta (passo 3b): arquivos, com permissão de leitura no Google Drive/OneDrive do dono para o e-mail da pessoa.
- Teste `testes/teste_partilhas_compart.py`.

## Arquivos compartilhados (1.54.0, etapa 3 passo 3b)
- Arquivo compartilhado = permissão de leitura no Google Drive/OneDrive do dono para o e-mail do colega (`compPermitir`: Drive `permissions` com `role: reader` e sem e-mail de aviso, com aviso só quando o e-mail não tem conta Google; OneDrive `invite` com `roles: [read]`, `requireSignIn`, sem convite). O id da permissão fica em `f.compart.perm[pessoa]`; Parar tira (`compRevogar`, DELETE) e cancela na caixa.
- Vai pela mesma caixa (tipo `arquivo`, item `{ nome, arquivo, tamanho, prov, url, id }`); mudar o título reenvia sem nova permissão. Só arquivos que já estão na nuvem; os outros explicam.
- Onde: botão de pessoas na linha do arquivo (só com a nuvem e a conta), "compartilhar com colegas" na ficha (celular); símbolo ao lado do nome. Quem recebe: Compartilhados comigo, ícone de 16 px pelo tipo, tela com "Abrir no Google Drive/OneDrive". Teste `testes/teste_partilhas_arquivo.py`.

## Chat do Pacote Inicial (1.55.0, etapa 4 passo 3)
- O mesmo chat do Termo (servidor Convex do msagem, `CHAT_URL`), em JS puro: cliente `assets/lib/convex.browser.js` (convex 1.27.3, `lib('convex')`), módulo `CHAT` / `chatIniciar()` (chamado a cada sincronização; idempotente).
- Entrada: `auth:signIn` com `provider: pacote` e `{ token }` (sessão do Supabase) ou, com `CLOUD.via === 'ponte'`, `{ chave: ponteChave() }`. Tokens do Convex Auth em `agendaInicial.chat.tokens` (com o dono); `chatToken()` renova pelo refresh e, se falhar, entra de novo. Troca de conta: `chatSair()`.
- Tela em `#chat` (fora do `render()`): o campo de texto e a busca não são refeitos (não perdem o que se escreve). Lista, abas (3 abertas; o resto minimizado), status, filtro por tag, busca, + amigo (pedido). Celular: botão de 48 px acima da `.tabbar`, lista e conversa em tela cheia (conversa acima da lista). Camadas: 35/36/37, abaixo do leitor (40) e das janelas (60). A barra de formatação da agenda não aparece no chat.
- `EMB` (embutida no Termo): sem chat. Teste `testes/teste_chat.py` (Convex simulado; direto e ponte; 1440 e 390, claro e escuro; embutida).
- Offline (1.55.1, regra do msagem): `pacote.contatos` devolve `offline: true` e nenhuma pessoa; conversas e lidas não chegam até outro status. A lista some e aparece "Você está offline" (Ficar disponível / Entrar como invisível); abas fechadas; sem contagem na barra. Para quem escreve: "recado deixado" na última mensagem não lida a alguém offline.
- Desenho aprovado em 16/12 (1.56.0, igual ao Termo): barra "Chat (N disponíveis)" sempre no rodapé, lista em cima dela (`.chat-lado`); conversas e abas minimizadas à esquerda. Lista em grupos Disponíveis / Offline (recolhido). Mensagem pessoal sob o nome (clique, Enter salva, Esc desiste → `pacote.salvarRecado`). Engrenagem: configurações guardadas no msagem (`pacote.preferencias` / `salvarPreferencias`), valem no Termo e na Agenda: amigos, quem não entrou, lugares ocultos, ao abrir ficar…, Enter envia, som, começar aberta, compacta. Chamar atenção (`pacote.chamarAtencao`, só Disponível/Ausente); quem é chamado recebe por `pacote.atencoes` e a janela balança. Mensagem nova com a conversa fechada vira aba minimizada que pisca (3 vezes) e som curto (WebAudio) se ligado. Situação na última mensagem minha: Entregue / Lida / Recado deixado. Clipe e microfone desligados (próxima etapa).
- Cartão da pessoa (1.58.0): a foto (lista e conversa) é botão próprio e abre `.chat-card` com `pacote.cartao` (assinado enquanto aberto): status, @usuário, mensagem pessoal, "online há x" (`onlineEm`: última vez visível, só se a pessoa deixa — configuração "Mostrar quando estive online", `mostrarVisto` — e nunca andando enquanto Invisível), trabalho em cada lugar (função, cargo, setor, OAB, desde; Supabase 0010), e-mail, aniversário e redes (só amigos, do "Seu cartão" do msagem), amigos desde; Conversar, Chamar atenção (saiu do cabeçalho da conversa), Adicionar como amigo. Da lista, abre ao lado dela; da conversa, preso à foto; no celular, folha que sobe. Esc ou clique fora fecha.
- Lista em abas e seções (1.59.0, igual ao Termo): seletor Todos | Trabalho | Amigos (1.59.1: "Colegas" virou "Trabalho"; Amigos some sem amigos visíveis). Trabalho: uma seção por escritório/ambiente (a pessoa aparece em cada lugar). Amigos: quem não tem seção fica solto no topo, sem cabeçalho (1.59.1), e depois as seções personalizadas do msagem (`pacote.secoes`, criar/renomear/ordenar/apagar nas configurações; escolher no cartão do amigo; apagar devolve o amigo ao topo). Todos: Trabalho e Amigos com essas subseções, ou só Disponíveis/Offline (`prefs.todos`). Offline numa seção no fim ou no fim de cada seção, em cinza (`prefs.offline`). Seções recolhem; aba e seções fechadas lembradas no aparelho (`agendaInicial.chat.aba` / `.fechados`; Offline começa fechado). `chatGrupos()` espelha `montarGrupos` do Termo. A mensagem pessoal ganhou uma linha só dela no cabeçalho, com o campo inteiro ao escrever.
- Arquivos, áudios e menções (1.60.0, igual ao Termo; servidor `pacote.urlEnvio` + `pacote.enviarArquivo`, menções em `pacote.enviar`): clipe, arrastar para a conversa ou colar imagem (até 25 MB, armazenamento do msagem); microfone grava até 5 min com a onda real (48 barras, `voiceMessages`) e o player toca com um só `<audio>` (`CHAT_SOM`, a tela pode ser refeita sem parar o som). Mensagem de arquivo: imagem em miniatura, PDF abre em nova aba, o resto baixa. **@** abre a lista (`chatOpcoesMencao`): Pessoas, Arquivos e Cadernos da agenda (só na Agenda). Pessoa citada vira botão que abre o cartão (o citado não é avisado). Arquivo/caderno citado: ao enviar, se a pessoa (achada pelo e-mail do cartão em `PES.lista`) ainda não tem acesso, pergunta "Compartilhar … (só leitura)?" e usa `compEnviar` (Drive/OneDrive ou cópia do caderno em Compartilhados comigo); quem não está num ambiente seu recebe só o nome. **#tag** vira link para a página da tag. Teste em `testes/teste_chat.py`.
- Anexos no leitor (1.61.0, igual ao Termo): imagem e cartão do anexo são botões (`data-ca="anexo"`) que abrem o leitor da agenda por cima da página (`chatAbrirAnexo`); `fileOf` traz a cópia do endereço do msagem para a memória (`chatBaixarAnexo`, sem cookies) e a barra mostra "anexo do chat". O ícone ao lado do cartão baixa. Sem a cópia, o leitor avisa e "Abrir em janela" (`openWindow`) abre o endereço numa aba. Áudio continua no player da mensagem.
- Ações do registro (1.62.0): só 5 botões à vista e um último ⋯ com o resto em seções (`ACOES_SECOES`, `acoesRegistro`). Compartilhar registro principal com colegas do ambiente (`compComTodos`, caixa `inicial_partilha_de`, tipos `registro` para fazer e `registro_leitura` só ver; Supabase 0011).
- **Ações do registro no celular (1.62.2):** na folha, cada ação cabe numa linha de 48 px, com o nome curto (`ACOES_CURTO` / `acaoCurta`, no `data-c` do botão; o título longo continua no computador). "Tipo, posição e nível" abre uma folha própria (`folhaTipo`, ação `ef`): Tipo (o atual em amarelo), Subir/Descer e Voltar um nível/Virar subitem lado a lado (o que não vale fica apagado, sem sumir), Numeração e "Vincular a evento…", sem atalhos de teclado — o mesmo desenho das ações do item da lista. Teste `testes/teste_acoes_celular.py`.
- Guardar anexo do chat (1.62.0, `GA`/`gaAbrir`/`gaGuardar`): o arquivo recebido vai para Arquivos e, se quiser, é ligado a um registro, projeto, caderno ou lista.
- Avisos do chat (1.62.0, "Mensagem Inicial"): service worker próprio em `mensagem/sw.js` (escopo `mensagem/`), inscrição Web Push no msagem (`chatInscrever`/`chatDesinscrever`, `CHAT_VAPID`), separado dos avisos da agenda. Seguem o status (`CHAT_AVST`: Disponível, Ausente, Ocupado e Offline com a página fechada), com toque (`CHAT_TOQUES`, padrão Inicial), vibração (`CHAT_VIBRA`) e alerta na tela; tudo em `pacote.preferencias`, igual ao Termo.
- Status com a página fechada (1.62.0): a página manda `pacote.sinal({ visivel, instalado })` a cada 60 s; o servidor (`pacotePresenca`) mostra Ausente 3 min depois do último sinal e Offline depois de "Ao fechar a página" (`CHAT_AO_FECHAR`: na hora, 30 min, 1 h padrão, 2 h, 4 h). App instalado segue a regra do msagem. Ao abrir, "Ao abrir ficar" (padrão Disponível; o antigo "com o último status" vale como Disponível até a pessoa escolher de novo).
- Toque Inicial (1.62.0, `CHAT_TOQUE.inicial`): Lá (880 Hz) e Mi (1318,5 Hz) em seno, com um gêmeo levemente desafinado e um toque curto de martelo; "chamar atenção" toca duas vezes. Com a página fechada vale o som do sistema; no Android a pessoa pode escolher `mensagem/toque-inicial.wav` nas configurações de notificação do Chrome.
- Separadores em textos novos da tela: só "-" ou ":" (nunca "·", "/" ou "|").

## Chat no celular: menu, engrenagem e teclado (1.62.1, aprovado em 17/12)
- O menu de status (.chat-menu) abre com left:0 a partir do status, para caber na tela; no fim, separador e o item "Configurações do chat" (data-ca="config").
- CHAT_IC.engrenagem: engrenagem de 8 dentes (a anterior parecia um sol). O Termo usa o mesmo desenho.
- chatViewport(): com o teclado do Android aberto, visualViewport grava --chat-vt (offsetTop) e --chat-vh (height); no celular, .chat-lista e .chat-conv.cel usam top/height dessas variáveis, então o cabeçalho fica no alto e a barra de escrever logo acima do teclado. Se a conversa estava no fim, continua no fim.
- Teste: testes/teste_menu_status_jsdom.cjs (PC e CEL=1).

## Atalhos no ícone do app (1.66.0, aprovado em 17/12)
- manifest.webmanifest shortcuts: Novo registro (./#novo), Hoje (./#hoje), Calendário (./#cal), Chat (./?chat=). Ícones em assets/atalhos/<nome>-96.png e -192.png: fundo grafite, traço claro, sem cor.
- ./#novo: start() vai para o Hoje e abre a folha Novo registro (celular, ACT['m-novo']) ou põe o cursor no registro rápido (computador).
- ?chat= vazio: CHAT.abrirLista; ao entrar no chat, a lista abre (CHAT.aberto e chatGravar('aberto')). ?chat=<id> continua abrindo a conversa.
- O celular só mostra atalhos novos quando o Chrome atualiza o app instalado (em geral até um dia depois de abrir); se não, reinstalar.

## Busca, menu recolhível, ? de atalhos, virar caderno e projeto por tag (1.67.0, aprovado em 22/12)
- Busca em tudo: botão Buscar no alto do menu (no celular, no Menu; dentro do Termo, item Buscar) e Ctrl+K em qualquer tela (menos no chat). Painel #bgp: grupos Registros (com subregistros, Termo e descrição), Projetos, Cadernos (título e texto), Listas (título, anotações e itens), Arquivos (nome, título, descrição e tags), Anotações do dia e Tags. Sem acento e sem maiúscula; várias palavras = todas precisam aparecer. Setas escolhem, Enter abre, Ctrl+Enter abre a página Busca (VIEWS.busca), Esc fecha. Até 5 por grupo no painel; a página mostra tudo e procura também dentro dos arquivos (buscarArquivos, progressivo). Abrir registro vai ao dia (ou ao projeto, Registro futuro ou Pendências), abre os de cima recolhidos e realça a linha (.achado).
- Menu recolhível (só computador, fora do Termo): botão no alto do menu ou Ctrl+\, guardado em agendaInicial.menuRecolhido. 56 px, só ícones, nome e contagem no title; ponto amarelo pequeno quando há contagem; as listas viram um ícone que abre #fmenu.listamenu com Nova lista.
- ? de atalhos: só computador e campo com 240 px ou mais. Botão .kq (tabindex -1, não pega o Tab nem o foco) no canto direito do campo, que ganha .kq-campo (padding-right). Campos fixos em KQ_CAMPOS; registro e item de lista só enquanto estão em edição. Passar o mouse mostra o cartão #kqcard; clicar fixa; Esc ou clique fora fecha. "Mais dicas" (registro rápido e nova lista) traz as dicas que ficavam no ⓘ, que saiu desses dois campos. "Todos os atalhos" leva a Configurações › Atalhos de teclado.
- Virar caderno: tamRegistro soma texto e descrição do registro e de todos os de dentro, sem marcas. Limite em S.settings.cadernoLimite (400, 600 ou 1000; padrão 600, em Configurações › Aparência). Acima dele: botão "Virar caderno" no registro mais alto que passou (não repete nos de dentro) e no ⋯ (Organizar). Não vale para itens do Termo, projetos e registros recebidos de colegas. Janela: Levar os itens de dentro (o registro fica com o caderno ligado) ou Só copiar. Ficam no registro mesmo levando: data própria, Google Agenda, compartilhados ou enviados a colegas, e os que estão acima deles. O caderno leva tarefas como "- [ ]" e "- [x]", numerados, eventos, horários, datas próprias, #tags (também em f.tags), @citações (agenda:tipo/id) e os arquivos em lista; os arquivos dos itens levados passam a ficar ligados ao registro. Aviso com Abrir e Desfazer (devolve os itens e apaga o caderno).
- Projeto a partir de uma tag: botão "Criar projeto com esta tag" na página da tag. Janela do projeto com nome (tag sem hífen, inicial maiúscula), início (a data mais antiga dos registros abertos, se antes de hoje) e "Levar junto", tudo marcado: registros abertos de cima viram passos e ficam no dia deles (dataPropria quando a data difere do prazo final); itens do Registro futuro, cadernos, listas e arquivos viram vínculos; o projeto leva a tag. Em Todas as agendas, só os itens da agenda escolhida.
- Teste: testes/teste_busca_menu_caderno_tag_jsdom.cjs (PC, CEL=1 e TEMA=dark).

## Revisão das telas da 1.67.0 (1.67.1, tarefa diária de 22/12)
- **Rótulo e "opcional" na mesma linha:** em `.mform`, o rótulo de um campo com complemento (`<small>opcional</small>`) vai dentro de um `<span>`, para o complemento ficar ao lado e o campo não descer em relação ao vizinho da `.dupla` (Início e Prazo final na mesma altura). Bloco vazio (o "Tirar o prazo final" escondido) não ocupa espaço (`:has(>[hidden])`).
- **Opções em caixas** (`label.chk` dentro de `.mform`) ficam separadas por 4 px (nunca encostadas, com borda dupla), e a explicação (`small`) começa na mesma coluna do texto da opção.
- **Listas de atalhos** (Configurações › Atalhos de teclado e cartão do ?): coluna das teclas com 96 px fixos, para as descrições começarem na mesma coluna em todos os blocos.
- **Busca no celular:** filtros numa linha só, que rola para o lado, com 32 px; título do resultado em até 2 linhas (no computador, uma linha com reticências).
- **Trecho de caderno** (busca e prévia, `mdLimpo`): o # de título sai e o título termina com ":"; o # das tags fica (#consignado).
- **Menus que abrem ao lado do menu recolhido** começam fora da faixa dele (6 px depois da borda).
- **Rótulos curtos ao lado do texto** (linhas de período, `.jrow .jr`): coluna de 192 px e uma linha só, com reticências; o rótulo depende da data ("Próxima semana: 28/12 a 01/01") e não pode quebrar e descer.
- Teste `testes/teste_revisao_busca.py` (1440 e 390 px, claro e escuro).

## Barras de rolagem discretas (1.67.2, aprovado em 22/12)
- color-scheme no :root conforme o tema (claro, escuro e automático): barras e campos do sistema seguem o tema.
- Computador: todas as barras finas (scrollbar-width thin), puxador var(--border) sobre fundo transparente, var(--faint) com o mouse sobre a área; ::-webkit-scrollbar de 8 px sem setas para navegadores antigos. Quem já esconde a barra (.nb-bar, .chat-filtros, .bgfil no celular) continua escondendo.
- Menu lateral: barra transparente até o mouse passar sobre o menu, com scrollbar-gutter stable. Menu recolhido: sem barra (56 px não comportam a barra com os ícones no centro); rola pela rodinha.
- Celular: sem mudança (barras do sistema).

## Revisão da página do evento, do Menu do celular e do Ponto (1.67.3, tarefa diária de 23/12)
- **Quando do evento no celular em linhas fixas** (`.evq` em grade de 3 colunas): a data na largura toda; início, "até" e término numa linha; a data de término (ou "+ outra data de término") na linha de baixo. Campos que andam juntos não podem quebrar deixando a palavra de ligação solta no fim da linha. No computador, tudo numa linha só.
- **Na página do próprio evento, o chip dele não se repete** nos registros vinculados (`chipsEvento` pula o evento aberto); a citação @ no texto continua, porque é parte do texto.
- **Menu do celular numa margem só:** seletor de agenda, Buscar (48 px) e as linhas do menu começam e terminam na margem de 16 px da página (`.mmenu .nav` sem recuo próprio).
- **Texto que mistura palavras e elementos dentro de `label.chk`** vai num `<span>`, para os pedaços (itálico, parêntese) não virarem itens separados com espaço entre eles.
- Rótulo com valor: "Prazo vencido: terça-feira" (dois-pontos), não "em · terça-feira".
- Teste `testes/teste_revisao_evento.py` (1440 e 390 px, claro e escuro).

## Escolhas do Moisés de 23/12 (aprovadas: "Pode seguir todas")
As quatro perguntas pendentes do relatório da 1.67.3 foram respondidas com sim. Não dependem mais de escolha dele:
- **Data de término com rótulo** (feito na 1.68.2): na página do evento, a data de término leva o rótulo "Termina em" antes dela (`.evdfim`: `label` ligado ao `#ev-dfim` e o campo, juntos e sem quebra). No computador, segue na mesma linha do Quando; no celular, rótulo e campo ocupam uma linha própria, com o campo esticado até a margem. Campo sem rótulo visível não vale mais (o título ao passar o mouse não aparece no celular).
- **Faixa do projeto também no PDF do mês e na página do dia**, com o mesmo desenho do Calendário (feito na 1.69.0, ver abaixo).
- **Eventos de vários dias com o nome inteiro:** o nome vai por cima dos dias seguintes do trecho na semana, como a faixa do projeto (1.66.2), e o que não cabe termina em reticências (feito na 1.69.0, ver abaixo).
- **Registro futuro, no mês atual, só de amanhã em diante** (feito na 1.68.2): `futItens()` aceita registro com dia só se `e.date > today()`; o que é de hoje ou de dias anteriores fica no Hoje e em Pendências; os sem dia e os períodos continuam no mês. Ao adicionar no mês atual com o dia de hoje ou um dia que passou, o aviso diz onde o registro foi parar ("Registrado no Hoje." / "Registrado no dia 22/12.").
- Teste `testes/teste_termina_futuro.py` (1440 e 390 px, claro e escuro).

## Faixas de eventos e de projetos (1.69.0, tarefa diária de 29/12)
- **Evento de vários dias no Calendário (computador):** fica numa pista fixa da semana (`calEventosMulti`, `calFaixaEv`), logo abaixo das faixas de projeto, na mesma altura em todos os dias do evento. No primeiro dia, o símbolo, o horário e o nome; no começo de cada semana seguinte, "→" e o nome; nos outros dias, só a faixa (fundo amarelo claro, sem repetir o nome). O nome vai por cima dos dias seguintes do trecho (`--n`, em `cqw`), e o que não cabe termina em reticências; clicar no nome, mesmo sobre o dia seguinte, abre o evento. Borda amarela de 2 px só no primeiro dia. Até `CAL_PISTAS_EV` (2) pistas por semana; o que passa disso volta a aparecer como item solto (com "→" nos dias seguintes). Os itens do dia ficam abaixo das faixas (o "+N" conta o resto). **No celular:** cada dia continua com o ponto do evento; as pistas vazias somem.
- **Faixa do projeto na página do dia** (`faixasProjetoDia`): em qualquer dia coberto pelo projeto (do início ao prazo final; em curso, do início até hoje), uma linha de 24 px (32 px no celular) com o desenho da faixa do Calendário: cinza discreta, borda de 2 px à esquerda, ◇ e o nome; a parte já andada do projeto (`--p`) um pouco mais escura; à direita, quanto falta ("faltam 8 dias", "prazo final amanhã", "em curso"); no computador, também "dia 4 de 8, 26/12 a 02/01"; no último dia, "Prazo final" em amarelo. Clicar abre o projeto. No Hoje, o projeto que está na faixa não se repete nos chips de Projetos (os chips ficam para os que ainda não começaram).
- **Projetos no PDF** (`rpProjetos`): no PDF de um período de até 42 dias (o mês), a seção "Projetos no período" é uma grade com um dia por coluna (fins de semana e feriados em cinza) e a faixa de cada projeto do início ao prazo final (traço à esquerda no início, prazo final em amarelo; em curso, a faixa esmaece no fim), com o nome e as datas na primeira coluna e uma legenda. Períodos maiores: a lista com as datas. No PDF do dia: a lista dos projetos daquele dia ("Prazo final" no último). As cores da grade saem na impressão mesmo sem "gráficos de fundo" (`print-color-adjust: exact`).
- **Calendário no celular:** a linha de 3 px do projeto não mostra o ◇ (a regra do computador vencia a do celular).
- Teste `testes/teste_faixas_eventos.py` (1440 e 390 px, claro e escuro). Os testes `teste_projetos.py` e `teste_escritorio.py` aceitam o projeto do Hoje na faixa ou nos chips.

## Registro rápido no celular e ícone adaptável (1.69.1, 29/12)

- **Registro rápido no celular em duas colunas:** a da direita tem largura fixa (112 px) e leva o horário em cima e o Adicionar embaixo, com a mesma largura; a da esquerda leva os tipos e o texto. A caixa Google, quando ligada, fica numa linha própria embaixo. Antes, tipos, Google e horário dividiam a primeira linha e, com letra maior ou tela estreita, o horário e o Adicionar saíam da caixa. Vitrine em `testes/vitrine_qlog.html` (320, 360, 390 e 412 px, claro e escuro).
- **Ícone adaptável:** o manifesto tem o ícone de preencher o formato (`purpose: maskable`, fundo cheio) em 192 e 512 (`assets/icone-adaptavel-*.png`). O nome mudou na 1.69.1 para o Chrome refazer o ícone do app instalado. Se o celular ainda mostrar o ícone numa moldura clara, o app foi instalado como atalho: remover e instalar de novo pelo menu do Chrome, Instalar app.

## Revisão de Projetos, Lista, Cadernos e Registro futuro (1.69.2, tarefa diária de 30/12)
- **Botões com texto na barra de cima do celular** (com borda ou preenchidos: Novo projeto, Novo caderno, Editar, Criar projeto) têm 32 px de altura e terminam a 16 px da borda direita, na mesma margem do título à esquerda. Os botões só de ícone (`ghost`) continuam com 40 px, bons para o dedo.
- **Selos não espremem o texto no celular:** registro (`.entry`) ou item de lista (`.check`) com dois selos ou mais (prazo, progresso, data, tags) leva os selos para a linha de baixo, na coluna do texto; com um selo só, ele fica à direita. É a mesma ideia dos cartões de Projetos (1.49.1).
- **Títulos editáveis quebram a linha:** o nome da lista é um `textarea` de uma linha que cresce com o texto (`tituloAltura`), como o do caderno; a quebra de linha digitada vira espaço e o Enter leva ao campo de item novo.
- **Cadernos dizem onde ficam de verdade** (`nbOnde`): no computador, o caminho na pasta; no celular (sem pasta), "Neste aparelho" (e "na sua conta na nuvem", com a conta). Sem a pasta, a barra do caderno não mostra Bloco de Notas, Mostrar na pasta e Compartilhar o arquivo. No celular, o cartão "Novo caderno" tem 48 px.
- **Caminho da barra de cima** (Tags / #tag) sem sublinhado; sublinha só ao passar o mouse.
- **Botão sem borda que abre uma linha** ("Limpar concluídos") começa na margem do texto da página (o recuo do botão é compensado).
- Teste `testes/teste_revisao_listas.py` (1440 e 390 px, claro e escuro).

## Revisão do modo Todas as agendas, do Registro futuro e de Arquivos no celular (1.69.3, tarefa diária de 31/12)
- **Selo da agenda em toda linha de registro do modo Todas as agendas,** também fora da lista do dia: nas linhas de Pendências (dias que passaram, `.prow`, e períodos, `.jrow`, inclusive a faixa "Neste período" do Hoje), o selo vem depois do texto, separado por um espaço (quebra junto com o texto, sem recuo); no evento de vários dias que continua ("continua até"), o selo fica na coluna de selos, como nos outros registros.
- **Listas do menu no modo Todas as agendas** (barra lateral, Menu do celular e menu das listas com o menu recolhido): o nome da agenda vai ao lado do nome da lista, pequeno e apagado (`listaAg`, `.lag`), e também no título ao passar o mouse. Sem isso, a "Lista geral" pessoal e a do ambiente ficavam iguais.
- **Registro futuro também no computador:** a coluna de cada mês é estreita, então o registro com dois selos ou mais leva os selos para a linha de baixo (`.fcell`, `.futpop`), como no celular (1.69.2). Antes, o nome de um projeto com prazo, progresso e selo da agenda ficava com uma palavra por linha.
- **Arquivos no celular falam da nuvem, não da pasta:** o subtítulo diz que os arquivos ficam no Google Drive ou no OneDrive (o nome da nuvem ligada), em Agenda Inicial/arquivos/AAAA-MM; sem a nuvem, o aviso se chama "Ligue a nuvem para ver os arquivos" (antes, "A pasta do sistema não está conectada", que no celular nunca se conecta).
- Teste `testes/teste_revisao_todas.py` (1440 e 390 px, claro e escuro).

## Revisão de Arquivos, ficha do documento, outros dias e Avisos (1.69.4, tarefa diária de 01/01/2027)
- **Botões do computador só no computador:** na linha do arquivo (Arquivos e Anexos do dia), abrir no programa, mostrar na pasta e compartilhar pelo Windows (`officeBtn`, `fileActs`) não aparecem no celular (`FS.state === 'unsupported'`), nem com o arquivo na nuvem sem a pasta. No celular, os botões que ficam têm 32 px e quebram a linha à direita, dentro da margem.
- **Textos sobre onde ficam os arquivos seguem o aparelho** (como na 1.66.2 e na 1.69.3): Anexos do dia vazio, no celular, fala da nuvem; na ficha do documento, no celular, "Onde está" começa pelo nome da nuvem ou avisa que o arquivo ainda não subiu (abrir a agenda no computador onde foi anexado).
- **Ficha do documento:** botões pequenos dentro do texto (lápis) com 20 px e `vertical-align: top`, para não aumentar a linha de 20 px; título da janela em linhas de 28 px; coluna dos rótulos com 144 px no computador; Fechar e Abrir a 24 px do último campo.
- **Ação da página inteira na linha do primeiro grupo:** na página Avisos, "Marcar todas como lidas" fica à direita, na mesma linha do primeiro título de grupo, e a lista começa 32 px abaixo do título (24 px no celular), na margem da página. Elemento `position: relative` dentro do celular não pode herdar o `left`/`right` do menu flutuante (o `.npop` do sininho).
- **Semana do ano é a ISO, com o ano dela** (`weekNo`, `weekAno`): quando o ano da semana não é o do dia, o subtítulo diz "2027 · Semana 53 de 2026".
- Separador "1º dia útil: ponto" (dois-pontos, não travessão).
- Teste `testes/teste_revisao_arquivos.py` (1440 e 390 px, claro e escuro).

## Revisão dos itens do Termo na agenda do escritório (1.69.5, tarefa diária de 02/01/2027)
- **Linha do processo e do cliente quebra entre as partes:** cada parte (`.tmp`: número do processo, clientes) é um bloco em linha (`inline-block`, `max-width: 100%`); se não cabe, desce inteira para a linha de baixo, em vez de partir o nome ("Maria / Silva"). Só um nome maior que a linha quebra por dentro.
- **⋯ no celular abre a folha das ações, nunca uma janela direto:** vale também para os itens do Termo e do Concurso. A folha traz as mesmas ações do computador, com nomes curtos e linhas de 48 px: a ação do símbolo (Concluir no Termo, Reabrir no Termo, Cumprir o prazo, Registrar a revisão; no Concurso, Fechar o bloco ou Marcar como visto), Adicionar subregistro, Editar no Termo (quando dá para editar), Detalhes e Abrir no Termo/Concurso.
- **Ação que abre outro site, dentro de folha ou menu, é um link de verdade** (`<a href target="_blank">`), não um clique repassado depois: o Safari do iPhone bloqueia a janela aberta fora do toque.
- **Título em janela de edição aparece inteiro:** campo de título que pode ser longo é um `textarea` de uma linha que cresce com o texto (`tmeAltura`), com Enter desligado e quebras de linha trocadas por espaço. Curto, fica na altura dos outros campos (28 px no computador, 36 px no celular). Na janela Editar no Termo (título da tarefa e assunto da reunião).
- A página antiga `VIEWS.escritorio` não é mais alcançável (o escritório virou agenda na 1.41); ficou fora da revisão.
- Teste `testes/teste_revisao_termo.py` (1440 e 390 px, claro e escuro; o Termo é simulado).
