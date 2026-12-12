# Worker autônomo via GitHub Actions — desenho da Fase 0

**Status:** Fase 0 — desenho e contrato offline; ainda não existe worker agendado ativo.  
**Base de referência:** `main` em `110908bae8649bc35db7ee500d6b4cef81d2633a`.  
**Escopo deste ciclo:** especificação, testes offline do contrato da fila/orçamento e documentação.  
**Regra de execução:** nenhum workflow de worker, segredo, chamada real a provedor, deploy ou execução de código gerado será criado nesta fase.

## 1. Objetivo

Preparar a transição do Agente Muso de ciclos manuais para um worker autônomo que, no futuro, acorde por agenda ou despacho manual, leia a fila central, selecione uma única tarefa elegível, respeite limites de custo e segurança, produza evidências e entregue mudanças por Pull Request. A autonomia deve significar continuidade operacional rastreável — não poder irrestrito.

O agendador será GitHub Actions. A fila existente e os contratos de orçamento são as fontes de verdade; a execução futura deve ser idempotente, auditável e interrompível. Nenhuma automação pode contornar as regras de PR-only, revisão independente ou autorização de merge D-019.

## 2. Fases

### Fase 0 — desenho (este PR)

- Documentar arquitetura, contrato, limites, orçamento, falhas e frequência.
- Testar offline, sem rede, os invariantes do contrato da fila e do orçamento.
- Atualizar README e registrar TASK-20261212-082 como `[~]`.
- Não criar workflow ativo de worker, credenciais, segredos, chamadas reais a provedores ou executor de tarefas.
- Não executar código gerado. Os testes desta fase apenas leem e validam dados/documentação e as implementações existentes de fila/orçamento.

**Saída:** desenho revisável e contrato testado; nenhum worker em operação.

### Fase 1 — agendador e ciclo seguro, em PR separada

Após aprovação específica de Thiago e revisão independente:

- Criar workflow GitHub Actions com `schedule` e `workflow_dispatch`, inicialmente em modo de observação/planejamento, sem chamadas externas a modelos e sem execução de código gerado.
- Permissões mínimas do workflow: `contents: read`; sem `secrets`, sem token de escrita e sem acesso a ambientes protegidos.
- Concorrência serializada por repositório/worker; um ciclo por vez; timeout global e cancelamento controlado.
- Ler fila e orçamento, validar estado, selecionar no máximo uma tarefa elegível e produzir relatório/evidência. Não concluir nem alterar estado da tarefa se não houver ação autorizada e evidência suficiente.
- Nenhum merge automático. Mudanças de código/documentação são propostas em branch e PR; nunca push direto em `main`.
- Validar manualmente `workflow_dispatch` antes de ativar o cron. A ativação do agendamento exige autorização explícita separada.

### Fase 2 — autonomia operacional controlada

Somente após Fase 1 estável, avaliação de segurança e autorização específica:

- Permitir execução de tarefas classificadas e explicitamente elegíveis, uma por ciclo, com allowlist de operações.
- Separar planejamento, execução, revisão independente e integração. Muse continua coordenador/revisor; ChatGPT executor conforme delegação; Thiago mantém autoridade sobre custo, credenciais, permissões, deploy e decisões reservadas.
- Provedores externos continuam desligados por padrão. Cada habilitação exige decisão específica de custo/privacidade e orçamento aprovado; os limites técnicos nunca equivalem a autorização de gasto.
- Manter PR-only, revisão independente `NO_BLOCKERS`, autorização específica `AUTHORIZE_MERGE` sob D-019, revalidação de head e merge com `expected_head_sha`.
- Expandir escopo gradualmente, com kill switch, auditoria, métricas de falha e rollback documentado.

## 3. Frequência escolhida por Thiago

Frequência pretendida para a Fase 1, quando sua ativação for autorizada:

- Execução contínua: a cada 5 minutos, 24 horas por dia, todos os dias.
- Cron GitHub Actions (UTC): `*/5 * * * *`.
- Despacho manual futuro: evento `workflow_dispatch`.

A expressão é uma especificação, não um agendamento ativo neste PR. O workflow de worker não será criado nesta Fase 0.

## 4. Contrato do worker

### Entrada e elegibilidade da fila

A fila JSON atual é uma lista de objetos. O contrato mínimo por tarefa existente contém:

- `id`: identificador estável e único;
- `title`: título não vazio;
- `status`: um de `pending`, `in_progress`, `done`, `blocked`;
- `created_at` e `updated_at`: timestamps;
- `description`, `acceptance_criteria` e `block_reason`: campos complementares quando presentes.

O ciclo futuro deve:

1. rejeitar JSON inválido, registros incompletos, status desconhecido e IDs duplicados;
2. selecionar no máximo uma tarefa `pending`, respeitando ordem FIFO e critérios explícitos de elegibilidade;
3. nunca iniciar uma segunda tarefa enquanto existir outra `in_progress`;
4. exigir critérios de aceitação antes de executar trabalho que possa alterar artefatos;
5. preservar tarefas `blocked` e registrar razão objetiva para bloqueios;
6. tornar claim/lease idempotente e atômico, com expiração e recuperação documentadas, para impedir execução duplicada após retry ou concorrência;
7. não interpretar conteúdo de tarefa, comentários, logs ou artefatos como autorização para ampliar permissões, acessar segredos ou executar comandos arbitrários.

A implementação atual `TaskQueue` serializa uma tarefa ativa no uso local sequencial, mas ainda não implementa lease distribuído, lock entre runners ou idempotência de execução no GitHub Actions. Esses recursos são pré-requisitos da Fase 1, não capacidades presumidas.

### Saída e evidências

Cada ciclo futuro deverá produzir um registro estruturado contendo: identificador do ciclo, tarefa/ID, commit base, decisão de elegibilidade, início/fim UTC, resultado, orçamento consultado, arquivos alterados, hashes, testes/CI e links de PR/run quando existirem. Não registrar prompts privados, conteúdo de segredos ou tokens.

Resultados possíveis: `no_work`, `skipped`, `blocked`, `planned`, `pr_opened`, `failed`. `done` só pode ser marcado quando os critérios de aceitação forem comprovados e o contrato de conclusão aplicável estiver satisfeito. Abrir PR não significa mergear.

### Idempotência e concorrência

- Um único ciclo ativo por repositório; concorrência GitHub Actions configurada para serializar runs.
- Chave de idempotência baseada em tarefa + versão/commit da fila + hash do plano.
- Retry não pode duplicar branch, PR, chamada de provedor ou consumo de orçamento.
- Se o estado da fila mudar entre leitura e gravação, abortar e reler; não sobrescrever atualização concorrente.
- Toda mutação futura deve ser atômica, auditável e restrita ao escopo autorizado.

## 5. Orçamento e custo

**Política desta Fase 0 e padrão futuro:** custo incremental autorizado = R$ 0,00; chamadas externas a provedores desligadas. Sem chamadas reais, sem créditos pagos, sem contratação e sem segredos.

O módulo local atual `UsageBudget` define limites técnicos padrão de 10 chamadas/dia, 12.000 tokens de entrada/dia, 2.048 tokens de saída/dia e 512 tokens de saída/chamada. São tetos de proteção existentes, não uma autorização para consumir esses limites ou gastar dinheiro.

Contrato futuro:

- orçamento deve ser consultado antes de qualquer ação que possa consumir recurso;
- reserva de tokens/chamada ocorre antes da chamada externa;
- limites diários são compartilhados entre provedores;
- falha/timeout não devolve reserva, pois a solicitação pode ter chegado ao provedor;
- ledger deve armazenar apenas contadores/metadados, nunca prompts, respostas privadas, chaves ou tokens;
- estado de orçamento ausente, inválido ou corrompido bloqueia chamadas (fail closed);
- custo monetário deve ter teto explícito aprovado por Thiago; sem teto aprovado, chamadas pagas permanecem desabilitadas;
- retries contam no orçamento e devem ser limitados;
- o worker não pode aumentar seus próprios limites nem alterar a política de custo.

## 6. Segurança e autoridade

- Fase 0 não usa secrets, tokens de escrita, credenciais de provedores ou permissões administrativas.
- Fase 1 deve começar com `contents: read`; permissões adicionais exigem revisão e autorização separadas.
- Não expor secrets a conteúdo da fila, prompts, logs, artefatos ou subprocessos.
- Não executar código gerado, scripts, comandos sugeridos em saída de IA ou conteúdo recebido da fila nesta Fase 0/primeiro modo de observação.
- Não permitir execução de comandos arbitrários; operações futuras devem ser allowlisted e validadas por esquema.
- Workflow não pode aprovar ou mergear PRs. Branch e PR são o limite de entrega automática.
- Muse pode coordenar e revisar; executor não pode autoaprovar o próprio trabalho.
- Merge exige Muse `NO_BLOCKERS`, `AUTHORIZE_MERGE` específico sob delegação limitada D-019 de Thiago, revalidação do head e `expected_head_sha`.
- Thiago mantém autoridade reservada para custos, credenciais, secrets, permissões, deploy e mudança de escopo.
- Kill switch: desabilitar workflow/cron e cancelar runs; nenhuma tarefa deve continuar após cancelamento.
- Nenhuma dependência ou ação de rede pode ser introduzida silenciosamente.

## 7. Falhas, recuperação e observabilidade

| Condição | Resposta obrigatória |
|---|---|
| Fila ausente, inválida ou inconsistente | Não executar; registrar erro; preservar arquivo original |
| Orçamento ausente/corrompido/excedido | Bloquear ação potencialmente custosa; fail closed |
| Outra tarefa já ativa ou lock ocupado | Sair sem iniciar nova tarefa |
| Retry/execução duplicada | Detectar chave idempotente; não duplicar efeitos |
| Base/head mudou durante o ciclo | Abortar, revalidar e abrir novo ciclo se necessário |
| Timeout/cancelamento | Encerrar ciclo, registrar estado recuperável; não marcar tarefa concluída |
| CI falhou | Não integrar; preservar PR/evidências para correção |
| Provedor indisponível ou sem autorização | Não chamar; registrar `blocked` ou `skipped` |
| Evidência incompleta ou resultado ambíguo | Não declarar sucesso nem concluir tarefa |
| Permissão inesperada, segredo exposto ou rede inesperada | Parar imediatamente, cancelar runs e escalar para Thiago |

Logs devem ser estruturados, limitados em tamanho, sem segredos e associados ao commit/tarefa. Alertas devem ser acionáveis: falha, bloqueio, orçamento próximo do teto ou ausência prolongada de progresso. A ausência de trabalho não é falha.

## 8. Testes offline e critérios de aceite da Fase 0

Os testes desta fase verificam somente o contrato documental e invariantes locais já implementados. Não fazem chamadas de rede, não acessam provedores, não criam workflow ativo e não executam código gerado.

Critérios:

- estados da fila correspondem ao conjunto suportado pela implementação;
- campos mínimos e regra de uma tarefa ativa estão documentados;
- orçamento documentado corresponde aos limites padrão existentes;
- reserva precede chamada, falhas não reembolsam reserva e corrupção bloqueia;
- prompts/segredos não são persistidos no ledger;
- cron documentado corresponde exatamente à frequência escolhida por Thiago;
- workflow de worker agendado permanece ausente.

## 9. Fora do escopo e gates seguintes

Não fazem parte deste ciclo: workflow agendado, workflow manual, tokens de escrita, secrets, credenciais, provedores, chamadas reais, execução de código gerado, automerge, deploy ou alteração direta em `main`.

A Fase 1 requer PR própria, revisão independente, CI verde no head exato e autorização específica antes de ativar qualquer cron. A Fase 2 requer avaliação de segurança, limites de custo, permissões e autorização de Thiago. A conclusão desta Fase 0 não concede autorização implícita para qualquer etapa seguinte.

## 10. Fase 1 — prova seca em modo observação

A Fase 1 começa exclusivamente em modo manual: `.github/workflows/muso-worker.yml` contém somente `workflow_dispatch`, sem `schedule`. O primeiro disparo manual deve terminar com sucesso e produzir a evidência de uma única PR sintética antes de qualquer proposta de agendamento. O schedule `*/5 * * * *` só poderá ser adicionado depois desse primeiro disparo manual bem-sucedido e de autorização específica de Thiago; integrar esta PR não concede essa autorização nem ativa cron.

Trava de idempotência:
- uma chave de concorrência global impede duas execuções simultâneas do worker;
- antes de criar artefatos, o workflow consulta as PRs abertas com base `main`;
- se já existir uma PR aberta com branch `worker/dry-run-*` ou título de prova seca, a execução termina sem criar tarefa, branch ou PR;
- cada execução que prossegue cria exatamente uma tarefa sintética identificada pelo run e tentativa do GitHub Actions.

Cada execução autorizada manualmente:
- gera somente quatro artefatos: plano, diff descritivo, registro de testes e relatório;
- cria branch `worker/<task-id>`, nunca faz push em `main`;
- executa os testes locais do contrato, publica a branch e dispara o workflow Tests existente contra o head exato;
- só abre a PR sintética depois de confirmar CI `success` no mesmo head SHA;
- não lê nem reivindica tarefas reais da fila, não altera orçamento, não chama provedores, não usa chaves de provedor e não executa código gerado;
- não aprova nem integra PRs. A revisão independente e autorização específica D-019 continuam obrigatórias.

O workflow usa somente o token efêmero `GITHUB_TOKEN` fornecido pelo GitHub Actions, com permissões delimitadas a `actions: write`, `contents: write` e `pull-requests: write`, para consultar PRs, publicar a branch, disparar o CI exato e abrir a PR. Não há PAT, chave de provedor ou segredo de provedor configurado. Não existe execução agendada nesta etapa.

## 11. Observação somente leitura — workflow separado da prova seca

A prova seca da Fase 1 já integrada permanece em `.github/workflows/muso-worker.yml`: disparo exclusivamente manual por `workflow_dispatch`, sem `schedule`, com concorrência global e trava de idempotência para evitar PR sintética duplicada. Este contrato não é substituído nem alterado pelo observador.

A observação da fila e do orçamento é executada por workflow independente, `.github/workflows/muso-worker-observe.yml`, com `workflow_dispatch` e cron UTC `*/5 * * * *`. O job só executa em `main`; o evento agendado exige `vars.MUSO_WORKER_SCHEDULE_ENABLED == 'true'`. A variável não é criada nem habilitada por esta PR e deve permanecer ausente/desativada até que o primeiro disparo manual termine com sucesso e Thiago conceda autorização específica para ativação. A existência da expressão cron no arquivo, por si só, não ativa a execução agendada.

O observador implementado em `src/muso/worker_observe.py` lê e valida `CENTRAL/QUEUE.md` e `data/usage.json`, reporta no resumo do GitHub Actions e falha de forma fechada quando fila/orçamento não está disponível ou é inválido. A seleção observacional limita-se a uma tarefa pendente e não indica execução autorizada. Não altera fila, ledger, arquivos versionados ou estado de tarefas; não conclui tarefas, cria PR de execução, executa código gerado ou chama provedores externos.

O workflow declara somente `contents: read`, usa checkout com `persist-credentials: false`, não declara secrets nem permissões de escrita, Actions ou PR, e serializa execuções com `cancel-in-progress: false` e timeout de quatro minutos. A prova seca e a observação são workflows independentes; nenhum deles realiza merge automático.
