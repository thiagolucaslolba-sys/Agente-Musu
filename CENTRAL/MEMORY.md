# Memória operacional — Agente Muso

Este arquivo é um índice curto e versionado de ciclos e tarefas concluídos ou bloqueados. O diário narrativo e explicações longas continuam em CENTRAL/LOG.md.

## Formato de cada registro

Cada registro usa oito campos: Data (UTC), Ciclo/Tarefa, Objetivo, Decisão, Status, Evidências, Bloqueios e Próximo passo. Cada campo deve ocupar uma única linha; não usar quebras de linha dentro de valores. Manter aproximadamente dez linhas por registro. Registrar um item por ciclo/tarefa concluída ou bloqueada; atualizar o registro existente quando o mesmo ciclo mudar de status, sem duplicá-lo.

Não incluir prompts, respostas de modelos, chaves, tokens, credenciais, dados pessoais ou conteúdo privado. Incluir somente resumos, IDs, caminhos, commits, testes e URLs públicas do projeto. A memória é escrita durante o fechamento do ciclo; comandos ask, plan e collab não escrevem nela nem fazem chamadas adicionais.

Quando CENTRAL/MEMORY.md alcançar 200 registros ou 50 KB, arquivar registros antigos em CENTRAL/MEMORY-ARCHIVE-AAAA.md. Manter no índice principal os últimos 12 meses e todos os registros com bloqueio ativo. O arquivo arquivado permanece versionado e referenciado pelo índice.

## M-20261207-001 — CICLO 001: diagnóstico e orçamento verificados
- Data (UTC): 2026-12-07
- Ciclo/Tarefa: CICLO 001 / auditoria inicial do Agente Muso
- Objetivo: Verificar CI, orçamento local, fila e gargalos de execução
- Decisão: Corrigir a fixture do orçamento, manter provedores opt-in e priorizar dry-run antes de ampliar autonomia
- Status: concluído
- Evidências: head 42bef97; Tests #66, run 47945661238, success; clone limpo com 63/63 testes; falha c2bcce8 reproduzida e corrigida em e9078fe; orçamento em src/muso/budget.py
- Bloqueios: Groq HTTP 403 na geração; consulta direta da execução #65 limitada pela API do GitHub naquele ciclo
- Próximo passo: Implementar e validar a prévia de orçamento sem rede em ask/plan

## M-20261208-001 — CICLO P1: prévia offline do orçamento
- Data (UTC): 2026-12-08
- Ciclo/Tarefa: P1 / Segurança e evolução — dry-run para ask e plan
- Objetivo: Permitir validar limites sem inicializar provedores, chamar rede ou alterar o ledger
- Decisão: Expor UsageBudget.preview() e retornar antes do provedor, da reserva, da geração e do enqueue; exceder o teto por chamada aparece como bloqueio na prévia
- Status: concluído
- Evidências: PR #3; branch feat/cli-dry-run-budget; head b156ecc; merge commit eb769a7; Tests #69, run 47954572525, success; 73 testes aprovados no log
- Bloqueios: Groq HTTP 403 permanece sem resolução; nenhuma chamada real de provedor foi feita neste ciclo
- Próximo passo: Alertar quando qualquer limite diário atingir 80% e manter a memória operacional atualizada

## M-20261208-002 — CICLO P2: aviso de orçamento e memória operacional
- Data (UTC): 2026-12-08
- Ciclo/Tarefa: P2 / aviso preventivo de orçamento e registro operacional
- Objetivo: Alertar antes do esgotamento dos tetos diários e preservar decisões/resultados como evidência consultável
- Decisão: Exibir aviso a partir de 80% de chamadas/entrada/saída; manter memória versionada em Markdown, sem escrita pelo CLI
- Status: concluído
- Evidências: PR #4; branch feat/budget-warning-memory; head final 64d002a; merge 3f9d4d1; Tests #75 run 47955492412 success no PR e Tests #76 run 47955616704 success na main; 81 testes no log; tests/test_cli_budget.py e tests/test_memory.py
- Bloqueios: parecer final independente do Muse não chegou na thread antes da integração; revisão técnica do diff e CI passaram. Groq HTTP 403 permanece como bloqueio separado para colaboração real entre provedores.
- Próximo passo: implementar relatório local/histórico por tarefa consultando MEMORY.md e a fila JSON; manter LOG.md e DECISIONS.md como referências manuais, sem reproduzir conteúdo narrativo, prompts ou respostas

## M-20261208-003 — CICLO P3: relatório local de execução por tarefa
- Data (UTC): 2026-12-08
- Ciclo/Tarefa: P3 / relatório de execução e histórico por tarefa
- Objetivo: Consultar status, decisões e evidências de tarefas pelo celular sem custo, rede ou execução de provedores
- Decisão: Adicionar `muso report --task ID` e `--summary`; validar integralmente MEMORY.md e queue.json, exigir IDs canônicos, rejeitar registros multilinha/duplicados/malformados e não ler nem reproduzir LOG.md/DECISIONS.md
- Status: concluído
- Evidências: PR #5; head final `b8e0bd0f4fb4b52c8de269de698cf2c6b760fa1e`; squash merge `bf8ba22a5faba0e9626011aa2651aa147f597abd`; Tests #95 run 47959092384 success (107 testes); Tests #96 pós-merge run 47959274928 success (107 testes); `src/muso/report.py`, `tests/test_report.py`, `tests/test_cli_report.py`
- Bloqueios: nenhum bloqueio para P3; Muse revisou o head `3585ef5` sem bloqueadores e recomendou integração; as correções finais posteriores foram revisadas tecnicamente e passaram no CI #95. Groq HTTP 403 permanece como bloqueio separado.
- Próximo passo: projetar a separação entre geração e execução de código e um ambiente de teste isolado, sem executar código gerado nesta etapa.

## M-20261208-004 — CICLO P4: barreira deny-by-default para execução de código
- Data (UTC): 2026-12-08 a 2026-12-10
- Ciclo/Tarefa: P4 / separar geração de código de execução de código
- Objetivo: manter códigos gerados como dados inertes e negar sua execução até que exista isolamento real aprovado
- Decisão: integrar apenas GeneratedCodeArtifact e CodeExecutionGate.execute(), sem executor, subprocesso, shell, rede, filesystem ou runner; o gate nega sua própria chamada, não é barreira global e não está ligado a ask/plan/collab
- Status: concluído como limite local; execução de código gerado continua desativada
- Evidências: PR #8 head 53cf6b5d591f40970bd653a9a92e2c9935927dff; Tests #118 run 47969013276 success no head; merge commit b6f2d3917e577f1e49f7c8a6e3ebfd7404021d40; Tests #120 run 48655892244 success na main; PR #6 fechado sem merge
- Bloqueios: não existe executor nem sandbox; o método não bloqueia outras rotas de execução ou subclasses
- Próximo passo: manter execução desabilitada e validar separadamente o desenho documental do sandbox no PR #12

## M-20261210-001 — Correção de --system em muso ask
- Data (UTC): 2026-12-10
- Ciclo/Tarefa: corrigir o encaminhamento do prompt de sistema em ask
- Objetivo: garantir que o parâmetro --system seja efetivamente usado pelo comando ask, sem alterar plan
- Decisão: encaminhar args.system para ask; manter PLANNER_SYSTEM_PROMPT para plan; cobrir prompt personalizado, dry-run e prompt vazio com testes usando provedor falso
- Status: concluído
- Evidências: PR #10 head 34218c4ce3defd463144c3c052722e95936525b7; Tests #116 run 47966283087 success no head; merge commit d45d3d31c95f1e2622e282e4f22d5d917ab33543; Tests #123 run 48656840971 success na main
- Bloqueios: nenhum identificado no escopo validado; nenhum provedor real foi chamado
- Próximo passo: manter a comunicação assíncrona monitorada; execução de sandbox permanece bloqueada até aprovação técnica específica


## M-20261210-002 — TASK-20261210-001: protocolo da Central de Comunicação IA
- Data (UTC): 2026-12-10
- Ciclo/Tarefa: TASK-20261210-001 / estabelecer protocolo de comunicação e handoff entre agentes
- Objetivo: reduzir cópia manual entre agentes, preservar uma única fila operacional e manter decisões e evidências rastreáveis
- Decisão: integrar protocolo documental com IDs por agente, funções distintas para QUEUE/Issues/Gmail/PRs/MEMORY, handoff assíncrono e confirmação direta de Thiago para ações reservadas
- Status: concluído como protocolo documental; não há canal universal em tempo real, webhook, push do Gmail ou agentes persistentes
- Evidências: PR #12; head 6bdfc38a4f72bc72b90bdbecb74b7f6bf9845603; Tests #129 run 48658405197 success no head; merge commit 39c9ab5528804e8dbc0008db1f83a6c3cd8684f2; Tests #130 run 48668805739 success pós-merge; revisão independente do Muse PONTE-MUSE-20261210-002 sem bloqueadores
- Bloqueios: integrações permanecem assíncronas e dependem dos conectores/canais existentes; não há A2A universal
- Próximo passo: manter a fila Markdown como única fonte operacional e implementar novas integrações somente em tarefas separadas, após avaliar privacidade e custo

## M-20261210-003 — TASK-20261210-002: desenho documental de isolamento de sandbox
- Data (UTC): 2026-12-10
- Ciclo/Tarefa: TASK-20261210-002 / projetar isolamento para testes de código gerado
- Objetivo: especificar controles mínimos para avaliação futura de código gerado sem habilitar execução nesta etapa
- Decisão: integrar somente a proposta documental em CENTRAL/SANDBOX_DESIGN.md; exigir worker descartável, sem segredos, sem rede por padrão, privilégios mínimos, limites de recursos, descarte e revisão independente antes de qualquer implementação
- Status: concluído como desenho documental; nenhum executor, worker, contêiner ou sandbox foi implementado e código gerado continua inerte
- Evidências: PR #12; head 6bdfc38a4f72bc72b90bdbecb74b7f6bf9845603; Tests #129 run 48658405197 success no head; merge commit 39c9ab5528804e8dbc0008db1f83a6c3cd8684f2; Tests #130 run 48668805739 success pós-merge; revisão independente do Muse PONTE-MUSE-20261210-002 sem bloqueadores; CENTRAL/SANDBOX_DESIGN.md
- Bloqueios: não há prova de conceito nem ambiente de execução; host, mecanismo de isolamento, runtime, limites e evidências exigem decisão e validação separadas
- Próximo passo: manter execução desabilitada; qualquer implementação requer proposta, revisão de ameaças, ambiente compatível e autorização específica de Thiago

## M-20261210-004 — TASK-20261210-003: avaliação de Grok Build / Cursor
- Data (UTC): 2026-12-10
- Ciclo/Tarefa: TASK-20261210-003 / avaliar conexão GitHub e Cloud Agents após e-mail de convite
- Objetivo: confirmar custo, requisitos de permissões, fluxo de dados e compatibilidade com o padrão R$ 0,00
- Decisão: não conectar a conta nem instalar/conceder o Cursor GitHub App; Cloud Agents não estão incluídos nos planos Free/Plus, usam o consumo do plano à taxa do modelo e exigem limite de gasto; conexão GitHub exige admin do Grok Build e da organização GitHub
- Status: avaliação documental concluída; integração não habilitada
- Evidências: e-mail Gmail 1a260412b694f86e; documentação oficial https://docs.grok.com/build/agents-window/cloud-agent (Free/Plus sem Cloud Agents, usage por modelo), https://docs.grok.com/build/agents-window/integrations/github (admin da plataforma e da organização), https://docs.grok.com/build/agents-window/cloud-agent/security (VM, rede e segredos), https://docs.grok.com/build/agents-window/cloud-agent/security-network (rede/segredos), https://docs.grok.com/build/agents-window/bugbot (uso faturável) e https://grok.com/help/security-and-privacy/privacy; pedido de revisão em Issue #7 comment 7603569855; Tests #135 run 48669540250 detectou falta de referência de run neste registro (corrigida no head seguinte).
- Bloqueios: Cloud Agents não incluídos em Free/Plus e usam usage por modelo; a conexão GitHub exige admin Grok Build + admin da organização; app pede acesso ao repo (clonar/criar branch), PRs (criar/comentar), Issues, checks/statuses, Actions/workflows e leitura de regras administrativas; documentação consultada não descreve modo read-only isolado; Bugbot é usage-billed, sem cota gratuita garantida na documentação consultada. Cloud Agents usam VM com clone, dependências, segredos configurados e rede; Privacy Mode não evita que prompts/contexto sejam enviados a provedores.
- Próximo passo: avaliar alternativa gratuita e sem privilégios administrativos; não ativar Cloud Agents sem nova decisão específica


## M-20261210-005 — TASK-20261210-005: evidência Groq do site Eloísa
- Data (UTC): 2026-12-10
- Ciclo/Tarefa: TASK-20261210-005 / verificar configuração e resposta da integração Groq do site Eloísa
- Objetivo: comparar o modelo do site com o Muso e obter evidência real sem expor segredos ou histórico de visitante
- Decisão: modelo confirmado como `openai/gpt-oss-20b`, igual ao padrão do Muso; não alterar `GROQ_MODEL`
- Status: documentação em validação na PR #15, reconstruída sobre a main ea2c2c1; revisão independente e CI do novo head serão confirmados antes de qualquer merge
- Evidências: `app/src/routes/api/chat.ts` define o modelo; `app/src/lib/bindings.server.ts` declara `GROQ_API_KEY`; secret name configurado; produção `deployed`; GET /api/chat HTTP 200 (`configured=true`); POST sintético com `consent=false` HTTP 200, resposta `CONEXAO_GROQ_OK`; PR #15; head inicial `72a1054de67e0dcdfe5515600e0631ed919d8d87`; head sincronizado anterior `b594345755b4df3bde083f41f5429b1fea615257`; Tests #162 / run 48682351251 passou somente nesse head anterior
- Bloqueios: não há acesso ao ambiente Termux nem à chave local do Muso; a chave/projeto do site não foi comparada por valor e não se presume que sejam iguais; billing/cota não foi consultado
- Próximo passo: revisar o diff do novo head e seu CI; depois, teste local sintético do CLI do Muso com a chave já configurada, sem compartilhá-la

## M-20261211-001 — TASK-20261210-006: relatórios persistidos de colaboração
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261210-006 / persistir relatórios locais de análise e revisão multiagente
- Objetivo: registrar status/metadados por etapa e permitir consulta local sem prompts privados por padrão
- Decisão: integrar JSON local versionado, checkpoints atômicos e fail-closed antes de chamadas sem checkpoint; `--save-content` é opt-in somente para saídas; `muso collab-report --id ID` é read-only
- Status: concluído; PR #16 integrada por squash após autorização direta de Thiago
- Evidências: PR #16 head `2516c6e6bb268d53494aa058afe381759a8bab2a`; Tests #156 run 48679313371 success no head; merge `0852e69a8c644f003b356f2a51b6fb5d4b36c42b`; Tests #157 run 48681503799 success pós-merge; revisão Muse PONTE-MUSE-20261210-018 sem bloqueadores
- Bloqueios: sem limite global de quantidade nem expurgo automático; falha de `_record_usage` após resposta pode deixar o último checkpoint `in_progress`; sem exclusão automática de evidências
- Próximo passo: avaliar listagem/arquivamento/remoção explícita por ID com confirmação e política de limite que bloqueie novas criações sem apagar relatórios antigos


## M-20261211-002 — TASK-20261210-005: fechamento documental da evidência Groq
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261210-005 / registrar evidência Eloísa e delimitar o HTTP 403 local do Muso
- Objetivo: preservar evidência documental do smoke test sintético e separar a integração do site do diagnóstico da chave local
- Decisão: integrar somente a PR #15 por squash após autorização específica do Muse baseada na confirmação direta de Thiago; não realizar chamadas adicionais a provedores
- Status: concluído; PR #15 integrada e CI pós-merge aprovado
- Evidências: head PR `5d1a26806656008fd32b752320fb86bd153cd3b7`; Tests #165 run 48684244069 success; Muse PONTE-MUSE-20261210-025 NO_BLOCKERS; autorização PONTE-MUSE-20261211-028 Gmail `1a2647aa3f185803`; merge `7507d8a5b9c83fa5f3c9884e8f5676f1a7e99f6c`; Tests #166 run 48758628354 push/success
- Bloqueios: HTTP 403 da geração Groq no CLI local permanece sem causa confirmada; teste local sanitizado no Termux pelo fundador continua pendente; billing/cota do smoke test da Eloísa não foi consultado
- Próximo passo: selecionar a próxima tarefa desbloqueada da QUEUE.md em ciclo separado; manter chamadas reais, credenciais e billing fora do escopo autorizado

## M-20261211-003 — TASK-20261211-004: corrigir User-Agent do adaptador Groq
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-004 / corrigir HTTP 403 por ausência de User-Agent próprio no adaptador
- Objetivo: enviar User-Agent estável e validar o cabeçalho offline, mantendo chamadas reais opt-in e desativadas por padrão
- Decisão: integrar o patch mínimo em `src/muso/providers/groq.py` e o teste simulado em `tests/test_groq_provider.py`; registrar o reteste Windows como relato de Thiago/Muse, não como execução desta sessão
- Status: concluído; PR #21 integrada por squash
- Evidências: head PR `5b0323da92c5824a022c280e158916bf7981bee3`; Tests #176 run 48809176170 success; merge `bff5f41d6d762418541482d844cc034c520fe041`; Tests #177 run 48818416945 success pós-merge; reteste Windows relatado: HTTP 200, `CONEXAO_GROQ_OK`, 106 tokens de entrada/58 de saída
- Bloqueios: nenhum no escopo do adaptador; billing/cota não foi consultado, portanto custo financeiro não confirmado; o reteste local é relato externo e não foi reproduzido nesta sessão
- Próximo passo: manter chamadas reais desativadas por padrão; colaboração multi-API continua bloqueada até confirmação do segundo provedor e autorização específica para dados sintéticos/públicos

## M-20261211-004 — TASK-20261211-002: gate de revisão de diff e aprovação SHA-bound
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-002 / estabelecer revisão independente e aprovação explícita para alterações no próprio agente
- Objetivo: exigir revisão do diff e autorização vinculada a PR, head, base e método antes de merge
- Decisão: integrar o gate documental e alinhar COMMAND_CENTER, COMMUNICATION_PROTOCOL, DECISIONS e QUEUE à delegação limitada, específica e revogável de D-019; sem push direto em main
- Status: concluído; PR #20 integrada por squash
- Evidências: head PR `f804df75fabd02fc5294b66959a76d9c7bb70371`; base `bff5f41d6d762418541482d844cc034c520fe041`; Tests #184 run 48820738608 success; revisão independente Muse `NO_BLOCKERS` + `AUTHORIZE_MERGE` específico, sob delegação registrada por Thiago em 2026-12-11 13:01 -03; merge `454f6c6af6aa177ffd799a7108e6f70e9cafc509`; Tests #185 run 48821040571 success pós-merge
- Bloqueios: nenhum no escopo da entrega documental; autorização valeu somente para PR #20/head/base/método especificados e não constitui autorização genérica para futuras integrações
- Próximo passo: aplicar o gate em mudanças futuras; revalidar head/base/diff/CI e obter autorização SHA-bound antes de qualquer merge



## M-20261211-005 — TASK-20261211-005: validação sintética Groq + Gemini
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-005 / validar colaboração sequencial real entre Groq e Gemini no Windows do fundador
- Objetivo: confirmar resposta primária e revisão independente com dados exclusivamente sintéticos, dentro da autorização direta de Thiago de 2026-12-11 13:19 -03
- Decisão: registrar somente evidência sanitizada recebida; não repetir chamadas, não persistir prompt/conteúdo, não compartilhar credenciais e não ampliar o limite temporário de 4096 além daquela execução
- Status: concluído documentalmente; PR #24 integrada por squash
- Evidências: PR #24; head `5a59bce239d5f68671c5ee96dacfb4577961b3de`; base `7601442f101593b92c93fd3d13043aafbcf971cb`; Tests #197 run 48836016784 success no head exato; squash merge `3642090d88c41b98619c6d2f3504353125faf0ae`; Tests #198 run 48836214989 push/success pós-merge; relatório local collab-20261211T172133Z-3c6f45837c05 recebido do Muse/Windows (não reproduzido nesta sessão); Groq `openai/gpt-oss-20b` 148 entrada/213 saída e Gemini `gemini-3.1-flash-lite` 127 entrada/252 saída, ambos `COLAB_OK`
- Bloqueios: Gemini Project observado como “Teste sem custo financeiro”, pré-pagamento não configurado e uso Free Tier; billing/cobrança efetiva não foi auditado, portanto custo financeiro zero não está comprovado; erro inicial HTTP 400 API_KEY_INVALID atribuído ao clipboard com texto extra, resolvido com chave limpa local sem compartilhar o segredo
- Próximo passo: manter provedores opt-in e não repetir chamadas reais sem nova autorização; billing/custo financeiro da execução reportada permanece não confirmado


## M-20261211-006 — TASK-20261211-003: primeiro incremento do Command Center
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-003 / painel local somente leitura para fila e memória
- Objetivo: consultar a fila oficial e o último registro de memória sem rede, provedores, escrita ou execução
- Decisão: adicionar `muso central --root PATH`, parser determinístico de Markdown e testes offline com fixtures temporárias
- Status: concluído; PR #25 integrada por squash
- Evidências: head PR `0909b4a7c9963a1f159b8bfe6a6efaf08de95f1d`; base `3642090d88c41b98619c6d2f3504353125faf0ae`; revisão Muse `NO_BLOCKERS` e `AUTHORIZE_MERGE` específico do Muse sob delegação limitada D-019 de Thiago; Tests #200 run 48836942411 success (139 testes); merge `49c73b8eab3484c83f09684dc40e0cb40a862457`; Tests #201 run 48837218743 success pós-merge; 4 arquivos, +219/-0
- Bloqueios: nenhum no escopo do primeiro incremento; não lê Issues/GitHub/Gmail, não despacha agentes e não altera fila; painel é estritamente local
- Próximo passo: evoluções adicionais do Command Center devem ser propostas como tarefas separadas, sem ampliar este comando silenciosamente


## M-20261211-007 — TASK-20261211-006: segundo incremento do Command Center
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-006 / orçamento diário e último relatório de colaboração no painel local
- Objetivo: consultar limites/uso do orçamento e metadados da colaboração persistida sem conteúdo, rede ou mutações
- Decisão: reutilizar `UsageBudget.snapshot()` e `load_collaboration_report()`; caminhos padrão sob `--root`, com overrides locais; ausência de registros não gera erro
- Status: concluído; PR #27 integrada por squash
- Evidências: head `95e7634ed74cb1749a8d33bd604004a123e9f116`; base `57da82076bc0a6a94b14e1a16993b92c8ab893bc`; Muse `NO_BLOCKERS`; `AUTHORIZE_MERGE` específico do Muse sob delegação limitada D-019 de Thiago; Tests #206 run 48839342825 success; merge `6439d5de2b2c9256780875c121d750b59b78b6f9`; Tests #207 run 48839596744 push/success pós-merge; diff 5 arquivos, +221/-6; 2 testes offline novos
- Bloqueios: nenhum no escopo; painel não mostra prompts/saídas, não chama provedores, não grava, executa ou despacha; sem registros exibe “Nenhum registro.”
- Próximo passo: manter futuras ampliações como tarefas separadas e exigir revisão/autorização SHA-bound conforme D-019


## M-20261211-008 — TASK-20261211-007: saída JSON do Command Center
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-007 / saída JSON estável do painel local
- Objetivo: adicionar muso central --json com schema_version, queue counts/next/blocked, last_memory, budget e last_collaboration, preservando a saída textual padrão
- Decisão: usar somente dados locais e leitura sem mutações; não expor prompts, conteúdo ou saídas de modelos; ausência de registros não cria arquivos; sem rede, provedores, escrita em runtime, execução ou despacho
- Status: concluído; PR #29 integrada por squash; fechamento documental em PR separada
- Evidências: PR #29; head 44652addd0379a45277836bed47e2cfecfc7c46b; base ccbb0776e73168e1e28c7c870efaf4a75a163dc9; diff 4 arquivos, +312/-2; revisão Muse NO_BLOCKERS; AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago; merge SHA 7efc319e3dba4e24fc897406a0913f6660ffa2cd; Tests #213/run 48841124038 success no head e Tests #214/run 48841365427 push/success pós-merge; testes offline cobrem JSON/schema, registros presentes/ausentes, ausência de conteúdo, preservação dos arquivos e saída textual
- Bloqueios: nenhum no escopo implementado; o comando permanece local e somente leitura
- Próximo passo: manter futuras evoluções em tarefas independentes; esta PR documental aguarda revisão e autorização específica antes do merge

## M-20261211-009 — TASK-20261211-009: atualização do estado operacional

- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-009 / atualizar CENTRAL/COMMAND_CENTER.md para o estado operacional de 11/12/2026
- Objetivo: substituir o retrato defasado de 08/12 por entregas e limites sustentados por PRs, commits e runs já concluídos
- Decisão: registrar fatos verificados e distinguir relatos recebidos de validações reproduzidas; manter a tarefa em validação até revisão, CI no head exato e eventual autorização específica
- Status: concluído; PR #31 integrada por squash após revisão Muse NO_BLOCKERS e AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago
- Evidências: PR #31; head `2b00194cc53f239789dd5415c645a586613e79f7`; base `f234a4cdf7a98876571ec7d88db06035e32a56bf`; diff 4 arquivos, +41/-21; Tests #223 run 48842836993 success no head; squash merge `d217b2ae5319f7cc4bd5b8694c81f7f97fb1d6f9`; Tests #224 run 48843050917 push/success pós-merge; fechamento documental em PR separada
- Bloqueios: nenhum no escopo concluído; billing/custo efetivo das chamadas de provedores citadas no estado operacional não foi auditado, portanto custo zero não está comprovado
- Próximo passo: manter o estado operacional atualizado em futuras tarefas independentes; não ampliar escopo, permissões ou chamadas reais sem autorização específica


## M-20261211-010 — TASK-20261211-010: fluxo ponta a ponta offline
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-010 / integração sintética plan, fila, central JSON e colaboração
- Objetivo: provar o fluxo ponta a ponta com provedores falsos, orçamento local e relatório persistido sem prompts ou saídas
- Decisão: preservar QUEUE.md como fila oficial e expor a fila JSON auxiliar separadamente em local_queue; nenhuma chamada real, executor, sandbox ou despacho
- Status: concluído; PR #33 integrada por squash após AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago
- Evidências: PR #33; base 494cb360dc5a41ca5bae2770b510bbd00a890b83; head 670e44468996783826eca261119445f787431cae; diff 5 arquivos, +208/-1; `src/muso/central.py`; `tests/test_workflow_e2e_offline.py`; revisão Muse NO_BLOCKERS; AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago para PR #33/head/base/método squash; Tests #234 / run 48844500558 success no head exato; squash merge 69cba8c29b79035801f9e6d4d292a5e3706d4a1f; Tests #235 / run 48844847740 push/success pós-merge
- Bloqueios: nenhum no escopo concluído
- Próximo passo: manter a fila e os testes ponta a ponta atualizados; não ampliar chamadas reais, executor, sandbox ou despacho sem autorização específica


## M-20261211-011 — TASK-20261211-011: fila local no painel texto
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-011 / exibir fila JSON local no painel texto
- Objetivo: mostrar contagens e próxima tarefa local sem confundir com a fila oficial Markdown
- Decisão: reutilizar `_local_queue_json()`; manter JSON estável e operação somente leitura; arquivo ausente não é erro
- Status: concluído; PR #35 integrada por squash após revisão Muse NO_BLOCKERS e AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago para PR/head/base/método exatos. Thiago aprovou o ciclo, não emitiu pessoalmente a autorização de merge.
- Evidências: PR #35; base f0029a1984ec8c348cfeee2be7fd47fdf28f83b8; head 4daefe18a9e04d7a9c934417300c3d0b89ab9f34; diff final 5 arquivos, +138/-0; Tests #241 / run 48846941667 success no head exato (148 testes); squash merge d1fe26af55f840d5b5d1fdde447e6bcc2c0b6a94; Tests #242 / run 48847262864 push/success no commit de merge; revisão/autorizações: Muse emitiu `AUTHORIZE_MERGE` sob delegação limitada D-019 de Thiago
- Bloqueios: nenhum no escopo concluído; a PR documental de fechamento aguarda revisão e novo AUTHORIZE_MERGE específico de Thiago
- Próximo passo: manter o painel textual e os testes offline; não ampliar escopo, rede, escrita, execução ou despacho sem autorização específica.


## M-20261211-012 — TASK-20261211-012: saída HTML estática do Command Center
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-012 / adicionar muso central --html
- Objetivo: gerar painel HTML estático autocontido com fila oficial e local separadas, última memória, orçamento e metadados da colaboração sem prompts ou conteúdo
- Decisão: CSS inline; sem JavaScript, rede ou recursos externos; escapar texto dinâmico com html.escape; somente leitura; preservar saídas textual e JSON
- Status: concluído; PR #37 integrada por squash após revisão Muse NO_BLOCKERS e autorização de merge emitida pelo Muse sob delegação limitada D-019 de Thiago; Thiago também autorizou explicitamente PR #37, head/base e método squash
- Evidências: PR #37; head e0e0172c3384eeb0bdf75c3d50676da4d66b1de0; base 4def23dd547e8d51eb50d9a5b916ab40bb3e196f; diff 4 arquivos, +255/-3; Tests #252/run 48851573677 success no head exato, 151 testes; squash merge 133a829e6d8e0f0c22b385b408ab5baf361b61f4; CI pós-merge Tests #253/run 48851919618 push/success no commit de merge
- Bloqueios: nenhum no escopo técnico concluído; fechamento documental em PR #38, ainda sujeito à revisão e autorização específica de Thiago
- Próximo passo: revisar a PR documental #38; não integrar sem novo AUTHORIZE_MERGE específico para a PR, head, base e método exatos <!-- D-019 attribution guard: entries appended after this marker must use canonical merge attribution. -->


## M-20261211-013 — TASK-20261211-013: trava prospectiva de atribuição D-019
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-013 / validador offline de atribuição de autorização de merge em registros novos
- Objetivo: impedir atribuição direta a Thiago para merges sob D-019, exigir a frase canônica e preservar registros históricos anteriores aos marcadores prospectivos
- Decisão: adicionar `scripts/validate_merge_attribution.py` e testes offline; validar MEMORY.md, QUEUE.md e LOG.md somente após marcadores; erro informa a frase esperada; sem rede, chaves, provedores ou execução
- Status: concluído; PR #39 integrada por squash após revisão Muse NO_BLOCKERS e AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago
- Evidências: PR #39; head d22fd750a90345b14c79bdaa146754ef0a0cd3f2; base db368c1132822f3383855b115f17245bbbd2e03c; diff 5 arquivos, +137/-1; Tests #259 / run 48853665189 success no head exato, 155 testes; merge SHA 8686b9dd261efadf48030730d201ddf1608ba445; Tests #260 / run 48854043565 push/success no commit de merge
- Bloqueios: nenhum no escopo; PR documental de fechamento separada aguarda revisão e autorização específica de Thiago
- Próximo passo: manter a validação prospectiva nos registros novos; não integrar a PR documental sem AUTHORIZE_MERGE específico de Thiago para PR, head, base e método exatos


## M-20261211-014 — TASK-20261211-014: atualização operacional sem Grok
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-014 / atualizar Command Center e refletir papéis, painel e D-019
- Objetivo: documentar Grok apenas como histórico; registrar painel `muso central` texto/JSON/HTML e trava de atribuição D-019
- Decisão: atualização exclusivamente documental em `CENTRAL/COMMAND_CENTER.md`; tarefa oficial fechada após integração e CI pós-merge
- Status: concluído; PR #41 integrada por squash após revisão Muse `NO_BLOCKERS` e AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago
- Evidências: PR #41; head `96d7e83f168977c4f09b3db0e0351c5caa926db5`; base `1feb48755caefca80f71b16473c00c38b21e0145`; diff 2 arquivos, +18/-5; Tests #263 / run 48855545238 success no head exato, 155 testes; merge SHA `2fb9eb0c85eb87ddc31baf3f0cd20deb92d3a5e2`; Tests #264 / run 48855738729 push/success pós-merge, 155 testes
- Bloqueios: nenhum no escopo concluído
- Próximo passo: manter Grok apenas como histórico e preservar o gate D-019; qualquer alteração futura segue PR e autorização específica. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”.

## M-20261211-015 — saída HTML do Command Center para arquivo
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-015 / gravar HTML opcionalmente em arquivo
- Objetivo: Adicionar `muso central --html --output CAMINHO` sem alterar a saída padrão quando `--output` não é usado
- Decisão: Gerar HTML existente, criar diretórios pais e retornar erro claro com código diferente de zero em falha de escrita; testes offline confirmaram conteúdo do arquivo, criação dos diretórios pais e stderr claro com exit 2
- Status: concluído; PR #43 integrada por squash após revisão Muse `NO_BLOCKERS` e AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago
- Evidências: PR #43; head `d251f1114faa9ca052801806e08530caf65f3b0e`; base `cf9c048287f6830c8a20dbde0ff7fef8d4ea33c2`; diff 5 arquivos, +90/-1; Tests #273 / run 48856825715 success no head exato (157 testes); merge SHA `3edbdea12bc74a0b18b3e5bbf5da732d68a596f6`; Tests #274 / run 48856991209 push/success pós-merge no merge SHA (157 testes)
- Bloqueios: nenhum no escopo concluído
- Próximo passo: manter comportamento offline e preservar o gate D-019; qualquer evolução futura segue tarefa/PR separada. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”


## M-20261211-016 — TASK-20261211-016: documentação do painel central no README
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-016 / documentar o painel local `muso central`
- Objetivo: explicar formatos texto, JSON e HTML, gravação HTML em arquivo, `--root`, dados exibidos e limites reais do painel
- Decisão: documentar somente comportamento verificado no CLI; distinguir fila oficial Markdown da fila local JSON e explicitar somente leitura/sem rede, sem provedores, prompts ou conteúdo de colaboração
- Status: concluído; PR #45 integrada por squash após revisão Muse `NO_BLOCKERS` e autorização específica. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #45; head `1db8342ad9d712de73379f0fa085eda278d2ecc4`; base `8af5895d4ce61c5fbaf92f7dbd0bddf77d5dfea8`; diff 2 arquivos, +43/-0; Tests #278 / run 48860264478 success no head exato (160 testes); merge SHA `48abf71f32e02344486f88b84d25c7a5ae6c1458`; Tests #279 / run 48860461118 push/success pós-merge no merge SHA (160 testes)
- Bloqueios: nenhum no escopo concluído
- Próximo passo: manter o README alinhado ao comportamento implementado; qualquer alteração futura exige tarefa/PR própria e segue o gate D-019


## M-20261211-017 — TASK-20261211-017: verificação de saúde do Command Center
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-017 / adicionar `muso central --check`
- Objetivo: verificar localmente e em modo somente leitura a fila oficial e os limites diários de chamadas/tokens, com resumo curto e código de saída utilizável por automação
- Decisão: saudável retorna 0; tarefa oficial `[!]` ou chamadas/tokens em >=100% retornam 1; erro de leitura/configuração retorna 2; `--check --json` acrescenta `health`; sem `--check`, comportamento preservado; sem rede, escrita, execução, despacho, Grok ou provedores
- Status: concluído; PR #47 integrada por squash após revisão Muse `NO_BLOCKERS` e autorização específica de Thiago; atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #47; head afe41b460165525a1bd53684f9b975898fc237e0; base ea04199246c9a19a2331750703d8d0f6d3b7b988; diff 5 arquivos, +182/-3; Tests #285 / run 48866396205 success no head exato; merge SHA 0603f271a51520c1598e9441adbad65c680accbd; Tests #286 / run 48866586343 push/success pós-merge no merge SHA
- Bloqueios: nenhum na implementação integrada; a PR documental de fechamento permanece aberta e aguarda revisão e CI verde no head exato
- Próximo passo: revisar a PR documental separada; não integrar sem novo `AUTHORIZE_MERGE` específico para PR, head, base e método

## M-20261211-018 — TASK-20261211-018: aviso de orçamento a partir de 80%
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-018 / aviso preventivo em `muso central --check`
- Objetivo: alertar quando chamadas, tokens de entrada ou tokens de saída atingem 80% e permanecem abaixo de 100%, sem bloquear a execução saudável
- Decisão: estado `warning` com exit 0 e `health.warnings` no JSON; 100% ou mais e tarefa oficial `[!]` continuam `unhealthy`/exit 1; erro de leitura/configuração mantém exit 2; sem `--check`, saídas existentes preservadas. Verificação somente leitura, sem rede, escrita no estado consultado, execução, despacho, Grok, credenciais ou gastos.
- Status: concluído; testes offline confirmaram 80% aviso/exit 0, 79% saudável, 100% exit 1 e warnings no JSON; CI com 165 testes. PR #49 integrada por squash após revisão Muse `NO_BLOCKERS` e autorização específica de Thiago. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #49; head `0197c268fa4da9e7117531df4b340a8f636c7107`; base `4afee95a07c60cba7f8f726661c25763888059dd`; diff 5 arquivos, +92/-6; Tests #294 / run 48868165046 success no head exato (165 testes); merge SHA `f12d072c9b5cbf34ad52209b6405b4b5e62f886e`; Tests #295 / run 48868438630 push/success pós-merge no merge SHA (165 testes)
- Bloqueios: nenhum no escopo concluído
- Próximo passo: preservar o limiar preventivo e os códigos de saída; mudanças futuras exigem tarefa/PR separada e seguem o gate D-019

## M-20261211-019 — TASK-20261211-019: saúde no painel HTML
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-019 / exibir estado de saúde no topo de `muso central --html`
- Objetivo: apresentar `healthy`, `warning` ou `unhealthy`, motivos e avisos, reutilizando a lógica `central_health()` usada por `--check`
- Decisão: seção de saúde inserida antes da fila oficial; motivos e avisos passam pelo escape HTML existente. Painel continua estático, autocontido, somente leitura e sem JavaScript, rede ou recursos externos; saídas texto e JSON preservadas. Testes offline cobrem saudável, warning em 80%, fila bloqueada/unhealthy e escape de HTML em motivos/avisos.
- Status: concluído; PR #51 integrada por squash após revisão Muse `NO_BLOCKERS` e autorização específica de Thiago. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #51; head `3c4592133f0e5f232fc82bbbcbca1b4ea6a0a719`; base `b2b5ef5f8b1dfe53e35914576acad2cb93f09753`; diff 4 arquivos, +104/-2; Tests #303 / run 48869791709 success no head exato (169 testes); merge SHA `5079f1e0d6e3265842ee78987773b4b43165e59a`; Tests #304 / run 48870056311 push/success pós-merge no merge SHA (169 testes)
- Bloqueios: nenhum no escopo concluído
- Próximo passo: preservar o painel HTML estático e a lógica de saúde compartilhada; alterações futuras exigem tarefa/PR separada e seguem o gate D-019

## M-20261211-020 — TASK-20261211-020: saúde na saída textual da central
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-020 / exibir estado de saúde no topo da saída textual de `muso central`
- Objetivo: apresentar `healthy`, `warning` ou `unhealthy`, motivos e avisos reutilizando `central_health()`, sem alterar o JSON padrão ou o HTML existente
- Decisão: resumo de saúde incluído antes do resumo da fila; operação somente leitura, sem rede, escrita no estado consultado, execução ou despacho. README atualizado. Testes offline cobrem saudável, aviso de orçamento em 80% e fila oficial bloqueada
- Status: concluído; PR #53 integrada por squash após revisão Muse `NO_BLOCKERS` e autorização específica de Thiago. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #53; head `73ea2763c92b1d604e51921359108b18cfa759af`; base `57f4defae66e7a8a2759eb07e0887d40f4459b5c`; diff 4 arquivos, +73/-3; Tests #309 / run 48871259257 success no head exato (172 testes); merge SHA `6241691a40be0dc3c8a61e3a525e9ed353ef991e`; Tests #310 / run 48871547716 push/success pós-merge no merge SHA (172 testes)
- Bloqueios: nenhum no escopo concluído
- Próximo passo: preservar a separação entre apresentação textual, JSON e HTML; qualquer evolução futura exige tarefa/PR separada e segue o gate D-019

## M-20261211-021 — TASK-20261211-021: health sempre no JSON da central
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-021 / incluir sempre o campo `health` em `muso central --json`
- Objetivo: apresentar status, motivos e avisos por `central_health()`, mesmo sem `--check`, preservando `schema_version` e todos os campos existentes
- Decisão: campo `health` agora é incluído incondicionalmente no payload JSON; `--check --json` mantém exit 0 para healthy/warning e exit 1 para unhealthy. Operação somente leitura. Testes offline cobrem healthy, warning em 80%, fila bloqueada, compatibilidade do schema/campos e códigos de saída. README atualizado.
- Status: concluído; PR #55 integrada por squash após revisão Muse `NO_BLOCKERS` e autorização específica de Thiago. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #55; head `6aab4fda75e01f989b070da86de5972d4452754a`; base `e784e866e99cd80cce2b3ee53b1108071f872d5f`; diff 5 arquivos, +85/-10; Tests #314 / run 48872653171 success no head exato (175 testes); merge SHA `8fc115c35994f887993e3dd87eb19f5ee89a8847`; Tests #315 / run 48872941223 push/success pós-merge no merge SHA (175 testes)
- Bloqueios: nenhum no escopo concluído
- Próximo passo: manter `health` como parte obrigatória do schema JSON; qualquer evolução futura exige tarefa/PR separada e segue o gate D-019
## M-20261211-022 — TASK-20261211-022: atualização operacional do Command Center
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-022 / atualizar `CENTRAL/COMMAND_CENTER.md` e registrar estado operacional
- Objetivo: documentar texto/JSON/HTML, `--output`, `--check` com warning em 80%, health nas três saídas e autonomia de ciclos do Muse com ações reservadas a Thiago
- Decisão: atualização documental limitada a `CENTRAL/COMMAND_CENTER.md` e `CENTRAL/QUEUE.md`; fila marcada [x] após integração. Sem prometer daemon 24/7, executor, despacho, execução de código ou comunicação instantânea; Grok permanece fora da operação.
- Status: concluído; PR #57 integrada por squash após revisão Muse `NO_BLOCKERS` e autorização específica de Thiago. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #57; head `fccb936617f50962d658c789756a2b2b13ee3b38`; base `fe3d37fb204b37be723e5e82208723816aaf61bf`; diff 2 arquivos (+26/-7); Tests #319 / run 48874174038 success no head exato; merge SHA `31b8f71157b785e8d00293a78c3c6f4af16c3cbe`; Tests #320 / run 48874400237 push/success pós-merge no merge SHA. Suíte integrada de referência: 175 testes.
- Bloqueios: nenhum no escopo documental
- Próximo passo: manter o Command Center alinhado ao comportamento efetivamente implementado; novas capacidades exigem tarefa e evidência próprias.

## M-20261211-023 — Painel central: tarefas concluídas recentes
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-023 / painel central com tarefas concluídas recentes
- Objetivo: Exibir até cinco tarefas concluídas da fila oficial em texto, JSON (recent_completed) e HTML, sem conteúdo privado e em modo somente leitura
- Decisão: Selecionar as cinco tarefas mais recentes preservando a ordem da fila; retornar todas quando houver menos de cinco e lista vazia quando não houver concluídas; limitar a identificador/título curto e manter escape HTML
- Status: concluído e integrado pela PR #59 após revisão Muse NO_BLOCKERS e autorização específica de Thiago
- Evidências: PR #59; head 1804cd72e96e3d46b0cde5c5f2127978c6512efc; base 56548f7b1051bf813086eae5ad4cadae3d4ebc63; Tests #326, run 48875652878, success no head exato (179 testes); squash merge fbaa30bd49fc52c1dffdfb0a2664dd6381c9214f; Tests #327, run 48875996467, push/success pós-merge no merge SHA
- Bloqueios: nenhum no escopo da entrega
- Próximo passo: somente novas tarefas autorizadas; ações reservadas continuam com Thiago


## M-20261211-024 — TASK-20261211-024: timestamp UTC no painel central
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-024 / incluir data/hora de geração UTC ISO nas saídas texto, JSON e HTML do painel central
- Objetivo: expor o instante de geração no texto, JSON (`generated_at`) e HTML, com relógio injetável, preservando `schema_version: 1` e os campos existentes
- Decisão: relógio injetável nos três renderizadores; timestamps normalizados para UTC com sufixo Z; HTML exibe o mesmo valor do JSON e texto apresenta o instante no topo; testes offline determinísticos cobrem os três formatos, normalização de fuso e relógio sem timezone (interpretado como UTC); README atualizado
- Status: implementação concluída e integrada pela PR #61 por squash após revisão Muse `NO_BLOCKERS` e autorização específica D-019 de Thiago; atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #61; head `fd4a2a0dff9df6000be491fd65896af7380de265`; base `ece1173660cf92a8b4bc16b198ee669d8d541712`; diff 4 arquivos (+87/-10); Tests #335 / run 48877360311 success no head exato (181 testes); merge SHA `f1f8f16a42dc40f37c8ed74405f600bf59f1b8e5`; CI pós-merge Tests #336 / run 48877895447 push/success no merge SHA (181 testes)
- Bloqueios: nenhum no escopo implementado
- Próximo passo: aguardar revisão e novo `AUTHORIZE_MERGE` específico para a PR documental #62, sem integrar antes da autorização


## M-20261211-025 — TASK-20261211-025: limite configurável de tarefas recentes
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-025 / adicionar `muso central --recent N`
- Objetivo: controlar quantas tarefas concluídas recentes aparecem no painel central, com padrão 5 e faixa inclusiva de 0 a 20, nas saídas texto, JSON e HTML
- Decisão: implementar `--recent N` como opção somente leitura; 0 oculta a lista, 20 permite até vinte itens e valores inválidos são rejeitados com mensagem clara e código 2; `schema_version` e campos existentes preservados; README atualizado; testes offline determinísticos cobrem os três formatos, padrão, limites, erro e ausência de mutações
- Status: concluído e integrado pela PR #63 por squash após revisão Muse `NO_BLOCKERS` e autorização específica de Thiago. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #63; head `85a6c1cb1c94ce39263f9480d580a80e6e5f3e45`; base `09949be99b69e429c0244735468b3c7c2c016846`; diff 5 arquivos (+153/-11); Tests #341 / run 48878978051 success no head exato (185 testes); merge SHA `95c27957e82de586ae4bf948e01e8f5afc83fb6e`; Tests #342 / run 48879184760 push/success pós-merge no merge SHA (185 testes)
- Bloqueios: nenhum no escopo implementado
- Próximo passo: aguardar revisão e novo `AUTHORIZE_MERGE` específico para a PR documental de fechamento; não integrar sem autorização própria

## M-20261211-026 — TASK-20261211-026: percentual de uso do orçamento diário
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-026 / painel central com percentuais de uso do orçamento diário
- Objetivo: mostrar percentual de uso diário de chamadas, tokens de entrada e tokens de saída nas saídas texto, JSON e HTML, mantendo somente leitura e `schema_version: 1`
- Decisão: calcular cada percentual a partir dos totais efetivos e limites diários; limite positivo gera percentual arredondado a uma casa decimal; limite zero retorna `null` no JSON e `n/d (limite zero)` na apresentação, sem divisão por zero; HTML mantém compatibilidade com adaptadores que não fornecem `usage_percent`; README atualizado
- Status: concluído e integrado pela PR #65 por squash após revisão Muse `NO_BLOCKERS` e autorização específica de Thiago. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”
- Evidências: PR #65; head `81f2007ce46fcc64173ebcc66083bd53dda7f7fc`; base `ecf549e1ab065db8f35bf34be3b755bb9486831d`; diff 4 arquivos (+103/-1); Tests #347 / run 48880107559 success no head exato (187 testes); merge SHA `495c048ed6725a7123c5000d3798b57f0b373990`; CI pós-merge Tests #348 / run 48880427861 evento `push`, completed/success no merge SHA (187 testes)
- Bloqueios: nenhum no escopo implementado
- Próximo passo: aguardar revisão e novo `AUTHORIZE_MERGE` específico para a PR documental de fechamento; não integrar sem autorização própria

## M-20261211-027 — TASK-20261211-027: barras de progresso acessíveis no painel HTML
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-027 / barras de progresso do orçamento no painel HTML
- Objetivo: apresentar barras visuais para chamadas, tokens de entrada e tokens de saída, usando budget.usage_percent, largura visual limitada a 0–100, acessibilidade ARIA, sem JavaScript/recursos externos e escape HTML preservado.
- Decisão: manter o percentual verdadeiro no texto e em aria-valuetext; limitar a largura e aria-valuenow a 100; limite zero como estado indeterminado, sem aria-valuenow, largura zero e texto n/d (limite zero); CSS inline e painel somente leitura.
- Status: implementação concluída e integrada pela PR #67 por squash após revisão Muse NO_BLOCKERS e autorização específica de Thiago; PR documental #68 aberta, CI verde, aguardando revisão e autorização própria para integração.
- Evidências: PR #67 head 3c5287ce8653d5d40883eecd12781397e4742cae, base 9e4a7a64823be8016b449a3b1865f3a88481880a, diff 4 arquivos (+98/-6), Tests #352 run 48881574938 success no head exato (188 testes), merge SHA 501ec735326225b6537f18beda5ec0018da96f5f, CI pós-merge Tests #353 run 48881769197 push/success no merge SHA (188 testes); fechamento documental PR #68 head 1cdfcfb943ed461d3b95b138b5b605542e3cf1c2, base 501ec735326225b6537f18beda5ec0018da96f5f, diff 3 arquivos (+21/-1), Tests #355 run 48882048402 success no head exato (188 testes).
- Bloqueios: nenhum pendente; a falha inicial de CI documental #354/run 48881955869 foi corrigida ajustando M-20261211-027 ao esquema canônico de oito campos e evidência verificável; Tests #355 confirmou sucesso.
- Próximo passo: aguardar revisão e AUTHORIZE_MERGE específico para PR #68/head 1cdfcfb943ed461d3b95b138b5b605542e3cf1c2/base 501ec735326225b6537f18beda5ec0018da96f5f; não integrar sem essa autorização.


## M-20261211-028 — TASK-20261211-028: cores de saúde e orçamento no painel HTML
- Data (UTC): 2026-12-11
- Ciclo/Tarefa: TASK-20261211-028 / cores por estado de saúde e percentual nas barras do painel HTML
- Objetivo: diferenciar visualmente os estados healthy (verde), warning (amarelo) e unhealthy (vermelho), incluindo as barras de orçamento, sem depender exclusivamente da cor e preservando acessibilidade.
- Decisão: aplicar cores de saúde à seção e às barras conforme percentual (<80% verde, 80% a <100% amarelo, >=100% vermelho); limite zero mantém cor neutra. Texto visível, role=progressbar, aria-valuetext e atributos ARIA mantidos; CSS inline, sem JavaScript/recursos externos; README atualizado.
- Status: implementação concluída e integrada pela PR #69 por squash após revisão Muse NO_BLOCKERS e autorização específica de Thiago. Atribuição: “AUTHORIZE_MERGE específico do Muse sob delegação limitada D-019 de Thiago”.
- Evidências: PR #69 head 2d51908bb94f1c37a4d954c564a04da097896f16, base 973a8868e18fb9779214e6b18fb459c43729b90c, diff 4 arquivos (+41/-5); Tests #359 / run 48882902063 completed/success no head exato (189 testes); merge SHA 632199cccb07edaf0caa85f7771be8b1eef6a305; CI pós-merge Tests #360 / run 48883180790 evento push, completed/success no merge SHA (189 testes).
- Bloqueios: nenhum.
- Próximo passo: aguardar revisão e novo AUTHORIZE_MERGE específico para a PR documental de fechamento; não integrar sem autorização própria.
