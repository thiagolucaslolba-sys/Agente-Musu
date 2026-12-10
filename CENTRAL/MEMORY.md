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
- Data (UTC): 2026-12-08
- Ciclo/Tarefa: P4 / separar geração de código de execução de código
- Objetivo: manter códigos gerados como dados inertes e negar sua execução até que outro ciclo aprove e valide isolamento real
- Decisão: adicionar GeneratedCodeArtifact tipado e CodeExecutionGate cujo método execute() sempre lança CodeExecutionDisabledError; nenhum executor real, subprocesso, shell, rede, filesystem ou runner foi introduzido. O gate não está conectado aos comandos ask/plan/collab e não impõe, por si só, uma barreira global contra outros caminhos de execução ou subclasses que redefinam execute().
- Status: em validação
- Evidências: PR #8; branch feat/code-execution-boundary-v2; base main 9b2b798e97ee42d670d1be42ad28b1f7f1f050ab; snapshot inicial 3aa8058245ecefc10fa700cddfeef845df902d94; Tests #104 run 47960577591 success (112 testes) no merge ref dd264e0, cobrindo esse snapshot; depois, Tests #108 run 47960935259 e Tests #109 run 47961038234 concluíram success no head exato e58de4e290c9d3f43d4ebf9dea35c752dbba1f63. As runs #108/#109 não cobrem commits documentais posteriores; o novo head precisará de CI próprio. PR #6 Tests #87 run 47958170244 falhou por evidência incompleta.
- Bloqueios: PR #6 obsoleto permanece aberto e sem integração. A revisão de Muse PONTE-20261208-032 foi sem bloqueadores no head e58de4e, mas a auditoria adversarial posterior identificou documentação imprecisa sobre o CI e o alcance do gate; corrigir esses registros e obter CI e revisão independentes no novo head antes de qualquer merge.
- Próximo passo: validar o novo head após as correções documentais, obter CI verde e nova revisão independente; somente então Thiago decide sobre merge. Manter qualquer execução de código desativada; não fechar PR #6 antes da integração humana do #8.
