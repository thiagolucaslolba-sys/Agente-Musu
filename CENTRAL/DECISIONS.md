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


## D-015 — PR obrigatório e merge humano (parcialmente substituída)
**Data:** 2026-12-08  
**Status:** decisão histórica; regra de aprovação exclusiva de Thiago substituída prospectivamente pela delegação limitada de D-019, registrada em 2026-12-11.  
**Registro histórico:** a decisão original determinava que toda alteração entrasse por PR, proibia push direto na `main` e reservava a aprovação de merge exclusivamente a Thiago. Essa regra de aprovação exclusiva foi substituída, sem apagar o histórico, pela delegação operacional estrita, específica e revogável descrita em D-019. A exigência de PR e a proibição de push direto em `main` permanecem vigentes.  
**Controle administrativo pendente:** habilitar proteção da branch `main`, exigir PR e o check `Tests`. Até essa configuração ser feita, a regra é operacional e não impede tecnicamente uma credencial com permissão de escrita de enviar commits diretamente.

## D-016 — Fila oficial única
**Data:** 2026-12-08  
**Status:** aprovada por Thiago.  
**Decisão:** `CENTRAL/QUEUE.md` é a única fila operacional de trabalho. `data/queue.json` permanece como estado local auxiliar do CLI; não autoriza trabalho, não alimenta o ciclo manual e não comprova conclusão oficial. Uma tarefa só é concluída após integração autorizada conforme D-019, CI verde no commit de merge e evidência registrada. Esta formulação substitui prospectivamente a expressão histórica “merge humano”; a fila única e os demais controles de D-016 permanecem.

## D-017 — Sem dispatcher automático implementado no repositório
**Data:** 2026-12-08  
**Status:** aprovada por Thiago.  
**Decisão:** não existe rotina horária nem dispatcher automático implementado neste repositório; os workflows não definem `schedule`, e o código não consulta Issues nem avança a fila por conta própria. Automações agendadas configuradas em plataformas externas (como ChatGPT) podem existir fora do repositório; sua agenda, autorização e escopo são governados na plataforma correspondente e não constituem funcionalidade deste código. Um ciclo pode começar manualmente por instrução de Thiago ou por automação externa expressamente configurada/autorizada por ele, sempre dentro dos limites documentados. Issues [TAREFA] são entrada de solicitações e só entram na fila oficial após revisão/cópia conforme o processo definido. A documentação não pode atribuir ao repositório automação que não esteja implementada e comprovada.


## D-019 — Gate SHA-bound e delegação limitada de merge
**Data:** 2026-12-11
**Status:** delegação operacional direta de Thiago, registrada em 2026-12-11 às 13:01 -03:00: “Delegar: Muse autoriza merge após revisão e CI”. Thiago permanece proprietário da decisão e pode alterar ou revogar a delegação a qualquer momento.

**Decisão:** toda alteração deve passar por branch e PR, revisão independente do diff no head SHA exato, CI verde no mesmo head, base atualizada, mergeability limpa, diff dentro do escopo aprovado e ausência de segredos. Muse pode emitir `AUTHORIZE_MERGE` somente depois de confirmar todos esses critérios. A autorização deve identificar explicitamente PR, head SHA, base SHA e método de merge; vale apenas para esse alvo. Qualquer mudança de head, base, diff material ou método invalida a revisão, CI e autorização e exige nova validação. Sem `AUTHORIZE_MERGE` específico do Muse, o estado é HOLD.

**Execução:** após receber autorização específica válida, ChatGPT pode executar squash usando `expected_head_sha`, somente depois de revalidar imediatamente PR aberta/não integrada, head/base exatos, diff, mergeability, CI e autorização. Depois deve confirmar `merged=true`, registrar o merge SHA e verificar CI `Tests` pós-merge no commit de merge. Nunca fazer push direto em `main`.

**Limites não delegados:** a delegação NÃO cobre gastos ou billing, credenciais/chaves, permissões ou configurações administrativas, publicação/deploy, chamadas reais a provedores não aprovadas, execução de código gerado, criação/ativação de sandbox, executor ou worker, exclusões destrutivas ou mudança de direção. Esses atos continuam exigindo decisão explícita de Thiago. A delegação não altera proteções administrativas do GitHub.

**Histórico:** esta decisão substitui prospectivamente somente a exclusividade de aprovação de merge estabelecida em D-015; preserva a exigência de PR, a proibição de push direto em `main` e todos os limites reservados a Thiago.

**Evidência:** `CENTRAL/CHANGE_REVIEW_GATE.md`; tarefa TASK-20261211-002; decisão direta de Thiago registrada no chat do Muse em 2026-12-11 13:01 -03:00.

## D-020 — Gerência geral de coordenação por Claude
**Data:** 2026-12-14
**Status:** designação expressa de Thiago; formalização documental proposta nesta PR.
**Decisão:** Claude assume o papel de gerente geral de coordenação estratégica e operacional da empresa de agentes: consolida prioridades, propõe a sequência de evolução, identifica dependências e bloqueios, prepara despachos e acompanha resultados/evidências. Thiago permanece proprietário, autoridade final e responsável por decisões reservadas.
**Limite de execução:** a designação não cria integração, sessão persistente, dispatcher ou canal autenticado. O ambiente atual de Claude é T0/manual. Claude só pode afirmar que uma tarefa foi despachada quando houver canal apropriado, destinatário identificável e confirmação/ACK verificável. Sem isso, deve registrar a recomendação como proposta ou handoff pendente, nunca como trabalho recebido.
**Hierarquia:** Thiago (proprietário) → Claude (gerente geral) → responsáveis operacionais por domínio, incluindo Muse no Agente Muso. ChatGPT atua em engenharia e auditoria; Gemini pode apoiar revisão manual somente quando houver canal e ACK verificáveis. Grok permanece fora da operação atual conforme as regras vigentes.
**Restrições:** custo zero por padrão; PR-only; um ciclo de implementação por vez; revisão independente e gate D-019 para integração; sem gastos, credenciais, permissões, deploy/produção, chamadas reais não autorizadas, execução de código gerado, ativação de worker/executor ou mudança de direção sem decisão explícita de Thiago. D-020 não altera D-016, D-017 ou D-019.
