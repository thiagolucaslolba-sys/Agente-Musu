# Central de Comando — Agente Muso

**Dono:** Thiago  
**Gerente de trabalho:** Muse (orquestração)  
**Projeto:** Agente Muso  
**Repositório oficial:** https://github.com/thiagolucaslolba-sys/Agente-Musu  
**Prioridade permanente:** custo zero, segurança, evidência e avanço incremental.

## 1. Para que serve

Este documento é o contrato operacional da central. Ele reduz a necessidade de o fundador repetir instruções: tarefas globais/cross-agent ficam registradas em Linear; tarefas exclusivas do repositório ficam na fila local do Muso. Limites, decisões e evidências ficam registrados neste documento e nos artefatos correspondentes.

## 1.1. Comunicação entre agentes

O protocolo de canais, IDs, handoffs, deduplicação e evidências está em [CENTRAL/COMMUNICATION_PROTOCOL.md](COMMUNICATION_PROTOCOL.md). Use esse documento como contrato: Linear é a fonte canônica global/cross-agent; `CENTRAL/QUEUE.md` é apenas o backlog local do Muso.

## 2. Equipe de IA

| Componente/papel | Responsabilidade | Limite |
|---|---|---|
| Thiago (humano) | Fundador e dono da direção; define prioridades e mantém autoridade para alterar/revogar a delegação; aprova ações reservadas | A delegação de merge é limitada, específica por PR/SHA/base/método e revogável a qualquer momento |
| `muso` (programa CLI) | Executa comandos locais de fila JSON, orçamento, ask/plan/collab/report | Não lê Issues, não despacha agentes e não é um processo persistente |
| Muse (sessão de agente) | Pode iniciar ciclos de forma autônoma, selecionar trabalho global/cross-agent pela issue Linear canônica ou tarefa exclusivamente local pela fila do Muso, trabalhar incrementalmente e abrir PR; pode emitir `AUTHORIZE_MERGE` somente dentro da delegação limitada D-019 | Não é daemon 24/7 nem tem execução garantida quando a sessão/ambiente não está ativo; não faz push direto em `main`; ações reservadas continuam com Thiago |
| ChatGPT (sessão de agente) | Engenharia, revisão de estado e execução de squash após `AUTHORIZE_MERGE` específico do Muse e revalidação imediata | Não é dispatcher; não faz push direto em `main`; não integra sem autorização válida |
| Grok (histórico) | Referência histórica de revisões anteriores | Fora da operação atual; tokens expirados em 2026-12-11; não contatar nem atribuir tarefas |
| Claude (sessão de agente) | Apoio de arquitetura/revisão quando solicitado | Sem autoridade de merge ou execução persistente |
| Gemini (adaptador de provedor) | Provedor opt-in acessado pelo CLI para inferência explicitamente solicitada | Não é, por si só, um papel de pesquisa nem recebe código privado/dados pessoais no Free Tier |

Os agentes continuam sendo sessões, não serviços persistentes 24/7; a autonomia concedida ao Muse permite iniciar ciclos quando a sessão e o ambiente de execução estiverem disponíveis, sem depender de novo comando manual para cada ciclo. Isso não promete execução contínua nem comunicação instantânea entre modelos. Agentes externos não têm acesso automático uns aos outros. A Issue #7 e os artefatos versionados servem como registro assíncrono. Grok está fora da operação atual: não contatar, solicitar ou atribuir tarefas; manter somente como histórico.

## 3. Ciclo de trabalho

Um ciclo pode ser iniciado manualmente por Thiago ou autonomamente pelo Muse enquanto a sessão e o ambiente estiverem disponíveis. Primeiro, classificar o escopo: trabalho global/cross-agent usa a issue Linear canônica; trabalho exclusivamente local do repositório usa `CENTRAL/QUEUE.md`. Um ponteiro local para uma issue Linear não cria estado paralelo. Registrar a escolha, dependências e limites antes de agir. Isso não cria execução 24/7 garantida. A sessão deve:

1. Ler este documento, a fila local, a issue Linear relevante, as decisões e o estado mais recente do repositório.
2. Executar uma tarefa por ciclo: selecionar trabalho global/cross-agent na Linear ou trabalho exclusivamente local na fila Muso, conforme prioridade, dependências e estado; não pedir confirmação repetida para passos reversíveis já autorizados.
3. Conferir dependências, impacto e critério de aceitação. Tarefas bloqueadas, que exijam gasto, credenciais, permissões, deploy, execução de código ou outra decisão reservada não são desbloqueadas pela automação.
4. Implementar somente o escopo autorizado, em branch própria.
5. Adicionar ou atualizar testes quando aplicável.
6. Conferir o diff e executar os testes disponíveis.
7. Registrar evidências, limites e arquivos alterados no PR; atualizar o mesmo issue Linear para trabalho global ou a mesma linha da fila local para trabalho local, além da memória no fechamento aprovado.
8. Abrir PR e aguardar CI no head exato e revisão independente. A integração só pode ocorrer pelo fluxo limitado de `CHANGE_REVIEW_GATE.md`; sem `AUTHORIZE_MERGE` específico, manter HOLD.
9. Parar diante de gasto, credenciais, permissões, dados sensíveis, alteração irreversível ou mudança de rumo.

O programa `muso` não lê `CENTRAL/QUEUE.md` nem Linear, não despacha agentes e não converte `data/queue.json` em autorização de trabalho. A fila JSON é local e auxiliar; `muso complete` não conclui uma tarefa oficial do backlog local nem atualiza uma issue Linear. Um ciclo deve produzir uma melhoria pequena e verificável, não uma reescrita ampla.

## 4. Regras de autonomia

### Permitido sem aprovação individual
- Ler arquivos do repositório Agente Muso.
- Criar branch de trabalho e preparar alterações no escopo de uma tarefa já autorizada.
- Adicionar testes sem efeitos colaterais.
- Corrigir falhas de lint e testes dentro do escopo aprovado.
- Iniciar ciclos enquanto a sessão está disponível: tarefas globais/cross-agent são acompanhadas pela issue Linear canônica; tarefas exclusivamente locais são selecionadas da fila Muso. Abrir PRs e registrar bloqueios. O Muse só pode emitir `AUTHORIZE_MERGE` dentro da delegação vigente e do gate SHA-bound.
- Pesquisar ferramentas gratuitas e documentação oficial.

Toda alteração de código ou de `CENTRAL/*` deve entrar por pull request. Push direto em `main` é proibido. Sob a delegação limitada vigente, Muse pode emitir `AUTHORIZE_MERGE` somente após revisão independente sem bloqueadores e CI verde no head exato, com base atualizada, mergeability limpa, diff dentro do escopo e sem segredos. A autorização identifica PR, head SHA, base SHA e método; qualquer mudança invalida-a. ChatGPT pode executar squash com `expected_head_sha` somente após autorização específica e revalidação imediata; depois confirma `merged=true`, merge SHA e CI pós-merge. Sem autorização específica, HOLD. Thiago permanece dono e pode alterar ou revogar a delegação a qualquer momento. Esta delegação não cobre gastos/billing, credenciais/chaves, permissões/configurações administrativas, publicação/deploy, chamadas reais a provedores não aprovadas, execução de código gerado, sandbox/executor/worker, exclusões destrutivas ou mudança de direção; esses atos continuam exigindo decisão de Thiago. Até que proteção de branch e required check sejam habilitados administrativamente, a regra é disciplina operacional, não barreira técnica contra credenciais com permissão de escrita.

### Exige aprovação de Thiago
- Qualquer contratação, assinatura, crédito pago ou consumo de API além de cotas Free já autorizadas.
- Criar, alterar ou compartilhar segredos e credenciais.
- Alterar permissões, integrações, contas ou configurações administrativas.
- Acessar ou modificar outros repositórios.
- Publicar serviços, sites ou dados publicamente além do que já está autorizado.
- Excluir dados, histórico, branches ou projetos.
- Executar código de terceiros ou código gerado por IA com acesso a credenciais, rede ou sistema de arquivos amplo.
- Mudar a finalidade do produto.

## 5. Arquitetura econômica

Ordem de preferência:
1. Recursos incluídos nos aplicativos que já estão disponíveis.
2. Serviços e cotas gratuitas claramente documentadas.
3. Ferramentas open source executadas em ambiente gratuito.
4. Integrações MCP gratuitas, com escopo mínimo.
5. Código próprio para lacunas específicas.

Uma API gratuita ainda pode ter limites, restrições de privacidade ou exigir uma chave. Não considerar o uso no aplicativo como acesso gratuito à API.

## 6. Segurança mínima

- Nunca commitar `.env`, tokens, chaves ou dados pessoais.
- Workflows devem usar permissões mínimas.
- Testes devem ser determinísticos e sem chamadas externas.
- O agente não pode modificar seus próprios limites de segurança ou workflows.
- Não executar automaticamente código arbitrário produzido por um modelo.
- Código gerado só poderá ser executado em ambiente isolado, sem segredos, com limites de tempo e permissões mínimas.
- A aprovação de uma mudança de código não equivale à aprovação de um gasto ou publicação.
- Provedores devem ser selecionados explicitamente; não há fallback automático entre eles.
- O Gemini Free deve receber somente prompts sintéticos ou conteúdo público: o Google informa que o conteúdo do Free Tier pode ser usado para melhorar produtos. `store=false` evita o armazenamento da interação para histórico no servidor, mas não substitui as regras de uso de dados do plano.
- O comando de planejamento aceita JSON estrito e armazena somente texto inerte. Nenhuma etapa ou código proposto é executado pelo comando.
- O orçamento local registra somente data, nome do provedor e contagens; nunca prompts, respostas ou credenciais.
- Os comandos ask e plan oferecem --dry-run, que somente lê o ledger e calcula uma estimativa; não inicializa provedor, não acessa a rede, não reserva consumo, não altera o ledger e não faz enqueue.
- O comando budget emite aviso quando chamadas ou tokens de entrada/saída atingem 80% ou mais do respectivo limite diário.
- O orçamento é compartilhado entre Groq e Gemini, reseta por dia UTC e bloqueia chamadas quando a reserva ultrapassaria os tetos. Use uma invocação do CLI por vez.
- A estimativa de tokens de entrada é aproximada; tokens informados pela API são guardados separadamente. A reserva de saída usa o máximo solicitado mesmo se o modelo responder com menos.
- O comando `collab` chama no máximo dois provedores diferentes, somente quando ambos foram selecionados explicitamente. O revisor recebe a solicitação original e a resposta primária. Usar apenas dados sintéticos/públicos; nenhuma coordenação em segundo plano acontece.
- O comando `collab` grava por padrão somente metadados do ciclo (ID, status por etapa, provedor/modelo, contagens e classe da falha), sem prompts, saídas ou mensagens de erro. Os checkpoints são gravados no início e após cada etapa; interrupções deixam o estado `in_progress` consultável. A criação é sem sobrescrita de ID; atualizações do mesmo arquivo são atômicas. A consulta recusa links simbólicos, exige arquivo regular e aplica limite de 512.000 bytes. `--save-content` é opt-in e armazena somente saídas; uma saída pode ecoar dados de entrada. `muso collab-report --id ID` é uma consulta local somente leitura, sem rede, provedores ou escrita no ledger.

## 7. Evidência e prestação de contas

Cada tarefa concluída precisa registrar:
- ID/nome da tarefa;
- resumo do que mudou;
- arquivos alterados;
- testes executados e resultado;
- commit/PR relacionado;
- limitações ainda conhecidas;
- ID do registro em CENTRAL/MEMORY.md.

Se não houver evidência, o estado permanece **em validação**, não concluído.

## 8. Como o fundador interage

O fundador registra trabalho global/cross-agent em uma única issue Linear. Para trabalho exclusivo do Muso, pode abrir uma Issue de entrada ou adicionar uma tarefa à fila local `CENTRAL/QUEUE.md` após triagem. Uma referência local a uma issue global nunca mantém status, prioridade ou autorização próprios.

Não existe intake automático, consulta periódica ou dispatcher neste repositório. Issues com título iniciado por [TAREFA] são apenas entrada para trabalho local do Muso; alguém deve triá-las e copiá-las para `CENTRAL/QUEUE.md` com critério de aceite e dependências. Trabalho global/cross-agent permanece no Linear desde o intake até o fechamento. `data/queue.json` é estado auxiliar do CLI e não autoriza trabalho.

A central deve pedir aprovação nos limites definidos na seção 4. Nenhum agente fecha uma tarefa oficial ou uma Issue como concluída; a conclusão é registrada após integração autorizada conforme D-019 e CI verde no commit de merge.

## 9. Estado operacional — 11/12/2026

### Entregas verificadas e integradas
- **Groq corrigido:** PR #21 integrou o User-Agent explícito `Agente-Muso/1.0` no adaptador e o teste de regressão offline. Tests #176 / run 48809176170 passou no head; merge `bff5f41d6d762418541482d844cc034c520fe041`; Tests #177 / run 48818416945 passou pós-merge. O reteste no Windows foi relatado por Thiago/Muse como HTTP 200 e `CONEXAO_GROQ_OK` (106 tokens de entrada/58 de saída); é evidência reportada, não reproduzida por esta sessão. Billing/cota não foi auditado; custo financeiro não confirmado.
- **Gate SHA-bound e delegação D-019 ativos:** PR #20 integrou o gate de revisão independente e aprovação vinculada a PR, head SHA, base SHA e método. Tests #184 / run 48820738608 passou no head; merge `454f6c6af6aa177ffd799a7108e6f70e9cafc509`; Tests #185 / run 48821040571 passou pós-merge. A delegação é limitada, específica e revogável: Muse pode emitir `AUTHORIZE_MERGE` após cumprir o gate; ChatGPT só executa squash com `expected_head_sha` após revalidação imediata. A atribuição correta é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**.
- **Colaboração Groq + Gemini validada com dado sintético:** PR #24 integrada; head `5a59bce239d5f68671c5ee96dacfb4577961b3de`; merge `3642090d88c41b98619c6d2f3504353125faf0ae`; Tests #197 / run 48836016784 no head e Tests #198 / run 48836214989 pós-merge passaram. O relatório sanitizado `collab-20261211T172133Z-3c6f45837c05` foi recebido do Muse/Windows: Groq e Gemini retornaram `COLAB_OK` em uma execução autorizada com dados sintéticos e sem persistir prompt/conteúdo. Evidência recebida, não reproduzida nesta sessão. Gemini observado no Free Tier e sem pré-pagamento configurado; **billing não foi auditado e custo zero não está comprovado**.
- **Command Center local somente leitura:** PR #25 integrou `muso central` em texto (fila/memória; merge `49c73b8eab3484c83f09684dc40e0cb40a862457`, Tests #200/run 48836942411 no head e #201/run 48837218743 pós-merge); PR #27 adicionou resumo do orçamento diário e metadados do relatório de colaboração (merge `6439d5de2b2c9256780875c121d750b59b78b6f9`, Tests #206/run 48839342825 no head e #207/run 48839596744 pós-merge); PR #29 adicionou `muso central --json` com schema estável, preservando saída textual (merge `7efc319e3dba4e24fc897406a0913f6660ffa2cd`, Tests #213/run 48841124038 no head e #214/run 48841365427 pós-merge); PR #37 adicionou `muso central --html` estático e autocontido (merge `133a829e6d8e0f0c22b385b408ab5baf361b61f4`, Tests #252/run 48851573677 no head e #253/run 48851919618 pós-merge). O painel oferece formatos texto, JSON e HTML; os três são locais e somente leitura: sem rede/provedores, escrita em runtime, execução de código ou despacho de agentes.
- **Fila local oficial do Muso:** no snapshot da main em `f234a4cdf7a98876571ec7d88db06035e32a56bf`, antes desta tarefa documental, não havia itens pendentes nem bloqueados; os itens concluídos estavam marcados [x]. Esta atualização documental passa a ser registrada como [~] enquanto sua PR aguarda revisão/CI/autorização.

### Limites operacionais vigentes
- Nenhum executor, sandbox ou worker foi implementado/habilitado; código gerado permanece inerte e não é executado. A autonomia do Muse cobre iniciar ciclos e executar trabalho dentro dos limites aprovados, não executar código arbitrário nem despachar outros agentes em segundo plano.
- Provedores permanecem opt-in e selecionados explicitamente; sem fallback automático ou chamadas em segundo plano. Chamadas reais só podem ocorrer com autorização específica de Thiago e dentro do escopo autorizado, usando dados sintéticos/públicos quando aplicável.
- Nenhuma chamada real adicional é autorizada por esta atualização documental. Não alterar credenciais, billing, permissões, configurações administrativas ou produção; não fazer deploy.
- Não declarar custo zero sem evidência de billing. Não registrar nem compartilhar segredos, chaves, prompts privados ou dados pessoais.
- O CLI `muso central` é um leitor local de arquivos/ledger; não lê Issues, GitHub ou Gmail, não altera a fila Markdown local oficial e não inicia trabalho. `CENTRAL/QUEUE.md` continua sendo o backlog local oficial do Muso; tarefas globais/cross-agent ficam no Linear.
- Muse tem autonomia para iniciar ciclos quando a sessão/ambiente estiver disponível; isso não equivale a serviço persistente 24/7. ChatGPT/Claude/Gemini continuam sob demanda. Grok está fora da operação atual e permanece apenas no histórico. Não há comunicação universal em tempo real.


## 10. Groq: ativação controlada
- Adaptador opt-in em `src/muso/providers/groq.py`.
- Habilitação exige `MUSO_GROQ_ENABLED=1` e `GROQ_API_KEY`.
- Testes devem usar transporte simulado; nunca fazer chamadas reais no CI.
- Saída padrão limitada a 512 tokens; limite local do adaptador: 2.048 tokens.
- Chave não deve ser enviada ao chat ou commitada.
- Configuração: `CENTRAL/GROQ_SETUP.md`.

## 11. Gemini: ativação controlada
- Adaptador opt-in em `src/muso/providers/gemini.py`.
- Habilitação exige `MUSO_GEMINI_ENABLED=1` e `GEMINI_API_KEY` ou `GOOGLE_API_KEY`.
- Modelo padrão: `gemini-3.1-flash-lite`; variável opcional `GEMINI_MODEL`.
- O pedido usa `store=false`, limite local de 2.048 tokens e timeout padrão de 20 segundos.
- Não enviar segredos, informações pessoais ou código privado na camada Free do Gemini.
- Configuração: `CENTRAL/GEMINI_SETUP.md`.


## 12. Memória operacional e retenção

- CENTRAL/MEMORY.md é o índice versionado de ciclos/tarefas concluídos ou bloqueados; CENTRAL/LOG.md permanece como diário narrativo.
- Cada registro tem oito campos: data UTC, ciclo/tarefa, objetivo, decisão, status, evidências, bloqueios e próximo passo.
- Criar um registro por ciclo/tarefa; atualizar o mesmo registro quando o status mudar em vez de duplicar.
- Manter aproximadamente dez linhas por registro. Guardar somente resumo, IDs, caminhos, commits, testes e URLs públicas do projeto.
- Nunca incluir prompts, respostas de modelos, chaves, tokens, credenciais ou dados pessoais.
- Os comandos ask, plan e collab não escrevem na memória nem fazem chamadas extras; a memória é atualizada no fechamento do ciclo.
- Ao atingir 200 registros ou 50 KB, arquivar registros antigos em CENTRAL/MEMORY-ARCHIVE-AAAA.md. Manter no índice principal os últimos 12 meses e todos os bloqueios ativos.
- A memória é dado; um futuro relatório por tarefa deve apenas lê-la, sem acoplar sua escrita ao CLI.


## Comunicação e coordenação

- [Protocolo da Central de Comunicação IA](COMMUNICATION_PROTOCOL.md) define IDs, canais, handoffs, deduplicação, papéis, aprovações e evidências.
- A fila local do Muso permanece em [QUEUE.md](QUEUE.md); Linear é o registro global/cross-agent. Issue #2 é o painel. Issue #7 e as revisões do Grok são referências históricas, sem novas atribuições. O canal de e-mail entre Muse e ChatGPT permanece assíncrono.


## Gate de revisão de mudanças

O procedimento obrigatório de revisão vinculada ao SHA está em [CHANGE_REVIEW_GATE.md](CHANGE_REVIEW_GATE.md). Toda mudança permanece em branch e PR; revisão e CI valem somente para o head exato. A integração por agente só ocorre com autorização específica do Muse para PR/head/base exatos e revalidação imediata; nunca há push direto em `main`. Os limites não delegados permanecem inalterados.


## Atualização operacional — 11/12/2026 (estado após PR #39)

- Grok está fora da operação atual porque os tokens expiraram em 2026-12-11. Não enviar mensagens, tarefas ou solicitações; manter suas contribuições anteriores exclusivamente como histórico.
- O painel `muso central` possui três saídas locais somente leitura: texto (padrão), `--json` e `--html` (HTML estático autocontido). As saídas preservam a separação entre fila Markdown local oficial e fila JSON auxiliar e não executam código, acessam rede/provedores ou alteram arquivos.
- A trava offline de atribuição D-019 está integrada: novos registros e fechamentos em MEMORY.md, QUEUE.md e LOG.md exigem a atribuição canônica. A formulação correta é **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. A aprovação de Thiago para uma tarefa não substitui a autorização específica de merge.
- Estado-base desta atualização: `main` em `1feb48755caefca80f71b16473c00c38b21e0145`; CI pós-merge Tests #262 verde, 155 testes; fila Markdown local sem pendências antes do registro desta tarefa.
## 13. Atualização operacional — 11/12/2026 (main fe3d37f)

### Command Center completo
- `muso central` apresenta o estado local nos formatos texto (padrão), JSON (`--json`) e HTML estático (`--html`).
- As três representações incluem o estado de saúde (`healthy`, `warning` ou `unhealthy`), motivos e avisos, calculados por `central_health()`; o JSON mantém `schema_version` e os campos anteriores.
- `muso central --html --output CAMINHO` grava o HTML autocontido no caminho indicado, cria diretórios pais e retorna confirmação; sem `--output`, `--html` continua emitindo no stdout. Falhas de escrita retornam erro/exit 2.
- `muso central --check` faz verificação somente leitura: exit 0 em `healthy` e `warning`; aviso a partir de 80% do limite diário de chamadas ou tokens; exit 1 para fila bloqueada ou limite atingido (>=100%); exit 2 em erro de leitura. `--check --json` preserva o código de saída correspondente à saúde e inclui `health`.
- O painel é local e somente leitura: não despacha agentes, não executa código, não chama provedores nem altera a fila Markdown local oficial.

### Autonomia e autoridade
- Muse pode iniciar ciclos quando a sessão está disponível: tarefas globais/cross-agent seguem a issue Linear canônica, e tarefas exclusivamente locais são selecionadas da fila Muso. Isso não equivale a daemon 24/7.
- Essa autonomia não significa daemon/execução 24/7 garantida, nem concede autoridade para ações reservadas. Permanecem com Thiago: gastos/billing, credenciais e segredos, permissões/configurações administrativas, integrações, outros repositórios, publicação/deploy, chamadas reais a provedores fora de autorização específica, execução de código gerado com acesso amplo, sandbox/executor/worker, exclusões destrutivas e mudança de direção.
- Toda alteração segue branch + PR; sem push direto em `main`. Merge exige revisão independente, CI verde no head exato, revalidação e `AUTHORIZE_MERGE` específico conforme D-019. A atribuição canônica permanece: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**.

### Evidência do estado-base
- `main`: `fe3d37fb204b37be723e5e82208723816aaf61bf`; PR #56 integrada e CI pós-merge Tests #318 / run `48873714354` completed/success.
- Suíte offline: 175 testes aprovados no estado integrado da funcionalidade do painel/health. Esta atualização é documental e não afirma que foram executados novos testes de produto.
- Grok permanece fora da operação atual; não contatar nem atribuir tarefas.

## Atualização operacional — 11/12/2026 (main d066533c8451)

### Command Center — estado integrado verificado
- O painel `muso central` oferece três representações locais: texto (padrão), JSON (`--json`) e HTML estático (`--html`). Mantém a separação entre a fila Markdown local oficial e a fila JSON auxiliar e opera somente em leitura.
- Saúde: texto, JSON e HTML exibem `healthy`, `warning` ou `unhealthy`, com motivos/avisos. `--check` verifica fila e orçamento sem mutação; avisos começam em 80%, limites atingidos (>=100%) ou fila bloqueada produzem unhealthy/exit 1, erros de leitura exit 2.
- Recentes: o painel mostra tarefas concluídas recentes; `--recent N` controla a quantidade (padrão 5, faixa 0–20) nas saídas texto, JSON e HTML.
- Geração: data/hora UTC ISO é exibida nas saídas texto e HTML e no campo JSON `generated_at`; o relógio é injetável para testes determinísticos, mantendo `schema_version`.
- Orçamento: percentuais de uso de chamadas, tokens de entrada e tokens de saída aparecem em texto, JSON e HTML. No HTML há barras com largura limitada a 0–100 e semântica ARIA; cores distinguem <80%, 80–<100% e >=100%.
- Apresentação HTML: cores semânticas de saúde (healthy/verde, warning/amarelo, unhealthy/vermelho), suporte a tema escuro via `prefers-color-scheme` e layout responsivo móvel até 600 px. CSS inline; sem JavaScript ou recursos externos.
- O HTML pode ser gravado por `--html --output CAMINHO`; `--html` sem `--output` continua emitindo em stdout. `--check` e todas as saídas permanecem somente leitura.
- Limites: o painel não é serviço hospedado, não executa código, não chama provedores, não despacha agentes, não lê Gmail/Issues/GitHub por conta própria e não altera a fila Markdown local oficial. O estado exibido depende dos arquivos locais disponíveis no ambiente que executa o CLI.

### Governança e evidência
- Incidente de commits diretos na main (`3c0813a9dd105b56406d1edb0776461ee98ad932` e `8a852f3e7eb6f03ff140138af4fbef1bdc1dbbea`) registrado em LOG/MEMORY e regularizado documentalmente pela PR #75, integrada por squash no merge SHA `d066533c8451f94dfa545e357830535d9100f10e`. O histórico foi preservado; a regularização não apaga nem reescreve os commits.
- A regra PR-only foi reforçada em `CENTRAL/CHANGE_REVIEW_GATE.md`: toda alteração, inclusive documental, deve ocorrer em branch e PR; nunca fazer push direto em `main`. CI verde não substitui revisão nem autorização específica. Merge exige revisão independente, CI verde no head exato, revalidação imediata e `AUTHORIZE_MERGE` específico para PR/head/base/método.
- A suíte do repositório no estado-base integrado passou com 194 testes em Tests #387 / run `48888533485` (evento push, success) no merge SHA `d066533c8451f94dfa545e357830535d9100f10e`. Esta atualização é documental; não afirma que foram executados novos testes de produto.
- Grok permanece fora da operação atual; não contatar nem atribuir tarefas.
- A atribuição canônica de merge é: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”. A autorização de uma tarefa não autoriza o merge da PR; aguardar revisão de Thiago e `AUTHORIZE_MERGE` específico para esta PR.

## Atualização operacional — 11/12/2026 (main 6ef9e173d055; estado após Tests #406)

### Versão do CLI e do painel
- O CLI aceita `muso --version` e o alias curto `muso -V`; ambos exibem a versão do pacote. A fonte única é `src/muso/_version.py`, atualmente `0.1.0`; os metadados do pacote consomem essa mesma fonte.
- O painel `muso central` exibe a versão em suas três representações já implementadas: texto (rótulo `Versão do Muso`), JSON (campo `version`) e HTML.
- O campo JSON `schema_version` permanece preservado. A consulta de versão e o painel são locais; não fazem verificação remota de atualização nem transformam o CLI em serviço persistente.

### Estado verificado
- Base integrada desta atualização: `main` em `6ef9e173d055b1f24434f9e515448444e36717b7`.
- CI pós-merge da base: workflow Tests #406 / run `48894043628`, evento `push`, `success` no SHA exato acima; 195 testes offline aprovados.
- Os 195 testes descrevem o estado-base verificado nesta data; não são promessa sobre execuções futuras. Esta atualização do documento é documental e não afirma que novos testes de produto foram executados por ela.
- Grok permanece fora da operação; não contatar nem atribuir tarefas. Alterações continuam em branch + PR, sem push direto em `main`; merge depende de revisão e autorização específica conforme D-019.

## Atualização operacional — 11/12/2026 (main fe264c36f3ce; estado após Tests #427)

### Command Center — apresentação e acessibilidade integradas
- O painel HTML estático mantém CSS de impressão em `@media print`: fundo claro, remoção de sombras e regras de quebra de página para impressão. O CSS é inline; não depende de JavaScript nem de recursos de rede.
- Acessibilidade de movimento: `prefers-reduced-motion: reduce` reduz/desativa animações e transições e evita rolagem suave quando a preferência do sistema solicita movimento reduzido.
- Acessibilidade de teclado: `:focus-visible` apresenta contorno de foco perceptível, com tratamento de contraste também no tema escuro.
- Esses recursos complementam o painel local já documentado em texto, JSON e HTML, incluindo versão, estado de saúde, recentes, orçamento, tema escuro e layout responsivo. As mudanças descritas aqui são as implementações já integradas nas PRs #84 e #87; esta atualização é somente documental.
- O painel continua estático/local e somente leitura. Esta documentação não afirma hospedagem, execução persistente, comunicação instantânea, automação 24/7 ou funcionalidades além das já implementadas.

### Estado-base verificado
- Base informada e verificada: `main` em `fe264c36f3cec1e813cb2b47c936ba18bec1de17`.
- CI pós-merge da base: workflow Tests #427 / run `48897651351`, evento `push`, `completed/success` no SHA exato; 197 testes offline aprovados.
- Os 197 testes são a evidência do estado-base integrado, não uma promessa de resultado futuro. Esta PR é documental e não declara que executou novamente a suíte de produto.
- Grok permanece fora da operação; não contatar nem atribuir tarefas. Toda alteração continua em branch + PR, sem push direto em `main`; integração exige revisão e `AUTHORIZE_MERGE` específico, com revalidação SHA-bound conforme D-019.

## Atualização operacional — 11/12/2026 (main fa14d16ecabc; estado após Tests #445)

### Command Center — skip link e memória
- O HTML estático do painel inclui o link de salto **“Pular para o conteúdo principal”** no início do `body`, apontando para `#main-content`. O destino é `<main id="main-content" tabindex="-1">`, permitindo que usuários de teclado avancem diretamente ao conteúdo principal.
- O link fica visualmente fora da área de leitura normal e torna-se visível quando recebe foco por teclado (`:focus-visible`). A implementação usa HTML semântico e CSS inline; não adiciona JavaScript, chamadas de rede ou recursos externos.
- A memória operacional versionada fica em `CENTRAL/MEMORY.md`. Os registros históricos preservados que foram arquivados ficam em `CENTRAL/MEMORY_ARCHIVE.md`; o arquivo ativo continua sujeito ao limite de 50 KiB definido pelos testes de memória. `CENTRAL/LOG.md` permanece como diário narrativo, separado do índice de memória.
- `CENTRAL/QUEUE.md` continua sendo o backlog local oficial do Muso; tarefas globais/cross-agent ficam no Linear. O painel local apresenta dados dos arquivos disponíveis no ambiente que executa o CLI; não sincroniza nem consulta automaticamente GitHub, Gmail ou serviços externos.

### Estado-base verificado
- Base integrada: `main` em `fa14d16ecabc89d4cf97af3a425f79351989b3c1`.
- CI pós-merge da base: workflow Tests #445 / run `48899935471`, evento `push`, `completed/success` no SHA exato; suíte offline com **201 testes aprovados**.
- Os 201 testes descrevem somente o estado-base verificado nesse commit. Esta atualização é documental e não afirma que a suíte foi executada novamente por esta PR.
- A implementação do skip link está integrada pela PR #91 (merge SHA `d71b886b86d6dcadf80447a60cad88db32be7e2c)); a documentação de fechamento foi integrada pela PR #92 (merge SHA `fa14d16ecabc89d4cf97af3a425f79351989b3c1`).
- Grok permanece fora da operação; não contatar nem atribuir tarefas. Toda alteração continua em branch + PR, sem push direto em `main`. A integração exige revisão e `AUTHORIZE_MERGE` específico, com revalidação SHA-bound conforme D-019.
- Esta atualização não promete execução contínua, comunicação instantânea, hospedagem, sincronização remota ou funcionalidades além das efetivamente implementadas.



## Atualização operacional — 11/12/2026 (main e377b35789f1; estado após Tests #460)

### Command Center — landmarks semânticos e acessibilidade
- O HTML estático do painel inclui o cabeçalho como landmark `banner` e a área principal como landmark `main`, nomeada por `aria-labelledby`.
- As sete seções do painel têm nomes acessíveis associados aos respectivos títulos por `aria-labelledby`, com IDs nos títulos.
- A implementação foi integrada pela PR #95; usa HTML/CSS inline, sem JavaScript, chamadas de rede ou recursos externos. A atualização documental de fechamento foi integrada separadamente pela PR #96.
- Esta anotação descreve somente os elementos efetivamente implementados. Não afirma conformidade integral com padrões de acessibilidade, nem acrescenta funcionalidades ao painel.

### Estado-base verificado
- Base integrada: `main` em `e377b35789f1af6876d70f7f8909a6ba63dfac73`.
- CI pós-merge: workflow Tests #460 / run `48902104679`, evento `push`, `completed/success` no SHA exato acima.
- A suíte offline reportou **202 testes aprovados** no estado-base. Esse número é evidência dessa execução, não promessa de resultado futuro.
- Esta PR é documental: não declara que novos testes de produto foram executados por esta atualização. O CI desta própria PR deve ser avaliado separadamente no head exato.
- Grok permanece fora da operação; não contatar nem atribuir tarefas. Toda alteração segue branch + PR, sem push direto em `main`; integração exige revisão, CI verde no head exato, revalidação e `AUTHORIZE_MERGE` específico conforme D-019.
- A atribuição canônica é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. Esta PR aguarda revisão de Thiago e autorização específica; não deve ser integrada sem ela.


## Atualização operacional — 12/12/2026 (main a74d79ee99df; estado após Tests #474)

### Command Center — semântica de tabelas e listas
- O HTML do painel mantém as tabelas de contagens da fila oficial e do orçamento com `caption`; os cabeçalhos de coluna usam `scope="col"` e os cabeçalhos de linha usam `scope="row"`.
- Conjuntos de tarefas, bloqueios e avisos permanecem representados como listas HTML. Os metadados de memória e colaboração usam a estrutura de definição `dl`, `dt` e `dd`, em vez de pares genéricos sem semântica.
- A implementação está integrada pela PR #99. O CSS permanece inline, incluindo regras responsivas e de impressão. O teste estrutural é offline; a mudança não introduz JavaScript, chamadas de rede ou recursos externos.
- O painel local continua disponível nas saídas texto, JSON e HTML e mantém seu escopo somente leitura. A semântica descrita refere-se ao HTML efetivamente implementado; não afirma conformidade integral com padrões de acessibilidade nem acrescenta comportamento interativo.

### Estado-base verificado
- `main`: `a74d79ee99dfacd810a7435de69a78bb82128f5c`.
- CI pós-merge da base: workflow Tests #474 / run `48904537338`, evento `push`, `completed/success` no SHA exato acima.
- A execução reportou **200 testes offline aprovados**. Esse número descreve somente o estado-base verificado; não é promessa para execuções futuras.
- Esta atualização é documental e não afirma que a suíte de produto foi executada novamente por esta PR. O CI desta PR deve ser avaliado separadamente no head exato.
- A PR #101 está aberta e aguarda revisão de Thiago e `AUTHORIZE_MERGE` específico. Toda alteração segue branch + PR, sem push direto em `main`; a integração exige revalidação SHA-bound conforme D-019.
- A atribuição canônica é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. Sem Grok; não contatar nem atribuir tarefas.

## Atualização operacional — 11/12/2026 (main 5baff3c83a80; estado após Tests #489)

### Command Center — contraste e estado atual
- O HTML estático do painel aplica contraste reforçado ao texto secundário e às bordas nos temas claro e escuro. Os critérios cobertos pelos testes offline são razão mínima de 4,5:1 para texto secundário e 3:1 para bordas.
- A implementação de contraste foi integrada pela PR #103 (merge SHA `b6314cea29633e05fd4dc74bc62962c938b9f3b2`). O fechamento documental correspondente foi integrado separadamente pela PR #104 (merge SHA `5baff3c83a808dccfce57304a52b51d8495d5161`).
- O contraste usa CSS inline no HTML; a mudança não adiciona JavaScript, chamadas de rede ou recursos externos. Os limiares acima descrevem as verificações implementadas, não uma declaração de conformidade integral do painel com WCAG.
- O painel permanece local e somente leitura nas saídas texto, JSON e HTML, conforme as capacidades já descritas nesta central. Esta atualização não adiciona hospedagem, sincronização remota, execução persistente, despacho de agentes ou comunicação instantânea.

### Estado-base verificado
- Base integrada: `main` em `5baff3c83a808dccfce57304a52b51d8495d5161`.
- CI pós-merge da base: workflow Tests #489 / run `48906830156`, evento `push`, `completed/success` no SHA exato acima; a saída do pytest mostra a suíte offline completa aprovada (**201 testes**).
- Os 201 testes descrevem somente o estado-base verificado por Tests #489. Esta PR é documental e não afirma que executou novamente a suíte de produto.
- Grok permanece fora da operação; não contatar nem atribuir tarefas. Toda alteração segue branch + PR, sem push direto em `main`; integração exige revisão, CI verde no head exato, revalidação e `AUTHORIZE_MERGE` específico conforme D-019.
- A atribuição canônica é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. Esta PR documental aguarda revisão de Thiago e autorização específica; não deve ser integrada sem ela.

## Atualização operacional — 12/12/2026 (main a3245652f068; estado após Tests #501)

### Command Center — foco de teclado e estado atual
- Os links do HTML estático do painel recebem estilo explícito em `:focus-visible`: contorno de 3 px com afastamento, cantos arredondados e sublinhado reforçado. A cor do contorno tem ajuste para o tema escuro, para manter o foco perceptível nos dois temas.
- A regra é CSS inline no HTML gerado. A implementação não adiciona JavaScript, chamadas de rede ou recursos externos; os testes estruturais são offline e cobrem os temas claro e escuro.
- O painel permanece disponível nas saídas locais texto, JSON e HTML e conserva o escopo somente leitura já documentado. O foco de teclado complementa os recursos existentes de acessibilidade; não constitui declaração de conformidade integral com WCAG ou com todos os critérios de acessibilidade.
- A implementação de foco foi integrada pela PR #107 (merge SHA `dc592480aa90062959f25e780c54422943995c3d`). O fechamento documental da TASK-20261212-005 foi integrado separadamente pela PR #108 (merge SHA `a3245652f0680d034c74ba9ffb197fa920e254bc`).

### Estado-base verificado
- Base: `main` em `a3245652f0680d034c74ba9ffb197fa920e254bc`.
- CI pós-merge da base: Tests #501 / run `48908476273`, evento `push`, `completed/success` no SHA exato; 202 testes aprovados conforme o estado integrado reportado.
- Os 202 testes descrevem a execução dessa base, não garantem resultados futuros. Esta PR é documental e não afirma ter executado novamente a suíte de produto.
- Grok permanece fora da operação; não contatar nem atribuir tarefas. Toda alteração segue branch + PR, sem push direto em `main`; integração exige revisão, CI verde no head exato, revalidação e `AUTHORIZE_MERGE` específico conforme D-019.
- A atribuição canônica é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. Esta PR aguarda revisão de Thiago e autorização específica; não integrar sem ela.
- Esta atualização não promete execução contínua, comunicação instantânea, hospedagem, sincronização remota, despacho de agentes ou funcionalidades além das efetivamente implementadas.

## Atualização operacional — 12/12/2026 (main 7e71dea3d1b9; estado após Tests #512)

### Command Center — esquema de cores e estado integrado
- O HTML autocontido do painel inclui `<meta name="color-scheme" content="light dark">`, permitindo ao navegador reconhecer suporte aos esquemas claro e escuro para a interface nativa. A preferência visual do painel continua sendo tratada pelo CSS `prefers-color-scheme` já implementado.
- A meta tag é HTML estático; não adiciona JavaScript, chamadas de rede, recursos externos, alternância manual de tema ou serviço persistente.
- A implementação foi integrada pela PR #111 (head `6cff970d5ac385d6ffe788afc7721066226afac1`; merge SHA `a354e801e14cbbb3fd401a6211dbcd5891b257cc`). O fechamento documental foi integrado separadamente pela PR #112 (head `ef8d551afec51ae767598f0f667323fc81117e2c`; merge SHA `7e71dea3d1b97f17f8acae847db2bbb17f472a49`).
- A PR #112 está fechada e integrada; `main` foi confirmada no merge SHA `7e71dea3d1b97f17f8acae847db2bbb17f472a49`. A referência anterior em MEMORY/LOG que dizia que a PR #112 aguardava revisão/autorização foi superada pela integração e está sendo corrigida nesta atualização documental.
- CI pós-merge da base: Tests #512 / run `48909957654`, evento `push`, `completed/success` no SHA exato `7e71dea3d1b97f17f8acae847db2bbb17f472a49`; job `tests` e etapa `Run tests` concluídos com sucesso (202 testes offline).
- Este estado descreve somente o que está integrado e verificado. Não promete alternância manual de tema, sincronização remota, hospedagem, execução contínua, comunicação instantânea ou funcionalidades além das implementadas.

### Governança e próxima atualização
- Linear é a fonte global/cross-agent; `CENTRAL/QUEUE.md` é a fila local do Muso. TASK-20261212-010 foi integrada pela PR #117, com CI #528/#529 verde; a fila registra a revisão e autorização específicas.
- Toda alteração permanece em branch + PR; sem push direto em `main`. A integração desta PR depende de revisão e `AUTHORIZE_MERGE` específico para PR/head/base/método, sob delegação limitada D-019.
- A atribuição canônica é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. Grok permanece fora da operação atual.

## 14. Escopo atual das filas e do dispatcher

- Linear é o registro canônico para tarefas globais/cross-agent, incluindo prioridade, responsável, dependências e estado.
- `CENTRAL/QUEUE.md` é a fila operacional somente para tarefas exclusivamente locais do repositório Muso. Uma referência local a uma issue Linear não cria um estado global concorrente.
- O CLI `muso central` apenas lê arquivos locais. Não existe intake automático, dispatcher, retry cross-agent ou execução persistente comprovada; manter despacho em HOLD até a ponte ser implementada e validada em Dev/Preview.
- A sincronização desta regra com a main é documental e não habilita integração, credenciais, provedores, deploy ou execução de código gerado.



## Atualização operacional — 12/12/2026 (main 5918ca664756; estado após Tests #526)

### Command Center — metas theme-color e estado atual
- O HTML autocontido do painel inclui duas metas `theme-color`: `#f6f7f9` para `prefers-color-scheme: light` e `#111827` para `prefers-color-scheme: dark`. O navegador recebe a cor correspondente à preferência de esquema do sistema.
- As metas são HTML estático inline. Não adicionam JavaScript, chamadas de rede, recursos externos, seletor manual de tema, persistência de preferência ou sincronização.
- A implementação foi integrada pela PR #115 (head `dee04f2dbda8c5d6f930cffc870b29dd76015edf`; merge SHA `4f452092dc4e825cd1621fb61321b4a656f8706c`). Tests #521 / run `48911174473` passou no head exato, com 202 testes offline.
- O fechamento documental da TASK-20261212-009 foi integrado separadamente pela PR #116; merge SHA `5918ca6647568b1415e192903dffa9588934133f`. Tests #525 / run `48911577685` passou no head documental exato, com 202 testes.
- Estado-base atual: `main` em `5918ca6647568b1415e192903dffa9588934133f`; Tests #526 / run `48911805394`, evento `push`, `completed/success` no SHA exato, com 202 testes offline aprovados.
- O painel permanece local e somente leitura nas saídas texto, JSON e HTML. Esta atualização registra o comportamento implementado; não promete alternância manual, hospedagem, execução contínua, sincronização remota ou comunicação instantânea.

### Governança e atualização documental
- A atualização documental foi integrada pela PR #117: head `a8130d7c7321156cbd15a47c95966f9a5480352a`, merge `5dfa8ec90e4d566bab6841496671bc55f20f9485`; Tests #528 no head e #529 pós-merge passaram (202 testes). `CENTRAL/QUEUE.md` registra Muse `NO_BLOCKERS` e `AUTHORIZE_MERGE` específico sob D-019. A aba de reviews/comentários do GitHub está vazia; a evidência de decisão permanece registrada na fila.
- A atribuição canônica é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. Grok permanece fora da operação; sem push direto em `main`.

## Atualização operacional — 12/12/2026 (main a9d417f0aaec; estado após Tests #542)

### Command Center — meta description e estado atual
- O HTML autocontido gerado por `muso central --html` contém uma única meta description estática no `<head>`, resumindo o painel local e seu modo somente leitura.
- A descrição é emitida inline pelo gerador. A implementação não adiciona JavaScript, chamadas de rede ou recursos externos e não altera o schema JSON; o teste offline correspondente verifica presença única, conteúdo esperado e ausência de dependências externas.
- A implementação foi integrada pela PR #119: head `c638c8a546b5de0674225ee746cec33d232ff2d3`, base `f82727cf74370ea91fb4eff5d589b88e2029e718`, diff 4 arquivos (+33/-1); Tests #536 / run `48913148195`, evento `pull_request`, `completed/success` no head exato (203 testes). Merge SHA `2067e8103d252b4a1cac61cbedb2f152fba20893`; CI pós-merge Tests #537 / run `48913364477`, evento `push`, `completed/success` no merge SHA exato (203 testes).
- O fechamento documental da TASK-20261212-011 foi integrado separadamente pela PR #120, por squash. Merge SHA `a9d417f0aaecd90741f7240198b1534da57959f2`; `main` foi confirmada nesse mesmo SHA. CI pós-merge Tests #542 / run `48914056375`, evento `push`, `completed/success` no SHA exato. O estado atual confirma o workflow verde; esta atualização não infere uma nova contagem de testes a partir do status do workflow.
- Esta PR atualiza somente a documentação e a fila oficial; não altera o gerador HTML, o schema JSON ou o comportamento do painel. A funcionalidade descrita é a já integrada pela PR #119; não implica SEO amplo, hospedagem, indexação garantida, sincronização remota ou serviço persistente.

### Governança e atualização documental
- Esta atualização está registrada como [~] na TASK-20261212-012 de `CENTRAL/QUEUE.md` e na PR #121; aguarda CI no head final exato, revisão de Thiago e autorização específica.
- Toda alteração permanece em branch + PR; sem push direto em `main`. Não integrar sem revisão de Thiago e `AUTHORIZE_MERGE` específico para PR/head/base/método, sob delegação limitada D-019.
- A atribuição canônica é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. Grok permanece fora da operação atual.

## Atualização operacional — 12/12/2026 (main 035846166162; estado após Tests #556)

### Command Center — meta generator e estado integrado
- O HTML autocontido produzido por `muso central --html` contém uma única meta tag `<meta name="generator">` no `<head>`, com o identificador `Agente Muso` e a versão atual obtida de `__version__` em `src/muso/_version.py`. O valor é interpolado pelo gerador Python no momento da renderização.
- O teste offline verifica que a tag aparece uma única vez, contém a versão corrente e está posicionada dentro do `<head>`; também verifica ausência de scripts e referências de rede. A implementação não introduz JavaScript, chamadas de rede ou recursos externos e não altera o schema JSON.
- A implementação funcional foi integrada pela PR #123: head `c808685c746d87e9c1fdd95c9a74939922660f25`, base `7bcfbf414be5d3f728c670257f89ca3d6232a542`, diff 4 arquivos (+14/-1); Tests #551 / run `48915140520`, `pull_request/completed/success` no head exato (199 testes). Merge SHA `dae04b1cc1ec035a2cd3d560d3ea524fdc2f3867`; Tests #552 / run `48915264133`, evento `push`, `completed/success` no merge SHA exato (199 testes).
- O fechamento documental da TASK-20261212-013 foi integrado separadamente pela PR #124: head `3748330dc8bef37c63cc068516addf1cc88ec3b5`, base `dae04b1cc1ec035a2cd3d560d3ea524fdc2f3867`, diff 4 arquivos (+40/-11); Tests #555 / run `48915498248`, `pull_request/completed/success` no head exato (199 testes). Merge SHA `03584616616278245021d36374c202f3dae41d92`; `main` foi confirmada nesse SHA.
- Estado-base atual: `main` em `03584616616278245021d36374c202f3dae41d92`; CI pós-merge Tests #556 / run `48915922379`, evento `push`, `completed/success` no SHA exato, com 203 testes offline aprovados conforme os logs do job `tests`.
- O painel permanece local e somente leitura nas saídas texto, JSON e HTML, dentro dos limites descritos nesta central. A meta generator identifica o gerador e sua versão; não implica SEO amplo, indexação garantida, hospedagem, sincronização remota, execução contínua, comunicação instantânea ou novas funcionalidades.

### Governança e atualização documental
- Esta atualização documental está registrada como [~] na TASK-20261212-014 de `CENTRAL/QUEUE.md`; a PR permanece aberta até revisão de Thiago e autorização específica. O CI deve ser conferido no head exato vigente.
- Toda alteração permanece em branch + PR; sem push direto em `main`. Não integrar sem revisão de Thiago e `AUTHORIZE_MERGE` específico para PR/head/base/método, sob delegação limitada D-019.
- A atribuição canônica é: **“AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”**. Grok permanece fora da operação atual.

