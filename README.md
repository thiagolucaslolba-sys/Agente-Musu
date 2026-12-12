# Agente Muso

**Primeiro agente próprio da empresa.** Este repositório é a fonte oficial de código, tarefas, decisões e evidências do projeto.

## Objetivo

Construir um agente pequeno que evolui por etapas verificáveis: recebe uma tarefa, planeja, executa, testa, registra o aprendizado e propõe a próxima melhoria. O desenvolvimento começa sem serviços pagos e sem depender de um computador local.

## Central de comando

- [Painel e regras operacionais](CENTRAL/COMMAND_CENTER.md)
- [Fila oficial de trabalho](CENTRAL/QUEUE.md)
- [Protocolo da Central de Comunicação IA](CENTRAL/COMMUNICATION_PROTOCOL.md)
- [Registro de decisões](CENTRAL/DECISIONS.md)
- [Memória operacional e evidências por ciclo](CENTRAL/MEMORY.md)
- [Avaliação de provedores gratuitos](CENTRAL/PROVIDERS.md)
- [Configuração segura do Groq](CENTRAL/GROQ_SETUP.md)
- [Configuração segura do Gemini](CENTRAL/GEMINI_SETUP.md)

O painel HTML local é gerado pelo comando `muso central --html caminho/arquivo.html`. Os metadados declarativos `coverage=Brasil` e `audience=Brasil` aparecem no `<head>` do painel; não representam segmentação, geolocalização nem controle de acesso. Seus metadados incluem `keywords` com `agente, muso, painel local` (metadado declarativo), `designer` com `Agente Muso` (metadado declarativo), `creator` com `Agente Muso` (metadado declarativo), `copyright` com `Agente Muso` (metadado declarativo), `revisit-after` com o valor `7 days` (metadado declarativo, sem agendamento ou atualização automática), `apple-mobile-web-app-title` com o título `Agente Muso`, `msapplication-TileColor` com `#111827`, `HandheldFriendly` com `true` e `MobileOptimized` com `true`; a saída permanece local, somente leitura, sem scripts ou recursos de rede.

## Como o trabalho avança

1. A fila em `CENTRAL/QUEUE.md` define o próximo trabalho.
2. A central escolhe apenas uma tarefa pequena por ciclo.
3. Toda mudança precisa de teste e evidência.
4. O GitHub Actions executa os testes automaticamente em cada push e pull request.
5. Decisões de custo, credenciais, permissões e mudanças irreversíveis ficam reservadas ao fundador.

## Regras

- Custo zero como padrão. Não habilitar serviços pagos nem criar consumo de API sem aprovação.
- Nunca colocar chaves, tokens, senhas ou dados pessoais no repositório.
- Nunca executar código gerado por IA sem revisão e testes apropriados.
- Não alterar workflows, permissões, segredos ou configurações administrativas sem aprovação.
- Não marcar uma tarefa como concluída sem evidência verificável.
- Uma falha deve ser registrada; não deve ser escondida nem contornada desativando testes.

## Estado atual

A main inclui o modo offline --dry-run em ask/plan (PR #3, merge eb769a7), os avisos de orçamento a partir de 80% e a memória operacional versionada (PR #4, merge 3f9d4d1), além do relatório local somente leitura por tarefa (PR #5, merge bf8ba22). O CI pós-merge Tests #96 (run 47959274928) concluiu com sucesso, com 107 testes no log. O comando `muso report --task ID` aceita IDs da memória e da fila; `--summary` oferece leitura rápida. Uma chamada real sintética ao Gemini foi confirmada no Termux. Groq ainda retorna HTTP 403 na geração; por isso, a colaboração real entre dois provedores ainda não foi validada.

## Comandos locais (opcional)

Consulte a versão do pacote pela CLI sem acessar a rede ou alterar arquivos:

```bash
PYTHONPATH=src python -m muso --version
PYTHONPATH=src python -m muso -V
```

A versão é mantida em `src/muso/_version.py` e usada também pelos metadados de build do pacote.

O núcleo de tarefas e os testes não exigem chave de API. Os provedores ficam desativados por padrão. Com Python 3.11+ e pytest instalado para testes:

```bash
PYTHONPATH=src python -m muso status
PYTHONPATH=src python -m muso budget

# Conferir limites de ask/plan sem credenciais, rede ou alteração do ledger
PYTHONPATH=src python -m muso ask --dry-run --provider gemini "Sua pergunta sintética" --max-output-tokens 64
PYTHONPATH=src python -m muso plan --dry-run --provider gemini "Planeje uma tarefa pequena"
PYTHONPATH=src python -m muso add "Minha tarefa" --acceptance "Critério de conclusão"
PYTHONPATH=src python -m muso next
PYTHONPATH=src python -m muso list
PYTHONPATH=src python -m muso complete ID_DA_TAREFA

# Consultar histórico local sem rede, provedor ou gravação
PYTHONPATH=src python -m muso report --task M-20261208-002
PYTHONPATH=src python -m muso report --task M-20261208-002 --summary

# Consultar relatório de uma colaboração sem rede ou provedor
PYTHONPATH=src python -m muso collab-report --id ID_DO_RELATORIO

# Perguntar a um provedor específico
PYTHONPATH=src python -m muso ask --provider gemini "Sua pergunta" --max-output-tokens 64

# Gerar e validar um plano sem colocá-lo na fila
PYTHONPATH=src python -m muso plan --provider gemini "Planeje uma tarefa pequena e verificável"

# Colaboração: um provedor analisa e outro revisa (duas chamadas no máximo)
PYTHONPATH=src python -m muso collab --primary gemini --reviewer groq "Analise este problema público e sintético" --max-output-tokens 128
```

O Groq exige `MUSO_GROQ_ENABLED=1` e `GROQ_API_KEY`. O Gemini exige `MUSO_GEMINI_ENABLED=1` e `GEMINI_API_KEY` ou `GOOGLE_API_KEY`. Veja os guias de configuração antes das chamadas reais.

O comando `plan` exige que o provedor seja selecionado explicitamente. Ele aceita somente JSON com seis campos definidos e valida os limites. A opção `--enqueue` grava a proposta como tarefa pendente, mas nunca executa comandos ou código. Propostas de risco alto precisam declarar aprovação do fundador.

O comando `collab` exige dois provedores diferentes e selecionados explicitamente: `--primary` e `--reviewer`. Ele faz uma chamada ao primeiro provedor e, somente se houver orçamento para isso, faz uma segunda chamada para revisão. Não há fallback, repetição automática, chamadas paralelas nem execução de ações. Se o orçamento bloquear a revisão ou o segundo provedor falhar, o resultado primário continua sendo exibido. A colaboração ainda não foi testada com duas APIs reais; Groq permanece com HTTP 403. Cada execução também gera um relatório local em `data/collaboration_reports/`, com ID próprio, status de cada etapa, modelo, contagens de tokens e classe da falha. O relatório é salvo em checkpoints atômicos no início, antes de cada chamada e após cada etapa concluída; se o processo parar no meio, o status `in_progress` e a última etapa concluída permanecem consultáveis. A criação inicial não sobrescreve IDs existentes; atualizações do mesmo relatório substituem o arquivo atomicamente. O relatório padrão não armazena prompts, saídas dos modelos, mensagens de erro ou chaves. A opção explícita `--save-content` salva somente as saídas (nunca os prompts); como uma saída pode repetir dados da entrada, use-a apenas quando o conteúdo puder ficar no dispositivo. Consulte um relatório com `muso collab-report --id ID`; a consulta é somente leitura, não importa provedores, não acessa rede e não altera o orçamento. O caminho pode ser alterado por `MUSO_COLLAB_REPORT_DIR`. Os arquivos locais são ignorados pelo Git e recebem permissões restritivas quando o sistema operacional suporta. A criação inicial publica o arquivo sem sobrescrever IDs existentes; checkpoints substituem o mesmo arquivo de forma atômica. A leitura exige arquivo regular e respeita limite de 512.000 bytes.

### Orçamento local

Antes de cada chamada `ask`, `plan` ou `collab`, o Muso reserva os limites localmente. Os padrões são:

- 10 tentativas de chamada por dia UTC;
- 12.000 tokens de entrada estimados por dia;
- 2.048 tokens de saída reservados por dia;
- 512 tokens de saída reservados por chamada.

Os limites são compartilhados entre Groq e Gemini. O comando `muso budget` mostra o estado e avisa quando chamadas, tokens de entrada ou tokens de saída atingem 80% ou mais do respectivo teto diário. `ask --dry-run` e `plan --dry-run` simulam a reserva local sem inicializar provedores, fazer chamadas de rede, gravar o ledger ou enfileirar planos. É possível ajustá-los por `MUSO_MAX_CALLS_PER_DAY`, `MUSO_MAX_INPUT_TOKENS_PER_DAY`, `MUSO_MAX_OUTPUT_TOKENS_PER_DAY` e `MUSO_MAX_OUTPUT_TOKENS_PER_CALL`.

O registro local fica em `data/usage.json`, ignorado pelo Git. Ele armazena somente data, provedor e contadores: nunca prompts, respostas ou chaves. Tokens de entrada são estimados localmente por tamanho do texto; tokens reportados pelo provedor são guardados separadamente. A saída é reservada pelo máximo pedido, mesmo que o modelo use menos. Chamadas com falha permanecem contabilizadas de forma conservadora. Esse controle é uma proteção local, não um extrato oficial de faturamento; use uma invocação do CLI por vez.

Uma chamada de colaboração pode usar até duas cotas Free e envia o conteúdo original e a resposta primária ao revisor. Use somente dados públicos/sintéticos, confira a disponibilidade das cotas e não habilite faturamento pago.

A fila JSON fica em `data/queue.json` por padrão. Para mudar o caminho, defina `MUSO_QUEUE_FILE`.


### Relatórios locais por tarefa

O comando `muso report --task ID` é somente leitura: consulta arquivos locais, não importa/inicializa provedores, não acessa a rede e não grava arquivos. Use `--summary` para mostrar apenas status, bloqueios e próximo passo.

- IDs de memória seguem `M-AAAAMMDD-NNN` e são resolvidos exclusivamente em `CENTRAL/MEMORY.md`.
- IDs da fila são exatamente dez caracteres hexadecimais minúsculos, gerados por `TaskQueue`, e são resolvidos em `data/queue.json` (ou no caminho definido por `MUSO_QUEUE_FILE`). O prefixo `M-` é reservado aos registros da memória.
- Cada um dos oito campos de um registro da memória deve ocupar uma única linha.
- O relatório valida a fonte inteira antes de resolver o ID. Uma entrada malformada ou duplicada, mesmo não relacionada à tarefa solicitada, interrompe o relatório (comportamento *fail-closed*), para evitar resultados parciais enganosos.
- `CENTRAL/LOG.md` e `CENTRAL/DECISIONS.md` não são lidos nem reproduzidos pelo relatório; permanecem referências manuais para contexto narrativo.


## Painel central local — `muso central`

O comando `muso central` apresenta um resumo local do estado operacional do projeto. É um painel **somente leitura**: consulta os arquivos locais da raiz indicada, o ledger local de orçamento e os metadados do último relatório de colaboração. Não acessa a rede, não inicializa nem chama provedores, não grava alterações no estado consultado, não executa código e não despacha agentes.

O painel mostra:

- **Versão do Muso:** versão do pacote lida diretamente da fonte única `src/muso/_version.py`; exibida em texto, JSON (`version`) e HTML, sem alterar `schema_version`.
- **Compatibilidade mobile web:** o HTML local inclui a meta `mobile-web-app-capable` com valor `yes`, declarada inline no `<head>`; não adiciona JavaScript, dependências nem acesso à rede. A presença única é verificada por teste offline.
- **Fila oficial:** contagens por estado, próxima tarefa pendente desbloqueada e tarefas bloqueadas, lidas de `CENTRAL/QUEUE.md`.
- **Últimas tarefas concluídas:** até N identificadores e títulos curtos da fila oficial, preservando a ordem em que aparecem em `CENTRAL/QUEUE.md`. `--recent N` controla a quantidade em texto, JSON (`recent_completed`) e HTML; o padrão é 5 e a faixa válida é de 0 a 20. O valor 0 oculta a lista e 20 permite exibir até vinte tarefas. O painel não reproduz anotações/evidências completas e mantém escape HTML.
- **Geração:** as saídas texto, JSON (`generated_at`) e HTML exibem o instante de geração em UTC no formato ISO 8601; o JSON mantém `schema_version` e os campos existentes. O relógio é injetável nos renderizadores para testes offline determinísticos.
- **Fila local do CLI:** contagens, próxima tarefa e bloqueios de `data/queue.json` (ou do caminho definido por `MUSO_QUEUE_FILE`). É um estado auxiliar e permanece separado da fila oficial; não substitui nem altera `CENTRAL/QUEUE.md`.
- **Memória:** título do registro mais recente de `CENTRAL/MEMORY.md` e os campos seguros de status, bloqueios e próximo passo.
- **Orçamento:** data UTC, limites e contadores locais de chamadas/tokens, além do percentual de uso diário de chamadas, tokens de entrada e tokens de saída em texto, JSON (`budget.usage_percent`) e HTML. O HTML apresenta barras de progresso acessíveis (`role=progressbar`, limites ARIA de 0 a 100), com largura visual limitada a 0–100% mesmo quando o uso ultrapassa o limite. Limite zero é exibido como não disponível (n/d), sem divisão por zero. As barras usam CSS inline, sem JavaScript ou recursos externos; a saída mantém escape HTML. É uma leitura do ledger local, não um extrato oficial de faturamento. As cores reforçam o estado sem substituí-lo: verde abaixo de 80%, amarelo de 80% a menos de 100% e vermelho a partir de 100%; o percentual permanece em texto visível e em `aria-valuetext`. Limite zero usa preenchimento neutro. O HTML também acompanha a preferência do sistema por tema escuro via `prefers-color-scheme: dark`, com variáveis de cor para fundo, superfícies, texto, bordas e barras; o tema claro permanece como padrão e as cores semânticas de saúde/orçamento são preservadas nos dois temas. O texto secundário e as bordas recebem contraste reforçado nos dois temas: texto secundário com razão mínima de 4,5:1 e bordas de componentes com pelo menos 3:1 em relação à superfície. O CSS inline usa `#4b5563`/`#778391` no tema claro e `#d1d5db`/`#9ca3af` no escuro; as variáveis são verificadas por teste offline. A seção de saúde também usa verde (`healthy`), amarelo (`warning`) ou vermelho (`unhealthy`), mantendo o nome do estado e motivos/avisos em texto.
- **Última colaboração:** ID, data, provedores/etapas e contagens de tokens do relatório persistido mais recente. O painel mostra apenas metadados; não exibe prompts, respostas ou conteúdo da colaboração.

### Formatos e exemplos

Execute os comandos a partir do ambiente em que o pacote `muso` está instalado (por exemplo, na raiz do repositório com `PYTHONPATH=src`):

```bash
# Painel em texto (formato padrão)
PYTHONPATH=src python -m muso central

# Mesmo resumo em JSON estruturado
PYTHONPATH=src python -m muso central --json

# Mostrar até dez tarefas concluídas recentes (em texto, JSON ou HTML)
PYTHONPATH=src python -m muso central --recent 10
PYTHONPATH=src python -m muso central --json --recent 10

# HTML estático autocontido, impresso no terminal
PYTHONPATH=src python -m muso central --html

# Salvar o HTML em arquivo; diretórios pais são criados se necessário
PYTHONPATH=src python -m muso central --html --output ./artifacts/muso-central.html

# Consultar os arquivos de outra cópia/raiz local do repositório
PYTHONPATH=src python -m muso central --root /caminho/para/Agente-Musu

# Combinar raiz alternativa com JSON ou HTML
PYTHONPATH=src python -m muso central --root /caminho/para/Agente-Musu --json
PYTHONPATH=src python -m muso central --root /caminho/para/Agente-Musu --html
```

`--recent N` aceita somente inteiros de 0 a 20, com padrão 5, e controla a mesma lista nas três saídas. Valores fora da faixa ou não inteiros são rejeitados pelo CLI com mensagem de uso e código 2. `--json` e `--html` são formatos alternativos; não podem ser usados juntos. `--output` só é válido com `--html`; quando informado, grava o HTML no caminho indicado e imprime uma confirmação curta. Sem `--output`, a saída HTML é impressa em stdout. `--root` aponta para a raiz local que contém `CENTRAL/QUEUE.md` e `CENTRAL/MEMORY.md`; não muda o diretório-base do caminho passado a `--output`. Sem `--root`, o diretório atual é usado.

A saída padrão em texto também apresenta, no topo, o estado `healthy`, `warning` ou `unhealthy`, com motivos e avisos calculados por `central_health()`, a mesma verificação usada por `muso central --check`. A saída JSON sempre inclui o campo `health` (status, reasons, warnings e métricas), calculado pela mesma função, inclusive sem `--check`; todos os campos anteriores e `schema_version` permanecem preservados. O HTML é estático e autocontido, sem JavaScript ou recursos externos; sua seção **Saúde da central** já apresenta os mesmos estados, motivos e avisos. As tabelas de contagens e orçamento incluem `caption`, cabeçalhos de coluna e cabeçalhos de linha com `scope`; conjuntos de tarefas e avisos permanecem em listas HTML, e pares de rótulo/valor usam listas de definição (`dl`, `dt`, `dd`). Erros de leitura do painel, uso de `--output` sem `--html` ou falhas ao gravar o arquivo retornam código de saída 2. O painel não faz sincronização com GitHub, Gmail, Issues ou outros agentes: ele apenas apresenta os dados locais disponíveis.

### Verificação rápida de saúde — muso central --check

O modo --check consulta somente a fila oficial CENTRAL/QUEUE.md e o ledger local de orçamento. Imprime um resumo curto e retorna código 0 quando não há tarefas [!] bloqueadas e os limites diários permanecem abaixo de 100%. Ao atingir 80% ou mais (e permanecer abaixo de 100%) em chamadas, tokens de entrada ou tokens de saída, informa um aviso sem bloquear (exit 0). Retorna código 1 quando existe tarefa bloqueada ou qualquer limite diário chega a 100% ou mais. Arquivos ausentes ou inválidos geram erro de leitura e código 2.

```bash
PYTHONPATH=src python -m muso central --check
PYTHONPATH=src python -m muso central --check --json
```

Com --json, o painel sempre inclui o campo health, com ok, status (healthy, warning ou unhealthy), reasons, warnings, quantidade de tarefas bloqueadas e uso/limite de chamadas e tokens, mesmo sem --check. Os campos anteriores e schema_version continuam compatíveis. Com --check --json, avisos a partir de 80% não alteram ok=true nem o exit 0; o estado unhealthy mantém exit 1. --check não acessa rede, não escreve arquivos, não executa código nem despacha tarefas/agentes; não pode ser combinado com --html.

## Trabalhar pelo celular

Abra a [Central de comando (Issue #2)](https://github.com/thiagolucaslolba-sys/Agente-Musu/issues/2) para ter um ponto de entrada. Crie uma Issue usando o formulário **Nova tarefa para o Muso** para registrar solicitações; essas Issues são apenas uma entrada de solicitações e não são consultadas automaticamente pelo código do repositório. Este repositório não consulta Issues uma vez por hora nem avança a fila por conta própria. O workflow Tests é acionado por `push`, `pull_request` e `workflow_dispatch`, não por `schedule`. Qualquer automação agendada do ChatGPT ou de outra plataforma é externa ao repositório; sua existência, agenda e escopo devem ser verificados na plataforma que a administra. Consulte a [fila oficial](CENTRAL/QUEUE.md) e a aba **Actions** para acompanhar os testes.

Repositório: https://github.com/thiagolucaslolba-sys/Agente-Musu

### Painel HTML responsivo

A saída `muso central --html` inclui `meta viewport` e CSS inline responsivo para telas estreitas (até 600 px), com dimensionamento previsível, conteúdo quebrável, grade sem largura mínima implícita, prevenção de rolagem horizontal e espaçamento/tipografia legíveis em dispositivos móveis. O tema claro/escuro é declarado também por `<meta name="color-scheme" content="light dark">`, permitindo ao navegador e aos controles nativos reconhecerem os dois esquemas; as cores semânticas de saúde e orçamento permanecem preservadas. Duas metas `theme-color` com `media` para `prefers-color-scheme: light` e `dark` informam a cor da interface do navegador para cada esquema (claro `#f6f7f9`, escuro `#111827`). A declaração fica no HTML gerado, sem JavaScript ou recursos externos; a verificação correspondente roda offline.



### Impressão do painel central

O HTML autocontido de `muso central --html` também inclui regras CSS inline em `@media print`: fundo claro para impressão, texto legível, remoção de sombras e margens de página definidas. Cabeçalhos e blocos de conteúdo usam regras de quebra para reduzir divisões inconvenientes entre páginas. A impressão não depende de JavaScript, fontes ou recursos de rede; os testes correspondentes executam offline.


### Acessibilidade do painel HTML

O HTML de `muso central --html` respeita `prefers-reduced-motion: reduce`, desativando animações e transições e mantendo a rolagem automática para evitar movimento não essencial. Elementos que recebem foco por teclado exibem um contorno visível via `:focus-visible`, com cor ajustada também no tema escuro. As regras são CSS inline, sem JavaScript ou recursos externos; a cobertura correspondente é executada em testes offline.


### Link para pular ao conteúdo principal

O HTML de `muso central --html` inclui um link de salto acessível no início do corpo da página. Ele fica visualmente oculto até receber foco por teclado, quando se torna visível; ativa o destino principal identificado por `main-content`. O destino aceita foco programático via `tabindex="-1"`. A implementação usa somente HTML semântico e CSS inline, sem JavaScript, rede ou recursos externos; a cobertura é executada em testes offline.



### Landmarks semânticos do painel HTML

O HTML estático do painel identifica o cabeçalho como landmark `banner` e a área de conteúdo como landmark `main`. Cada uma das sete seções operacionais recebe um nome acessível por `aria-labelledby`, ligado ao identificador único do respectivo título; o título de contexto do conteúdo principal permanece visualmente oculto, mas disponível às tecnologias assistivas. A implementação é inline, sem JavaScript, rede ou recursos externos, e é verificada por teste offline.


### Foco visível específico para links

No HTML de `muso central --html`, links recebem uma regra explícita `:focus-visible`: contorno de 3 px com afastamento, sublinhado reforçado e espessura de 2 px. A cor do contorno muda no tema escuro para manter a indicação visual perceptível. A regra é CSS inline, sem JavaScript ou recursos externos; um teste offline verifica os estilos dos dois temas e a ausência de dependências de rede.


### Meta description do painel HTML

O HTML autocontido gerado por `muso central --html` inclui no `<head>` uma única meta description estática que resume o painel local e seu modo somente leitura. A descrição é emitida inline pelo gerador, sem JavaScript, recursos de rede ou alteração do schema JSON; um teste offline verifica presença única, conteúdo e ausência de dependências externas.


### Meta generator com versão do painel HTML

O HTML autocontido de `muso central --html` inclui uma única tag `<meta name="generator">` no `<head>`, com o nome do Agente Muso e a versão atual obtida diretamente de `src/muso/_version.py` (`__version__`). O valor é interpolado pelo gerador Python no momento da renderização; não usa JavaScript, rede, recursos externos nem altera o schema JSON. Um teste offline verifica a presença única, o valor da versão e a posição dentro do `<head>`, junto da ausência de scripts e referências de rede.



### Indexação do painel HTML

O HTML local gerado por `muso central --html` declara no `<head>` a meta robots `noindex,nofollow`, orientando mecanismos de busca a não indexar a página nem seguir seus links. A declaração é inline e não depende de JavaScript, rede ou recursos externos; um teste offline verifica presença única, conteúdo e posição dentro do `<head>`.



### Política de referrer do painel HTML

O HTML autocontido de `muso central --html` declara uma única meta `referrer` com o valor `no-referrer` no `<head>`, evitando o envio de informações de referência em navegações iniciadas pelo painel. A política é emitida inline pelo gerador, sem JavaScript, rede ou recursos externos; um teste offline verifica presença única, valor exato, posição no `<head>` e ausência de dependências externas.

### Política CSP do painel HTML

O HTML autocontido de `muso central --html` inclui uma única meta Content Security Policy inline: `default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`. A política bloqueia por padrão carregamentos de recursos, permite somente os estilos inline necessários ao layout e impede alteração da URL-base e envio por formulários. É compatível com o painel estático, que não usa JavaScript nem recursos de rede. A política é declarada por `meta http-equiv` no documento gerado; testes offline verificam presença única, conteúdo exato, posição no `<head>` e ausência de scripts ou referências externas.

### Desativar detecção automática de telefone no painel HTML

O HTML autocontido de `muso central --html` declara uma única meta inline `<meta name="format-detection" content="telephone=no">` no `<head>`. Isso orienta navegadores compatíveis a não converter automaticamente sequências numéricas em links telefônicos. A configuração não usa JavaScript, rede ou recursos externos; um teste offline verifica presença única, valor exato, posição no `<head>` e ausência de scripts ou referências externas.

### Área segura do viewport no painel HTML

A meta viewport única do HTML gerado por `muso central --html` inclui `viewport-fit=cover`, permitindo que o layout ocupe a área total da tela em dispositivos compatíveis com recortes e áreas seguras. O valor é acrescentado à declaração existente, sem criar uma segunda meta viewport; um teste offline verifica o conteúdo exato e a presença única.

 
### Padding CSS para áreas seguras no painel HTML

O CSS inline do HTML gerado por `muso central --html` soma `env(safe-area-inset-top/right/bottom/left)` ao padding do corpo, tanto nas regras gerais quanto no layout móvel (600 px ou menos). Assim, o conteúdo mantém espaçamento mínimo e evita recortes por notch, cantos arredondados e áreas reservadas do dispositivo quando `viewport-fit=cover` está ativo. Declarações de padding anteriores permanecem como fallback para navegadores sem suporte a `env()`. A implementação não usa JavaScript nem recursos externos; o teste correspondente valida os quatro insets nos dois contextos e a ausência de scripts/rede.


### Nome da aplicação no painel HTML

O HTML autocontido gerado por muso central --html declara uma única meta inline `<meta name="application-name" content="Agente Muso">` no `<head>`, identificando o nome da aplicação para navegadores e plataformas compatíveis. A declaração é estática, sem JavaScript, rede ou recursos externos; um teste offline verifica presença única, conteúdo exato, posição no `<head>` e ausência de scripts ou referências de rede.


### Compatibilidade web móvel da Apple

O HTML autocontido de `muso central --html` declara uma única meta inline
`<meta name="apple-mobile-web-app-capable" content="yes">` no `<head>`, além da
meta genérica `mobile-web-app-capable` já existente. A declaração sinaliza a
capacidade de apresentação web móvel em ambientes Apple compatíveis; não cria
um aplicativo nativo, manifesto, service worker ou processo de instalação.
Não adiciona JavaScript, dependências ou recursos de rede. Um teste offline
verifica presença única, valor exato, posição no `<head>` e ausência de scripts
ou referências HTTP(S).

### Estilo da barra de status Apple no painel HTML

O HTML autocontido de `muso central --html` declara uma única meta inline
`<meta name="apple-mobile-web-app-status-bar-style" content="default">`
no `<head>`. O valor `default` solicita o estilo padrão da barra de status
em contextos Apple compatíveis; não altera a aparência fora desses contextos
nem substitui configurações nativas. A declaração não adiciona JavaScript,
dependências ou recursos de rede. Um teste offline verifica presença única,
valor exato, posição no `<head>` e ausência de scripts ou referências HTTP(S).

### Meta HandheldFriendly do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="HandheldFriendly" content="true">` no `<head>`. A declaração
estática sinaliza compatibilidade com navegadores móveis legados que reconhecem
essa convenção; não altera o layout por si só nem garante comportamento uniforme
em navegadores atuais. Não adiciona JavaScript, dependências ou recursos de rede.
Um teste offline verifica presença única, valor exato, posição no `<head>` e
ausência de scripts ou referências HTTP(S).

### Meta MobileOptimized do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="MobileOptimized" content="true">` no `<head>`. Essa convenção
legada pode ser reconhecida por alguns navegadores móveis; não altera o layout
por si só nem garante comportamento uniforme nos navegadores atuais. Não adiciona
JavaScript, dependências ou recursos de rede. Um teste offline verifica presença
única, valor exato, posição no `<head>` e ausência de scripts ou referências HTTP(S).

### Cor da barra de navegação do Windows no painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="msapplication-navbutton-color" content="#111827">` no `<head>`.
A declaração fornece a cor solicitada a ambientes Microsoft compatíveis; não
garante que navegadores ou sistemas atuais a exibam nem altera o tema geral do
painel. Não adiciona JavaScript, dependências ou recursos de rede. Um teste
offline verifica presença única, valor exato, posição no `<head>` e ausência
de scripts ou referências HTTP(S).


### Meta Apple Touch Fullscreen do painel HTML

O HTML autocontido de `muso central --html` declara uma única meta inline
`<meta name="apple-touch-fullscreen" content="yes">` no `<head>`.
A declaração solicita modo de tela cheia em ambientes Apple legados que
reconheçam essa convenção; o suporte depende do navegador e não garante
comportamento em versões atuais ou cria um aplicativo nativo. Não adiciona
JavaScript, dependências ou recursos de rede. Um teste offline verifica
unicidade, valor exato, posição no `<head>` e ausência de scripts ou
referências HTTP(S).



### Meta rating do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="rating" content="general">` no `<head>`. O valor `general`
é uma classificação declarativa legada para agentes/navegadores que reconheçam
essa convenção; não constitui verificação de idade, controle de acesso ou
garantia de classificação por mecanismos de busca. A declaração não adiciona
JavaScript, dependências ou recursos de rede. Um teste offline verifica
presença única, valor exato, posição no `<head>` e ausência de scripts ou
referências HTTP(S).


### Meta distribution do painel HTML

O HTML autocontido gerado por muso central --html declara uma única meta inline
`<meta name="distribution" content="global">` no `<head>`. O valor `global`
é um metadado declarativo legado para agentes que reconheçam essa convenção;
não publica o arquivo, não altera permissões nem controla a distribuição real
do conteúdo. A declaração não adiciona JavaScript, dependências ou recursos
de rede. Um teste offline verifica presença única, valor exato, posição no
`<head>` e ausência de scripts ou referências HTTP(S).

### Meta author do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="author" content="Agente Muso">` no `<head>`, identificando
o autor declarado do painel. A declaração é estática e não adiciona JavaScript,
dependências ou recursos de rede. Um teste offline verifica presença única,
conteúdo exato, posição no `<head>` e ausência de scripts ou referências HTTP(S).


### Meta designer do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="designer" content="Agente Muso">` no `<head>`, identificando
o designer declarado do painel. É um metadado estático; não identifica uma pessoa
física, não verifica autoria e não altera a apresentação. Não adiciona JavaScript,
dependências ou recursos de rede. Um teste offline verifica unicidade, conteúdo
exato, posição no `<head>` e ausência de scripts ou referências HTTP(S).


### Idioma declarado no painel HTML

O HTML autocontido de `muso central --html` inclui uma única meta inline
`<meta name="language" content="pt-BR">` no `<head>`, declarando o idioma
português do Brasil para agentes que reconheçam esse metadado. O atributo
`lang="pt-BR"` no elemento raiz continua sendo a declaração semântica
principal do idioma do documento. A meta não adiciona JavaScript, dependências
ou recursos de rede. Um teste offline verifica unicidade, valor exato, posição
no `<head>`, consistência com `html lang` e ausência de scripts ou referências
HTTP(S).

### Meta web_author do painel HTML

O HTML autocontido gerado por muso central --html declara uma única meta inline
<meta name="web_author" content="Agente Muso"> no <head>, como metadado
declarativo de autoria web. A declaração não comprova identidade, propriedade ou
autoria humana, nem garante interpretação por navegadores ou mecanismos de busca.
Não adiciona JavaScript, dependências ou recursos de rede. Um teste offline
verifica unicidade, conteúdo exato, posição no <head> e ausência de scripts
ou referências HTTP(S).

### Meta owner do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="owner" content="Agente Muso">` no `<head>`, como metadado
declarativo. A declaração não comprova propriedade legal, identidade ou autoria
humana, nem garante interpretação por navegadores ou mecanismos de busca.
Não adiciona JavaScript, dependências ou recursos de rede. Um teste offline
verifica unicidade, conteúdo exato, posição no `<head>` e ausência de scripts
ou referências HTTP(S).


### Meta publisher do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="publisher" content="Agente Muso">` no `<head>`, como identificação
declarativa do publicador informado pelo projeto. O metadado não comprova identidade,
propriedade ou publicação efetiva, nem garante interpretação por navegadores ou
mecanismos de busca. Não adiciona JavaScript, dependências ou recursos de rede.
Um teste offline verifica unicidade, conteúdo exato, posição no `<head>` e ausência
de scripts ou referências HTTP(S).


### Meta contributor do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="contributor" content="Agente Muso">` no `<head>`, como metadado
declarativo de contribuição informado pelo projeto. A declaração não comprova
identidade, autoria humana ou participação verificável, nem garante interpretação
por navegadores ou mecanismos de busca. Não adiciona JavaScript, dependências ou
recursos de rede. Um teste offline verifica unicidade, conteúdo exato, posição no
`<head>` e ausência de scripts ou referências HTTP(S).


### Meta sponsor do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="sponsor" content="Agente Muso">` no `<head>`, como metadado
declarativo de patrocinador informado pelo projeto. A declaração não comprova
patrocínio financeiro, relação comercial ou endosso por terceiros, nem garante
interpretação por navegadores ou mecanismos de busca. Não adiciona JavaScript,
dependências ou recursos de rede. Um teste offline verifica unicidade, conteúdo
exato, posição no `<head>` e ausência de scripts ou referências HTTP(S).


### Meta funding do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="funding" content="Agente Muso">` no `<head>`, como metadado
declarativo de informação de financiamento atribuída pelo projeto. A declaração
não comprova financiamento, doação, patrocínio financeiro ou relação comercial.
Não adiciona JavaScript, dependências ou recursos de rede. Um teste offline
verifica unicidade, conteúdo exato, posição no `<head>` e ausência de scripts
ou referências HTTP(S).

### Meta coverage do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="coverage" content="Brasil">` no `<head>`, informando declarativamente
que a cobertura geográfica indicada pelo projeto é Brasil. O metadado não comprova
alcance, disponibilidade ou atendimento em todas as regiões. Não adiciona JavaScript,
dependências ou recursos de rede. Um teste offline verifica unicidade, conteúdo exato,
posição no `<head>` e ausência de scripts ou referências HTTP(S).

### Meta target do painel HTML

O HTML autocontido gerado por `muso central --html` declara uma única meta inline
`<meta name="target" content="Brasil">` no `<head>`, após a meta `audience` e
antes da meta `creator`. O valor identifica declarativamente o país-alvo informado
pelo projeto; não comprova disponibilidade, alcance ou atendimento em território
nacional. A declaração não adiciona JavaScript, dependências ou recursos de rede.
Um teste offline verifica unicidade, conteúdo exato, posição no `<head>` e
ausência de scripts ou referências HTTP(S).


### Worker autônomo via GitHub Actions — Fase 0

O desenho do worker autônomo está em [CENTRAL/WORKER_DESIGN.md](CENTRAL/WORKER_DESIGN.md).
A Fase 0 entrega somente arquitetura, contrato e testes offline: não cria workflow
de worker ativo, não usa secrets, não chama provedores e não executa código gerado.
A frequência escolhida para uma futura Fase 1 é contínua: a cada 5 minutos,
24 horas por dia, todos os dias, com cron UTC `*/5 * * * *` e despacho
manual `workflow_dispatch`. A expressão está documentada, mas ainda não está
configurada em workflow.

### Worker autônomo — Fase 1, prova seca em modo observação

O workflow `.github/workflows/muso-worker.yml` está limitado a despacho manual por `workflow_dispatch`; não há `schedule` nesta etapa. Uma trava global impede execuções simultâneas e uma verificação de idempotência encerra o ciclo sem criar outra tarefa/PR se já existir uma PR sintética aberta. Quando prossegue, cria uma tarefa sintética, publica uma branch `worker/<task-id>` e abre PR somente depois de CI verde no head exato. Cada PR contém plano, diff descritivo, registro de testes e relatório.

Esta fase não reivindica tarefas reais da fila, não chama provedores, não usa chaves de provedor, não executa código gerado, não faz push direto em `main` e não realiza merge automático. O workflow usa o token efêmero do GitHub Actions com permissões mínimas necessárias para consultar PRs, branch, CI e PR. O schedule `*/5 * * * *` só poderá ser adicionado depois do primeiro disparo manual bem-sucedido e de autorização específica de Thiago; integrar esta PR não ativa cron nem substitui essa autorização.

### Observação somente leitura da fila — workflow independente

O observador de fila/orçamento roda em `.github/workflows/muso-worker-observe.yml`, separado da prova seca já integrada em `.github/workflows/muso-worker.yml`. A prova seca continua apenas com `workflow_dispatch`, sem cron e com trava de idempotência.

O observador permite disparo manual e declara cron UTC `*/5 * * * *`, mas o job agendado só executa quando `MUSO_WORKER_SCHEDULE_ENABLED=true` e o ref é `main`. A variável não é configurada nesta mudança. Ela deve permanecer ausente/desativada até um primeiro disparo manual bem-sucedido e autorização específica de Thiago.

O ciclo é somente leitura: valida `CENTRAL/QUEUE.md` e `data/usage.json`, publica relatório apenas no resumo do GitHub Actions e bloqueia seleção quando os dados estão ausentes ou inválidos. Não altera fila, orçamento ou arquivos versionados, não executa código gerado e não chama provedores. Permissões: somente `contents: read`; checkout sem persistência de credenciais; sem secrets, escrita ou merge automático.
