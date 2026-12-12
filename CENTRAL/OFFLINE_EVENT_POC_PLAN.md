# Plano da PoC offline de eventos — Orquestra v1.2

**Estado:** o PASS documental anterior de C cobre uma versão anterior do schema/plano; revisão do head desta branch pendente. Implementação não iniciada; nenhum teste foi executado.  
**Escopo:** processar fixtures sintéticas em workspace local e produzir relatório local. Sem conexões a provedores, mensagens reais, escrita em filas oficiais, chamadas a agentes ou despacho.

## Objetivo e contrato

Exercitar o envelope de comunicação/eventos alinhado ao [Contrato de Comunicação e Handoffs — Orquestra v1.2](https://app.notion.com/p/433800dda6bb815ba61bfc9bd940f288), preservando event_id separado de message_id, task_id, local_task_ref, operation_id, run_id, tentativa/limite, remetente/destinatário, estado, resposta citada, origem/entrega, correlação causal, assunto/revisão, limites, evidências e custo em BRL. O envelope cobre handoffs entre agentes e sistemas; uma decisão direta de Thiago permanece evidência de autorização estruturada, não uma mensagem PONTE iniciada por Thiago. O namespace PONTE continua seguindo os cinco emissores definidos na v1.2.

O arquivo COMMUNICATIONS_EVENT_ENVELOPE_V1_2.schema.json fixa nomes e estruturas v1.2. O payload aceita somente campos enumerados. payload_sha256 cobre o payload; envelope_sha256 cobre os campos imutáveis do envelope, excluindo received_at_utc e o próprio digest. Ambos usam a representação JSON canônica [RFC 8785 (JCS)](https://www.rfc-editor.org/rfc/rfc8785.html). Os hashes detectam divergência do conteúdo; não autenticam remetente nem substituem autenticação específica da origem. Qualquer adaptação de campos deve ser explícita e versionada.

## Fontes de verdade e gate documental

- Linear é a fila canônica para tarefas globais/cross-agent; uma tarefa mantém o mesmo task_id em todos os handoffs.
- CENTRAL/QUEUE.md do Muso fica restrita ao backlog local do repositório e referencia a mesma issue Linear quando uma tarefa cruzar agentes; não pode manter estado global concorrente.
- No envelope cross-agent, `task_id` é sempre o identificador da issue Linear canônica. `local_task_ref` registra a linha `TASK-AAAAMMDD-NNN` quando a mesma missão global também é referenciada na fila do Muso; caso contrário é `null`. Tarefas exclusivamente locais permanecem na fila e não são despachadas pelo envelope cross-agent.
- A PR #85 desta branch contém a reconciliação documental de D-016, protocolo, Command Center, README e fila. Enquanto a PR não for integrada, a `main` pode continuar refletindo a formulação anterior.
- Intake e dispatch cross-agent permanecem em HOLD até a integração documental e a validação de runtime em Dev/Preview. A PoC offline processa somente fixtures sintéticas; não altera nem consulta a fila operacional.

## Fluxo local da PoC

1. Ler fixtures sintéticas versionadas, com payloads pequenos e sem conteúdo privado. attempt igual a 0 significa que a execução ainda não começou; uma tentativa real inicia em 1.
2. Validar o envelope contra o schema e recalcular os hashes de payload e envelope usando JCS conforme RFC 8785.
3. Deduplicar por source.system, source.account e source.delivery_id. source.account deve ser um identificador opaco; nunca usar endereço de e-mail, nome pessoal ou credencial.
4. Se a mesma chave reaparecer com o mesmo envelope_sha256, preservar o registro original e marcar duplicata sem nova ação. Se reaparecer com envelope_sha256 diferente — mesmo que payload_sha256 coincida — preservar a primeira versão, isolar o conflito e manter HOLD; nunca sobrescrever nem tentar de novo automaticamente.
5. Colocar envelopes inválidos em quarentena com motivo sanitizado, sem reproduzir valores potencialmente secretos.
6. Preservar eventos tardios e fora de ordem, ordenar por timestamps UTC e causation_id, registrar lacunas para reconciliação sem efeitos colaterais. Rejeitar transição quando attempt exceder retry_limit; retry_limit é o máximo de tentativas totais, incluindo a primeira.
7. Avaliar autorização apenas a partir de registros estruturados com principal verificado, ação, alvo/revisão exatos, hora UTC e referência de evidência. Só Thiago pode autorizar deploy, gasto, credenciais, permissões, exclusão ou ação reservada. Muse só pode autorizar merge dentro do escopo D-019. Para MERGE, verificar repositório, número da PR, head SHA, base SHA e método exatos, além de comparar o alvo com o assunto da mensagem. Gmail compartilhado ou cabeçalho de remetente isolado não autentica autoria.
8. Se houver autorização divergente, identidade não verificada ou conflito de fila, emitir HOLD, indicar Thiago como próximo responsável e não produzir plano de dispatch executável.
9. Produzir somente um plano local inerte e um relatório de auditoria, ligados aos mesmos IDs. DONE é válido somente por TASK_ACCEPTED emitido por Muse com PASS de Agente C vinculado ao mesmo subject.type, subject.id e subject.revision; a PoC compara esses campos semanticamente porque JSON Schema não faz igualdade dinâmica entre propriedades. Rejeitar divergência de artefato mesmo que a revisão C tenha PASS em outro SHA.

## Evidências e privacidade

- evidence_refs contém objetos curtos com sistema, identificador e, quando aplicável, URL de domínio permitido e revisão. Conclusão exige pelo menos uma referência válida; lista vazia é inválida.
- Aceitar apenas IDs e referências tipadas; não registrar texto livre, conteúdo de mensagens, prompts, cabeçalhos de e-mail, tokens, chaves ou dados pessoais como evidência.
- Sanitizar e limitar blocker, action, acceptance e razões de bloqueio antes do registro. Campos permitidos não tornam texto livre seguro.
- O relatório distingue observed, reported, verified e unverified; CI verde ou PR aberta não prova que uma execução de runtime ocorreu.

## Autorização e custos

O registro de autorização identifica principal verificado, ação, alvo exato (incluindo revisão/branch quando aplicável), hora e referência de evidência. Um campo de fixture apenas representa o resultado sintético da avaliação local; não simula assinatura nem autenticação criptográfica. Conflito, autoria não verificada ou status HOLD sempre bloqueiam despacho e escalam para Thiago.

Para uma autorização de merge emitida por Muse sob [D-019](https://github.com/thiagolucaslolba-sys/Agente-Musu/blob/main/CENTRAL/DECISIONS.md#d-019--gate-sha-bound-e-delegacao-limitada-de-merge), exigir decision_id D-019, revisão SHA da evidência da decisão, revalidação de que a decisão continua vigente e alvo exato no repositório thiagolucaslolba-sys/Agente-Musu (PR, head SHA, base SHA e método). A data efetiva registrada é 2026-12-11T16:01:00Z; issued_at_utc deve ser posterior ou igual à vigência e anterior ou igual a action_at_utc. A PoC compara esses horários e campos semanticamente. action_at_utc nulo significa ação ainda não executada/observada; não pode comprovar conclusão. A autorização delegada não cobre outro repositório, não vale antes da data efetiva e não implica deploy, cobrança, credenciais, permissões ou execução de código. O merge da PR #19 ocorreu às 2026-12-11T11:53:21Z, antes da vigência de D-019 em 2026-12-11T16:01:00Z; D-019 não pode ser aplicado retroativamente. A PONTE-MUSE-20261211-029 registrou HOLD enquanto aguardava aprovação direta; a PONTE-MUSE-20261211-030 registrou depois `MERGE_APPROVED` para o head `a4f57a0`, base `7507d8a`, método squash, após a aprovação direta relatada por Muse. GitHub confirma Tests #167 no head e #168 pós-merge. Esta trilha é evidência contemporânea reportada por Muse; o chat direto original não foi recuperado nesta auditoria, portanto a autoria é classificada como `reported`, não `independently_verified`. Não retroagir D-019 nem descrever a #029 como autorização final.

cost_cap_brl é o teto acumulado da operação inteira; cumulative_cost_brl soma todas as tentativas. A PoC bloqueia se cumulative_cost_brl exceder o teto ou se attempt exceder retry_limit, antes de qualquer nova tentativa ou chamada paga. R$ 0,00 significa nenhuma operação paga. A PoC não chama provedores e não gera gastos.

## Critérios para implementação futura

| Caso sintético | Resultado exigido |
|---|---|
| Envelope válido | Aceito; IDs e origem preservados |
| Mesmo delivery ID e mesmo hash | Duplicata inerte; sem segunda ação |
| Mesmo delivery ID e hash diferente | Conflito em quarentena; original preservado; HOLD |
| Campo ou hash inválido | Quarentena com motivo sanitizado |
| TASK_COMPLETED sem evidência | Rejeitado; não aceito como DONE |
| Conclusão do executor antes da revisão C | READY_FOR_REVIEW, não DONE |
| TASK_ACCEPTED sem PASS de C ou com subject/revision diferente | Rejeitado; não marca DONE |
| state DONE sem TASK_ACCEPTED do Muse e PASS de C no mesmo subject/revision | Rejeitado |
| Autoria não verificada ou autorizações divergentes | HOLD para Thiago; nenhum despacho |
| MERGE sem repo/PR/head/base/método exatos ou alvo divergente do assunto | HOLD; nenhuma autorização inferida |
| Uso de D-019 antes de 2026-12-11T16:01:00Z ou fora do repositório Muso | Rejeitado; não retroage à PR #19 |
| Autorização emitida depois do horário da ação | HOLD; não valida a ação retroativamente |
| Agente diferente de Thiago tenta autorizar ação reservada, ou Muse sai do escopo D-019 | Rejeitado; HOLD para Thiago |
| D-016 ainda não reconciliada com Linear | HOLD para qualquer ação cross-agent; nenhuma alteração de fila |
| Evento atrasado/fora de ordem | Preservado e sinalizado para reconciliação |
| PR_OPENED ou CI_FINISHED | Evidência observada apenas; sem inferir merge, deploy ou conclusão |
| TASK_FAILED | Falha explícita registrada; nenhum retry além do limite |
| attempt acima do retry_limit | Transição bloqueada antes de novo run |
| Custo acima do teto BRL | Bloqueio antes de qualquer chamada paga |
| attempt acima do retry_limit ou custo acumulado acima do teto | Transição bloqueada antes de nova tentativa/ação |

Para TASK_ACCEPTED, o envelope também exige type=completion. Estes são critérios para implementação futura. Nenhum teste foi adicionado ou executado nesta etapa.

## Revisão independente

Agente C concluiu PASS documental em uma versão anterior do schema/plano, antes da reconciliação final do significado de `task_id` e `local_task_ref` com o Contrato de Comunicação v1.2 do Notion. Essa aprovação cobre a versão anterior, não o head desta branch. A revisão independente do head atual continua pendente. Nenhum PASS documental valida implementação, execução, autenticação real, fila ou despacho. Comparações entre subject/revisão, autorização/alvo e timestamps devem ser feitas semanticamente pelo receptor, conforme os critérios acima.

## Próximos gates

1. O PASS documental anterior de Agente C cobre uma versão anterior do schema/plano; revisão independente do head atual pendente.
2. Concluir pela PR #85 a integração documental de D-020 com a fila local e o contrato v1.2. Mesmo após a integração, manter dispatch cross-agent em HOLD até a validação de runtime em Dev/Preview.
3. Obter e inspecionar checkout isolado do repositório apropriado; adicionar a PoC offline sem tocar no runtime de produção.
4. Pedir a Thiago um teto de custo apenas se a validação exigir gastos; sem teto, manter custo em R$ 0,00.
5. Implementar critérios sintéticos, executar revisão C no mesmo artefato e registrar evidências na ALM-31.
6. Validar Dev/Preview com autenticação por origem, permissões mínimas, orçamento explícito e reconciliação de estado antes de qualquer despacho real.

## Contexto observado

O workspace atual contém o relatório de auditoria e estes artefatos de especificação, mas não possui checkout do repositório Muso nem do gerente. A especificação não é integração operacional e não comprova capacidade de despacho.
