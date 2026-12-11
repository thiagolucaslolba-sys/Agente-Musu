# Registro de decisões — Agente Muso

## D-001 — GitHub como fonte oficial
**Data:** 2026-12-07  
**Decisão:** manter código, fila, histórico e evidências no repositório Agente Muso.  
**Motivo:** acessível pelo celular e com histórico de alterações.

## D-002 — Custo zero como padrão
**Data:** 2026-12-07  
**Decisão:** não habilitar API paga, assinatura, crédito ou serviço com cobrança sem aprovação explícita de Thiago.

## D-003 — Núcleo independente de fornecedor
**Data:** 2026-12-07  
**Decisão:** construir primeiro a fila e as funções centrais em Python sem dependência de API de IA. Provedores serão adaptadores separados.

## D-004 — Não executar código arbitrário de IA
**Data:** 2026-12-07  
**Decisão:** bloquear execução automática de código gerado até existir ambiente isolado, sem segredos, com permissões mínimas, timeout e revisão.

## D-005 — Mudanças pequenas e comprovadas
**Data:** 2026-12-07  
**Decisão:** uma tarefa por ciclo, testes e evidência antes de marcar como concluída.

## D-006 — Central recorrente (superada)
**Data:** 2026-12-07  
**Registro histórico:** a decisão original previa uma rotina recorrente de orquestração. Essa rotina não foi implementada no repositório. A decisão fica superada por D-017; não deve ser usada para afirmar que existe execução horária ou operação autônoma.

## D-007 — Contrato neutro de provedores
**Data:** 2026-12-07  
**Decisão:** manter o núcleo independente de fornecedor por meio de GenerationRequest, GenerationResult, AIProvider e ProviderRegistry. Nenhum provedor concreto é ativado sem verificação de custo, privacidade e aprovação quando exigir credenciais.

## D-008 — Primeiro candidato de provedor
**Data:** 2026-12-07  
**Decisão:** Groq Free é o candidato inicial para um piloto de API, ainda não integrado.  
**Motivo:** a documentação atual informa plano Free por modelo e não retenção padrão de dados de inferência, com exceções documentadas.  
**Condições:** validar limites na organização, permanecer no plano Free, nunca configurar método de pagamento/Developer Tier, habilitar ZDR quando disponível e usar apenas dados sintéticos no teste inicial. Não fazer chamadas reais sem autorização do fundador.

## D-009 — Gemini como segundo provedor selecionável
**Data:** 2026-12-07  
**Decisão:** adicionar Gemini como adaptador independente, opt-in e selecionado explicitamente no CLI, preservando Groq como padrão. Não executar fallback nem consultas paralelas automáticas.  
**Implementação:** Interactions API em modo sem estado (`store=false`), modelo padrão `gemini-3.1-flash-lite`, chave lida somente após `MUSO_GEMINI_ENABLED=1`, limite local de 2.048 tokens e sem retries.  
**Privacidade:** o Free Tier do Gemini pode usar conteúdo enviado para melhorar produtos; usar somente dados sintéticos/públicos até que a política de dados do projeto seja verificada. Não enviar segredos, código privado ou dados pessoais.

## D-010 — Orçamento local conservador
**Data:** 2026-12-07  
**Decisão:** reservar localmente chamadas e tokens antes de cada inferência, com limites diários compartilhados entre todos os provedores.  
**Padrões:** 10 chamadas/dia UTC, 12.000 tokens de entrada estimados/dia, 2.048 tokens de saída reservados/dia e 512 tokens de saída por chamada.  
**Persistência:** guardar somente data, provedor e contadores em `data/usage.json`, ignorado pelo Git. Nunca guardar prompts, respostas ou credenciais.  
**Limitações:** tokens de entrada são estimados por tamanho de texto; tokens reportados pelo provedor são registrados separadamente. A reserva de saída usa o máximo solicitado e não é devolvida automaticamente em erros. O ledger é para invocações sequenciais, não um medidor oficial de cobrança.

## D-011 — Colaboração sequencial e explícita entre provedores
**Data:** 2026-12-07  
**Decisão:** permitir uma etapa de análise primária seguida de uma revisão independente por um segundo provedor, somente quando Thiago selecionar ambos explicitamente pelo comando `muso collab`.  
**Limites:** no máximo duas chamadas por execução, sequenciais, cada uma passando pelo orçamento local compartilhado. Sem fallback, retries, paralelismo, persistência automática de conteúdo ou execução de ações.  
**Falha parcial:** se a segunda chamada for bloqueada ou falhar, preservar e exibir a análise primária.  
**Privacidade/custo:** enviar somente dados públicos/sintéticos; respeitar cotas Free e nunca ativar faturamento pago para contornar bloqueios.


## D-012 — Memória operacional versionada
**Data:** 2026-12-08  
**Decisão:** manter CENTRAL/MEMORY.md como índice curto, versionado e vinculado a evidências; manter o diário narrativo em CENTRAL/LOG.md. Um registro por ciclo/tarefa, com data, objetivo, decisão, status, evidências, bloqueios e próximo passo.  
**Privacidade e retenção:** não incluir prompts, respostas, chaves, tokens, credenciais ou dados pessoais. Arquivar ao alcançar 200 registros ou 50 KB, mantendo os últimos 12 meses e bloqueios ativos. Nenhum comando CLI escreve automaticamente na memória.

## D-013 — Aviso preventivo de orçamento
**Data:** 2026-12-08  
**Decisão:** o comando muso budget deve avisar quando chamadas, tokens de entrada ou tokens de saída atingirem pelo menos 80% do respectivo teto diário. O aviso é informativo; não altera limites nem faz chamadas externas.


## D-014 — Relatório de tarefa estritamente local e somente leitura
**Data:** 2026-12-08  
**Decisão:** disponibilizar `muso report --task ID` e `--summary` com consulta local a CENTRAL/MEMORY.md e à fila JSON; IDs da memória usam `M-AAAAMMDD-NNN` e IDs da fila usam exatamente dez caracteres hexadecimais minúsculos.  
**Segurança:** o comando não importa provedores, não acessa rede, não instancia orçamento e não grava arquivos. A fonte inteira é validada antes da consulta; campos multilinha, IDs duplicados/não canônicos e registros/JSON malformados bloqueiam o relatório. LOG.md e DECISIONS.md não são lidos nem reproduzidos. Descrições, critérios e motivos textuais de bloqueio da fila são omitidos.  
**Evidência:** PR #5, merge `bf8ba22`; Tests #95 run `47959092384` e Tests #96 run `47959274928`, ambos success com 107 testes.


## D-015 — PR obrigatório e merge humano
**Data:** 2026-12-08  
**Status:** aprovada por Thiago.  
**Decisão:** toda alteração de código e de `CENTRAL/*` deve entrar por pull request. Agentes não fazem push direto na `main` nem fazem merge. Thiago é o único aprovador de merge, após revisão do diff e CI verde no head atual do PR.  
**Controle administrativo pendente:** Thiago deve habilitar proteção da branch `main`, exigir PR e o check `Tests`. Até essa configuração ser feita, a regra é operacional e não impede tecnicamente uma credencial com permissão de escrita de enviar commits diretamente.

## D-016 — Fila oficial única
**Data:** 2026-12-08  
**Status:** aprovada por Thiago.  
**Decisão:** `CENTRAL/QUEUE.md` é a única fila operacional de trabalho. `data/queue.json` permanece como estado local auxiliar do CLI; não autoriza trabalho, não alimenta o ciclo manual e não comprova conclusão oficial. Uma tarefa só é concluída após merge humano, CI verde no commit de merge e evidência registrada.

## D-017 — Sem dispatcher automático implementado no repositório
**Data:** 2026-12-08  
**Status:** aprovada por Thiago.  
**Decisão:** não existe rotina horária nem dispatcher automático implementado neste repositório; os workflows não definem `schedule`, e o código não consulta Issues nem avança a fila por conta própria. Automações agendadas configuradas em plataformas externas (como ChatGPT) podem existir fora do repositório; sua agenda, autorização e escopo são governados na plataforma correspondente e não constituem funcionalidade deste código. Um ciclo pode começar manualmente por instrução de Thiago ou por automação externa expressamente configurada/autorizada por ele, sempre dentro dos limites documentados. Issues [TAREFA] são entrada de solicitações e só entram na fila oficial após revisão/cópia conforme o processo definido. A documentação não pode atribuir ao repositório automação que não esteja implementada e comprovada.


## D-019 — Gate de revisão de diff vinculado ao SHA
**Data:** 2026-12-11  
**Decisão:** toda mudança deve passar por branch e PR, revisão independente do diff no head SHA exato, CI verde no mesmo SHA, base atualizada e mergeability limpa. Qualquer mudança de head/base invalida revisão, CI e autorização anteriores. A autorização de integração, quando delegada operacionalmente por Thiago, deve identificar PR, head SHA, base SHA e método; sem decisão específica, manter HOLD. ChatGPT só integra por squash com `expected_head_sha` após revalidar todos os critérios. Push direto em `main` é proibido.  
**Limites:** esta decisão processual não delega gastos, chamadas reais a provedores, credenciais, permissões/configurações administrativas, deploy/publicação, migrações externas, exclusões destrutivas, execução de código gerado ou ativação de executor/worker/sandbox. Não altera proteções administrativas do GitHub.  
**Evidência:** `CENTRAL/CHANGE_REVIEW_GATE.md`; tarefa TASK-20261211-002. Esta decisão trata do gate de revisão; a delegação operacional de merge deve continuar limitada à instrução vigente do fundador e às autorizações específicas por PR/SHA.
