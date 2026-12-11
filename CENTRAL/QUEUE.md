# Fila oficial — Agente Muso

Esta é a única fila operacional oficial do projeto. Uma tarefa pode ser iniciada em ciclo manual indicado por Thiago ou por automação externa explicitamente configurada/autorizada por ele. A automação externa seleciona a primeira tarefa pendente e desbloqueada, dentro do escopo já autorizado; não libera ações reservadas a Thiago. Se não houver tarefa desbloqueada ou se o próximo passo exigir aprovação específica, parar e solicitar a decisão. Uma tarefa por ciclo.

`data/queue.json` é estado local auxiliar do CLI; não alimenta nem substitui esta fila oficial e não autoriza trabalho. `muso complete` altera apenas a fila JSON local e não comprova conclusão oficial. `muso central --json` pode exibir metadados dessa fila separadamente em `local_queue`; o campo `queue` continua representando exclusivamente esta fila Markdown oficial.

Estados:
- `[ ]` pendente
- `[~]` PR aberto/em validação; incluir o número do PR
- `[x]` concluída somente após integração autorizada conforme D-019, CI verde no commit de merge e evidência registrada em MEMORY.md
- `[!]` bloqueada; explicar o motivo


## Fundação da central

- [x] Criar o repositório e estabelecer este documento como fila oficial.
- [x] Definir regras de autonomia, aprovações e segurança.
- [x] Criar núcleo Python determinístico para cadastrar, listar, selecionar e concluir tarefas. (evidência: `src/muso/queue.py`, commit `38f7047`; sete testes passaram)
- [x] Criar testes automatizados para o núcleo de tarefas. (evidência: `tests/test_queue.py`, commit `a9e81e1`; GitHub Actions run `47928021122` concluído com sucesso)
- [x] Criar interface de terminal simples: status, listar, adicionar, iniciar, bloquear e concluir tarefa. (evidência: src/muso/cli.py, commit 39a86bd; nove testes no CI)
- [x] Fazer o primeiro ciclo completo sem API externa. (evidência: CLI add → next → complete → status/list, executado localmente sem chave ou API)

## Inteligência e integração

- [x] Definir interface abstrata para provedores de IA, sem acoplar o núcleo a um fornecedor. (evidência: `src/muso/providers/base.py` e `tests/test_providers.py`; CI run 47928599417 success; 13 testes no total)
- [x] Pesquisar e documentar opções gratuitas, limites e privacidade antes de implementar. (evidência: `CENTRAL/PROVIDERS.md`, fontes oficiais consultadas em 2026-12-07)
- [x] Implementar adaptador Groq com chamadas reais desativadas por padrão, transporte simulado e sem dependências adicionais. (evidência: `src/muso/providers/groq.py`; `tests/test_groq_provider.py`; CI run 47930581432 success)
- [x] Adicionar comando `muso ask` com seleção explícita do Groq e limite local de saída. (evidência: `src/muso/cli.py`; `tests/test_cli_groq.py`)
- [x] [TASK-20261210-005] Registrar evidência do modelo e smoke test sintético de produção da integração Groq da Eloísa — PR #15 integrada por squash no commit `7507d8a5b9c83fa5f3c9884e8f5676f1a7e99f6c`; head `5d1a26806656008fd32b752320fb86bd153cd3b7`; Tests #165 / run `48684244069` success no head; revisão independente Muse PONTE-MUSE-20261210-025 sem bloqueadores; autorização específica PONTE-MUSE-20261211-028 (Gmail `1a2647aa3f185803`); CI pós-merge Tests #166 / run `48758628354` success no commit de merge. O teste local do Muso permanece pendente e é bloqueio diagnóstico separado.
- [x] [TASK-20261211-004] Corrigir HTTP 403 do adaptador Groq por User-Agent explícito — PR #21 integrada por squash no commit `bff5f41d6d762418541482d844cc034c520fe041`; head `5b0323da92c5824a022c280e158916bf7981bee3`; Tests #176 / run `48809176170` success no head; CI pós-merge Tests #177 / run `48818416945` success no commit de merge. Reteste local no Windows relatado por Thiago/Muse: `CONEXAO_GROQ_OK`, HTTP 200, 106 tokens de entrada e 58 de saída; relato externo a esta sessão, não reproduzido aqui. Billing/cota não foi consultado; não declarar custo zero. Nenhuma chave foi solicitada ou registrada.
- [x] Melhorar diagnóstico dos erros HTTP 401/403 sem expor credenciais. (evidência: testes simulados; Actions run 47932398832 success)
- [x] Integrar Gemini como segundo adaptador opt-in, sem dependências adicionais, com seleção explícita no CLI e sem fallback automático. (evidência: `src/muso/providers/gemini.py`, `tests/test_gemini_provider.py`, `tests/test_cli_gemini.py`; commit `ab5632c`; Actions run 47936703738 success, 35 testes)
- [x] Validar uma chamada real sintética de até 64 tokens pelo Gemini no Termux. (evidência fornecida pelo fundador em 2026-12-07: comando `PYTHONPATH=src python -m muso ask --provider gemini "Responda apenas: conexão Gemini confirmada." --max-output-tokens 64`; resposta observada: `Conexão Gemini confirmada.`; chave nunca compartilhada.)
- [x] Criar formato de planejamento JSON com validação estrita e gravação opcional na fila. (evidência: `src/muso/planning.py`, `tests/test_planning.py`, `tests/test_cli_plan.py`; commits `4bd30d7` e correção `8c3b616`; Actions run `47939275782` success, 45 testes.)
- [x] Adicionar orçamento local de tokens/execuções com bloqueio antes da rede. (evidência: `src/muso/budget.py`, integração do CLI e testes de orçamento; commits `5b5e62e`, `f5824a0`; Actions run `47940688677` success, 57 testes.)
- [x] Adicionar prévia offline de orçamento aos comandos ask/plan, sem provedor, rede, reserva, escrita no ledger ou enqueue. (evidência: PR #3, merge `eb769a7`; Tests #69, run `47954572525`, success; 73 testes.)
- [x] Alertar no comando budget quando chamadas, tokens de entrada ou tokens de saída atingirem 80% do teto diário. (evidência: `src/muso/cli.py`, testes em `tests/test_cli_budget.py`; PR #4, merge `3f9d4d1`; Tests #76, run `47955616704`, success; 81 testes.)
- [x] Implementar colaboração sequencial explícita entre dois provedores diferentes. (evidência: comando `muso collab` em `src/muso/cli.py`, testes `tests/test_cli_collab.py`; commit `7e41c4c`; Actions run `47941746677` success, 61 testes. O fluxo exige seleção de provedor primário e revisor, usa o orçamento antes de cada chamada, não faz fallback ou retries e preserva a primeira análise se a revisão não puder ocorrer.)
- [x] [TASK-20261211-005] Validar colaboração Groq + Gemini com dado sintético — PR #24 integrada por squash no commit `3642090d88c41b98619c6d2f3504353125faf0ae`; head `5a59bce239d5f68671c5ee96dacfb4577961b3de`, base `7601442f101593b92c93fd3d13043aafbcf971cb`; Tests #197 / run `48836016784` success no head exato e Tests #198 / run `48836214989` success pós-merge na main. Relatório local sanitizado `collab-20261211T172133Z-3c6f45837c05`, recebido do Muse/Windows e não reproduzido nesta sessão: Groq `openai/gpt-oss-20b` 148 entrada/213 saída; Gemini `gemini-3.1-flash-lite` 127 entrada/252 saída; ambos `COLAB_OK`. Execução única autorizada por Thiago às 13:19 -03 com dado sintético e teto temporário 4096 somente naquela execução; sem `--save-content`, dados privados ou compartilhamento de chaves. Gemini observado em Free Tier/sem pré-pagamento configurado; billing não auditado, portanto custo zero não comprovado. Nenhuma chamada adicional nesta sessão.
- [x] [TASK-20261210-006] Persistir relatórios locais da colaboração multiagente, com metadados por etapa e sem prompts por padrão — PR #16 integrada por squash no commit `0852e69a8c644f003b356f2a51b6fb5d4b36c42b`; Tests #156 / run `48679313371` passou no head `2516c6e6bb268d53494aa058afe381759a8bab2a` e Tests #157 / run `48681503799` passou no commit de merge. Revisão independente do Muse PONTE-MUSE-20261210-018: NO_BLOCKERS. `muso collab-report --id ID` é consulta local somente leitura. Limitações não bloqueadoras: sem limite global/expurgo automático de relatórios e possível estado `in_progress` se o registro de uso falhar após uma resposta; avaliar gestão explícita de retenção em tarefa futura.

## Segurança e evolução

- [x] Corrigir o encaminhamento de `--system` em `muso ask` — PR #10 integrado em `d45d3d31c95f1e2622e282e4f22d5d917ab33543`; `ask` usa `args.system`, com regressões para prompt personalizado, `--dry-run` e prompt vazio. Tests #116 / run `47966283087` passou no head do PR; Tests #123 / run `48656840971` passou no commit de merge.

- [x] Artefato de código inerte e recusa local de execução — PR #8 integrado em `b6f2d3917e577f1e49f7c8a6e3ebfd7404021d40`; Tests #118 / run `47969013276` passou no head e Tests #120 / run `48655892244` passou no commit de merge. `GeneratedCodeArtifact` armazena texto e `CodeExecutionGate.execute()` recusa a própria chamada; o gate não é uma barreira global nem está ligado a `ask`/`plan`/`collab`. Nenhum executor foi adicionado. PR #6 foi fechado sem merge.
- [x] [TASK-20261210-002] Elaborar a proposta documental de isolamento para testes de código gerado — PR #12 integrado em `39c9ab5528804e8dbc0008db1f83a6c3cd8684f2`; Tests #129 / run `48658405197` passou no head e Tests #130 / run `48668805739` passou no commit de merge. A entrega é somente o desenho; nenhum executor/sandbox foi implementado e qualquer execução continua exigindo aprovação específica.
- [x] [TASK-20261211-002] Criar revisão de diff e aprovação explícita antes de mudanças no próprio agente — PR #20 integrada por squash no commit `454f6c6af6aa177ffd799a7108e6f70e9cafc509`; head `f804df75fabd02fc5294b66959a76d9c7bb70371`, base `bff5f41d6d762418541482d844cc034c520fe041`; Tests #184 / run `48820738608` success no head. Revisão independente Muse `NO_BLOCKERS` e `AUTHORIZE_MERGE` específico, sob delegação limitada registrada por Thiago em 2026-12-11 13:01 -03; squash autorizado e executado para o head/base/método exatos. CI pós-merge Tests #185 / run `48821040571` success no commit de merge. Gate SHA-bound e critérios de revisão permanecem em `CENTRAL/CHANGE_REVIEW_GATE.md`; nenhuma autorização genérica para futuras PRs.
- [x] Governança do P4: PR #8 integrado após autorização, revisão documental e CI verde no head; Tests #120 confirmou o commit de merge. PR #6 encerrado sem merge após a substituição pelo #8. Nenhum outbox ou executor foi implementado.
- [x] Registrar memória útil, curta, datada e ligada a evidências. (evidência: `CENTRAL/MEMORY.md`, registros M-20261207-001, M-20261208-001 e M-20261208-002; `tests/test_memory.py`; PR #4, merge `3f9d4d1`; Tests #76, run `47955616704`, success; 81 testes.)
- [x] Criar relatório de execução e histórico por tarefa. (evidência: PR #5, head `b8e0bd0`; squash merge `bf8ba22`; Tests #95 run `47959092384` success, 107 testes; Tests #96 pós-merge run `47959274928` success, 107 testes; comandos `muso report --task ID` e `--summary`, somente leitura.)

## Critérios para marcar uma tarefa como concluída

1. O diff recebeu revisão independente sem bloqueadores no head exato e, quando aplicável, `AUTHORIZE_MERGE` específico do Muse conforme D-019; ações fora da delegação continuam exigindo Thiago.
2. O PR foi integrado pelo fluxo autorizado de D-019; commits apenas em branch ou PR aberto continuam em validação (`[~]`).
3. O workflow `Tests` passou no commit de merge que está na `main`; registrar SHA do commit de merge, número da run e resultado em `CENTRAL/MEMORY.md`.
4. A evidência identifica os arquivos/testes relevantes e não reutiliza CI de um head anterior.
5. Não houve gasto nem ampliação de permissões não autorizada.

Esta regra é prospectiva. Itens `[x]` históricos preservam o status e as evidências aceitos na época; não os reclassificar retroativamente sem auditoria específica. A exclusividade histórica de merge humano em D-015 foi substituída pela delegação limitada e revogável de D-019; a exigência de PR e a proibição de push direto em `main` permanecem.

Não apagar itens concluídos. Registrar novas tarefas no final.


## Comunicação e coordenação

- [x] [TASK-20261210-001] Estabelecer protocolo da Central de Comunicação IA — PR #12 integrado em `39c9ab5528804e8dbc0008db1f83a6c3cd8684f2`; Tests #129 / run `48658405197` passou no head e Tests #130 / run `48668805739` passou no commit de merge. Revisão independente do Muse PONTE-MUSE-20261210-002: sem bloqueadores. `CENTRAL/COMMUNICATION_PROTOCOL.md` define Gmail assíncrono, Issue #2 como painel, Issue #7 para Grok e `CENTRAL/QUEUE.md` como fila única; não há canal universal em tempo real.
- [x] [TASK-20261210-003] Avaliar o e-mail sobre Grok Build / Cursor — pesquisa documental concluída. Cloud Agents não estão incluídos em Free/Plus e usam usage por modelo; GitHub connect exige admin do Grok Build e admin da organização. O Cursor GitHub App solicita acesso ao repo para clonar/criar branches, PRs (criar/comentar), Issues, checks/statuses, Actions/workflows e leitura de regras administrativas; não há modo read-only isolado documentado. Bugbot é usage-billed, sem cota gratuita garantida na documentação consultada. Decisão: não conectar no padrão R$ 0,00 nem conceder permissões administrativas. Fontes oficiais: https://docs.grok.com/build/agents-window/cloud-agent; https://docs.grok.com/build/agents-window/integrations/github; https://docs.grok.com/build/agents-window/cloud-agent/security-network; https://docs.grok.com/build/agents-window/bugbot; https://grok.com/help/security-and-privacy/privacy. E-mail: Gmail `1a260412b694f86e`.


## Command Center — primeiro incremento

- [x] [TASK-20261211-003] Implementar primeiro incremento do Command Center (`muso central`) — PR #25 integrada por squash no commit `49c73b8eab3484c83f09684dc40e0cb40a862457`; head `0909b4a7c9963a1f159b8bfe6a6efaf08de95f1d`, base `3642090d88c41b98619c6d2f3504353125faf0ae`; revisão Muse `NO_BLOCKERS` e `AUTHORIZE_MERGE` específico do Muse sob delegação limitada D-019 de Thiago; Tests #200 / run `48836942411` success no head e Tests #201 / run `48837218743` success pós-merge na main. Diff: 4 arquivos, +219/-0; `src/muso/central.py`, integração em `src/muso/cli.py`, 5 testes offline em `tests/test_central.py` e este registro. Comando local somente leitura, `--root` configurável, sem rede/provedores/escrita/execução/despacho.


## Command Center — segundo incremento

- [x] [TASK-20261211-006] Estender `muso central` para exibir orçamento local diário e metadados do último relatório persistido de colaboração — PR #27 integrada por squash no commit `6439d5de2b2c9256780875c121d750b59b78b6f9`; head `95e7634ed74cb1749a8d33bd604004a123e9f116`, base `57da82076bc0a6a94b14e1a16993b92c8ab893bc`; revisão independente Muse `NO_BLOCKERS` e `AUTHORIZE_MERGE` específico do Muse sob delegação limitada D-019 de Thiago; Tests #206 / run `48839342825` success no head e Tests #207 / run `48839596744` success pós-merge no commit de merge. Diff: 5 arquivos, +221/-6; 2 testes offline novos cobrindo orçamento/relatório presentes e ausentes, ausência de conteúdo e preservação dos arquivos. Implementação somente leitura, reutiliza `UsageBudget.snapshot()` e `load_collaboration_report()`, sem rede/provedores/escrita/execução/despacho.

## Command Center — saída JSON

- [x] [TASK-20261211-007] Adicionar `muso central --json` com o mesmo resumo do painel texto em JSON estável (`schema_version`, `queue.counts/next/blocked`, `last_memory`, `budget`, `last_collaboration`), somente leitura e sem conteúdo/prompt; saída textual padrão preservada. PR #29 integrada por squash no commit `7efc319e3dba4e24fc897406a0913f6660ffa2cd`; head `44652addd0379a45277836bed47e2cfecfc7c46b`, base `ccbb0776e73168e1e28c7c870efaf4a75a163dc9`; diff 4 arquivos, +312/-2. Revisão independente Muse `NO_BLOCKERS`; `AUTHORIZE_MERGE` específico do Muse sob delegação limitada D-019 de Thiago para PR #29/head/base/método squash; merge executado com `expected_head_sha` e GitHub confirmou `merged=true`. Tests #213 / run `48841124038` success no head exato; Tests #214 / run `48841365427` push/success pós-merge no SHA de merge. Testes offline cobrem JSON válido/schema, registros presentes/ausentes, ausência de conteúdo, leitura sem mutações e compatibilidade textual. Sem rede/provedores, escrita em runtime, execução ou despacho.

## Atualização do estado operacional

- [x] [TASK-20261211-009] Atualizar o estado operacional do Command Center para 11/12/2026 — PR #31 integrada por squash no commit `d217b2ae5319f7cc4bd5b8694c81f7f97fb1d6f9`; head `2b00194cc53f239789dd5415c645a586613e79f7`; base `f234a4cdf7a98876571ec7d88db06035e32a56bf`; diff 4 arquivos, +41/-21. Revisão Muse `NO_BLOCKERS`; `AUTHORIZE_MERGE` específico do Muse sob delegação limitada D-019 de Thiago; Tests #223 / run 48842836993 success no head exato e Tests #224 / run 48843050917 push/success pós-merge no commit de merge. Fechamento documental desta tarefa registrado em PR separada.

## Fluxo ponta a ponta offline

- [x] [TASK-20261211-010] Validar ponta a ponta o fluxo sintético `plan --enqueue` → `central --json` → colaboração com provedores falsos → relatório persistido → `central --json` — PR #33 integrada por squash no commit `69cba8c29b79035801f9e6d4d292a5e3706d4a1f`; head `670e44468996783826eca261119445f787431cae`; base `494cb360dc5a41ca5bae2770b510bbd00a890b83`; diff 5 arquivos, +208/-1. `AUTHORIZE_MERGE` específico do Muse sob delegação limitada D-019 de Thiago para PR #33/head/base/método squash; revisão Muse `NO_BLOCKERS`; revalidação imediata confirmou PR aberta, mergeable, base atualizada e Tests #234 / run `48844500558` success no head exato. GitHub confirmou `merged=true`; CI pós-merge Tests #235 / run `48844847740` push/success no commit de merge. Teste E2E offline com provedores falsos; `local_queue` separado da fila oficial; sem rede/chaves/conteúdo/executor/sandbox/despacho. Fechamento documental em PR separada, sem merge.


## Command Center — fila local no painel texto

- [x] [TASK-20261211-011] Exibir no painel texto do `muso central` a fila local JSON do CLI, separada da fila oficial `CENTRAL/QUEUE.md` — concluída pela PR #35 integrada por squash; implementação reutiliza `_local_queue_json()`, mostra contagens e próxima tarefa e trata arquivo ausente sem erro. Somente leitura, sem rede/escrita/execução/despacho; JSON inalterado. Testes offline cobrem fila presente/ausente e compatibilidade JSON. Base `f0029a1984ec8c348cfeee2be7fd47fdf28f83b8`; head `4daefe18a9e04d7a9c934417300c3d0b89ab9f34`; diff final 5 arquivos, +138/-0; revisão Muse `NO_BLOCKERS`; `AUTHORIZE_MERGE` específico do Muse sob delegação limitada D-019 de Thiago para PR #35/head/base/método squash; Thiago aprovou o ciclo, não emitiu pessoalmente a autorização de merge; Tests #241 / run `48846941667` success no head exato, 148 testes; squash merge `d1fe26af55f840d5b5d1fdde447e6bcc2c0b6a94`; CI pós-merge Tests #242 / run `48847262864` push/success no commit de merge. Fechamento documental em PR separada; não integrar sem novo `AUTHORIZE_MERGE` específico de Thiago.


## Command Center — saída HTML estática

- [x] [TASK-20261211-012] Adicionar muso central --html: HTML estático autocontido com CSS inline, sem JavaScript, rede ou recursos externos; apresenta fila oficial e fila local separadamente, última memória, orçamento e metadados da última colaboração sem prompts/conteúdo. Somente leitura; saídas textual e JSON preservadas. Testes offline cobrem estrutura HTML básica, escape de conteúdo originado em arquivos/fila local e ausência de registros. PR #37 integrada por squash após revisão Muse NO_BLOCKERS e AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago; Thiago autorizou explicitamente PR #37/head/base/método squash. Head e0e0172c3384eeb0bdf75c3d50676da4d66b1de0; base 4def23dd547e8d51eb50d9a5b916ab40bb3e196f; diff 4 arquivos, +255/-3; Tests #252 / run 48851573677 success no head exato, 151 testes; squash merge 133a829e6d8e0f0c22b385b408ab5baf361b61f4; CI pós-merge Tests #253 / run 48851919618 push/success no commit de merge.

<!-- D-019 attribution guard: entries appended after this marker must use canonical merge attribution. -->

- [x] [TASK-20261211-013] Implementar trava offline de atribuição D-019 para registros e fechamentos novos em MEMORY.md, QUEUE.md e LOG.md; exigir frase canônica, preservar integralmente histórico anterior aos marcadores e cobrir atribuição correta, direta e histórico antigo em testes. Sem rede, chaves, provedores ou execução. Concluída pela PR #39, integrada por squash; AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago. Head `d22fd750a90345b14c79bdaa146754ef0a0cd3f2`; base `db368c1132822f3383855b115f17245bbbd2e03c`; diff 5 arquivos, +137/-1; Tests #259 / run `48853665189` success no head exato (155 testes); merge SHA `8686b9dd261efadf48030730d201ddf1608ba445`; Tests #260 / run `48854043565` push/success pós-merge no commit de merge.


## Atualização da operação — 11/12/2026

- [x] [TASK-20261211-014] Atualizar `CENTRAL/COMMAND_CENTER.md` para refletir a operação atual sem Grok (somente histórico), painel `muso central` texto/JSON/HTML e trava de atribuição D-019. Concluída pela PR #41 integrada por squash após revisão Muse `NO_BLOCKERS` e AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago. PR #41: head `96d7e83f168977c4f09b3db0e0351c5caa926db5`, base `1feb48755caefca80f71b16473c00c38b21e0145`, diff 2 arquivos, +18/-5; Tests #263 / run `48855545238` success no head exato (155 testes); merge SHA `2fb9eb0c85eb87ddc31baf3f0cd20deb92d3a5e2`; Tests #264 / run `48855738729` push/success pós-merge no commit de merge (155 testes). Atribuição correta: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”. Sem chamadas reais a provedores, segredos, gastos, deploy ou execução de código.
\n- [~] [TASK-20261211-015] [PR #43] Adicionar gravação opcional do painel HTML com `muso central --html --output CAMINHO`; manter stdout atual sem `--output`, criar diretório pai e tratar erro de escrita. Escopo offline, sem JavaScript, rede, execução ou despacho. Execução aprovada por Thiago em 2026-12-11 16:15 -03; atribuição de merge: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”.\n