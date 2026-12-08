# Memória operacional — Agente Muso

Este arquivo é um índice curto e versionado de ciclos e tarefas concluídos ou bloqueados. O diário narrativo e explicações longas continuam em CENTRAL/LOG.md.

## Formato de cada registro

Cada registro usa oito campos: Data (UTC), Ciclo/Tarefa, Objetivo, Decisão, Status, Evidências, Bloqueios e Próximo passo. Manter aproximadamente dez linhas por registro. Registrar um item por ciclo/tarefa concluída ou bloqueada; atualizar o registro existente quando o mesmo ciclo mudar de status, sem duplicá-lo.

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
- Próximo passo: implementar relatório de execução/histórico por tarefa lendo MEMORY.md, LOG.md e DECISIONS.md, sem salvar prompts ou respostas


## M-20261208-003 — Barreira de execução de código (em validação)
- Data (UTC): 2026-12-08
- Ciclo/Tarefa: Segurança / separar geração de código de execução
- Objetivo: manter conteúdo gerado como dado inerte e negar execução por padrão
- Decisão: introduzir artefato tipado e gate sem executor; nenhuma capacidade de execução será ativada
- Status: em validação
- Evidências: branch feat/code-execution-boundary; implementação e testes simulados preparados; CI pendente
- Bloqueios: nenhum para a barreira deny-by-default; sandbox de execução continua sendo trabalho futuro e separado
- Próximo passo: validar CI, revisar diff e integrar somente se todos os testes passarem
