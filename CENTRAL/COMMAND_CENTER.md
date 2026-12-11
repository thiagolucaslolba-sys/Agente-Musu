# Central de Comando — Agente Muso

**Dono:** Thiago  
**Gerente de trabalho:** Muse (orquestração)  
**Projeto:** Agente Muso  
**Repositório oficial:** https://github.com/thiagolucaslolba-sys/Agente-Musu  
**Prioridade permanente:** custo zero, segurança, evidência e avanço incremental.

## 1. Para que serve

Este documento é o contrato operacional da central. Ele reduz a necessidade de o fundador repetir instruções: as tarefas, limites, decisões e resultados ficam registrados aqui e na fila oficial.

## 1.1. Comunicação entre agentes

O protocolo de canais, IDs, handoffs, deduplicação e evidências está em [CENTRAL/COMMUNICATION_PROTOCOL.md](COMMUNICATION_PROTOCOL.md). Use esse documento como contrato de comunicação; a fila operacional continua sendo exclusivamente `CENTRAL/QUEUE.md`.

## 2. Equipe de IA

| Componente/papel | Responsabilidade | Limite |
|---|---|---|
| Thiago (humano) | Fundador e dono da direção; define prioridades e mantém autoridade para alterar/revogar a delegação; aprova ações reservadas | A delegação de merge é limitada, específica por PR/SHA/base/método e revogável a qualquer momento |
| `muso` (programa CLI) | Executa comandos locais de fila JSON, orçamento, ask/plan/collab/report | Não lê Issues, não despacha agentes e não é um processo persistente |
| Muse (sessão de agente) | Segue a fila, trabalha em uma tarefa, abre PR e faz revisão independente; pode emitir `AUTHORIZE_MERGE` dentro da delegação limitada | Não é serviço contínuo; não faz push direto em `main`; sem autorização específica, HOLD |
| ChatGPT (sessão de agente) | Engenharia, revisão de estado e execução de squash após `AUTHORIZE_MERGE` específico do Muse e revalidação imediata | Não é dispatcher; não faz push direto em `main`; não integra sem autorização válida |
| Grok (sessão de agente) | Pesquisa e revisão adversarial independente de artefatos fechados | Sem escrita no repositório; não permanece ativo entre sessões |
| Claude (sessão de agente) | Apoio de arquitetura/revisão quando solicitado | Sem autoridade de merge ou execução persistente |
| Gemini (adaptador de provedor) | Provedor opt-in acessado pelo CLI para inferência explicitamente solicitada | Não é, por si só, um papel de pesquisa nem recebe código privado/dados pessoais no Free Tier |

Esses papéis são sessões sob demanda, não processos autônomos permanentes. A automação externa do ChatGPT configurada para esta operação executa ciclos horários e discretos; isso não mantém uma sessão viva entre ciclos nem transforma Muse ou Grok em serviços persistentes. Muse e Grok continuam sessões sob demanda. Agentes externos não têm acesso automático uns aos outros. A Issue #7 e os artefatos versionados servem como registro assíncrono; não existe comunicação em tempo real entre modelos.

## 3. Ciclo de trabalho

Um ciclo pode começar por instrução manual de Thiago ou por uma automação externa que ele tenha configurado/autorizado expressamente. A agenda externa não é implementada nem garantida por este repositório. A automação ChatGPT atualmente configurada executa uma vez por hora, em ciclos independentes; a frequência pode mudar na plataforma e não implica execução contínua. No ciclo manual, Thiago indica a tarefa. Em uma execução externa previamente autorizada, a automação seleciona a primeira tarefa pendente e desbloqueada de `CENTRAL/QUEUE.md`, registra a escolha e sua justificativa, e atua somente dentro do escopo concedido. A sessão deve:

1. Ler este documento, a fila, as decisões e o estado mais recente do repositório.
2. Executar somente a tarefa indicada por Thiago ou selecionada pela automação externa autorizada; não pedir confirmação repetida para passos reversíveis já incluídos no escopo concedido.
3. Conferir dependências, impacto e critério de aceitação. Tarefas bloqueadas, que exijam gasto, credenciais, permissões, deploy, execução de código ou outra decisão reservada não são desbloqueadas pela automação.
4. Implementar somente o escopo autorizado, em branch própria.
5. Adicionar ou atualizar testes quando aplicável.
6. Conferir o diff e executar os testes disponíveis.
7. Registrar evidências, limitações e arquivos alterados no PR; atualizar a memória no fechamento aprovado.
8. Abrir PR e aguardar CI no head exato e revisão independente. A integração só pode ocorrer pelo fluxo limitado de `CHANGE_REVIEW_GATE.md`; sem `AUTHORIZE_MERGE` específico, manter HOLD.
9. Parar diante de gasto, credenciais, permissões, dados sensíveis, alteração irreversível ou mudança de rumo.

O programa `muso` não lê `CENTRAL/QUEUE.md`, não despacha agentes e não converte `data/queue.json` em autorização de trabalho. A fila JSON é local e auxiliar; `muso complete` não conclui uma tarefa da fila oficial. Um ciclo deve produzir uma melhoria pequena e verificável, não uma reescrita ampla.

## 4. Regras de autonomia

### Permitido sem aprovação individual
- Ler arquivos do repositório Agente Muso.
- Criar branch de trabalho e preparar alterações no escopo de uma tarefa já autorizada.
- Adicionar testes sem efeitos colaterais.
- Corrigir falhas de lint e testes dentro do escopo aprovado.
- Abrir PRs e registrar bloqueios. O Muse pode emitir `AUTHORIZE_MERGE` somente sob a delegação limitada de D-018 e após cumprir integralmente o gate SHA-bound de D-019.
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

O fundador pode registrar uma nova solicitação:
- criando uma Issue no GitHub; ou
- adicionando uma tarefa ao fim de `CENTRAL/QUEUE.md`.

Não existe consulta automática ou rotina horária implementada no repositório. Separadamente, a automação externa do ChatGPT atualmente executa ciclos horários; isso não significa que o código do Muso consulte a fila, nem que Muse/Grok permaneçam ativos entre sessões. Issues com título iniciado por [TAREFA] não entram automaticamente na fila: uma pessoa deve revisar a solicitação e copiá-la para o fim de `CENTRAL/QUEUE.md`, com critério de pronto e dependências. A única fila operacional é `CENTRAL/QUEUE.md`; `data/queue.json` é estado local auxiliar do CLI e não autoriza trabalho.

A central deve pedir aprovação nos limites definidos na seção 4. Nenhum agente fecha uma tarefa oficial ou uma Issue como concluída; a conclusão é registrada após integração autorizada conforme D-018 e o gate SHA-bound de D-019, com CI verde no commit de merge.

## 9. Estado operacional — 08/12/2026

- Núcleo Python, fila JSON, CLI e contrato neutro de provedores implementados.
- Adaptador Groq opt-in implementado; o catálogo de modelos respondeu HTTP 200 e listou `openai/gpt-oss-20b`. A tela da organização mostrou o modelo permitido. A chamada de geração anterior retornou HTTP 403; não há confirmação de inferência Groq bem-sucedida.
- Adaptador Gemini opt-in implementado em `src/muso/providers/gemini.py`, usando a Interactions API com `store=false`, modelo padrão `gemini-3.1-flash-lite`, timeout de 20 segundos, limite local de 2.048 tokens e sem tentativas automáticas.
- O CLI aceita `muso ask --provider groq` ou `muso ask --provider gemini`; cada chamada usa somente o provedor selecionado.
- Smoke test real do Gemini executado pelo fundador no Termux: retornou `Conexão Gemini confirmada.` para prompt sintético e teto de saída de 64 tokens.
- O comando `muso plan --provider gemini "..."` solicita um objeto JSON com esquema estrito. Sem `--enqueue`, somente imprime a proposta. Com `--enqueue`, grava uma tarefa `pending`; não inicia, executa código nem dispara ações externas.
- O orçamento local está integrado aos comandos `ask` e `plan`, com reserva antes da rede e tetos compartilhados entre provedores.
- Os comandos `ask` e `plan` oferecem `--dry-run` para prévia offline, sem inicialização de provedor ou escrita no ledger; PR #3 integrado no commit `eb769a7`.
- `muso budget` sinaliza chamadas, tokens de entrada e tokens de saída a partir de 80% dos limites diários.
- GitHub Actions Tests #69 (run `47954572525`) confirmou o P1 com sucesso; 73 testes aprovados no log.
- PR #4 foi integrado no commit `3f9d4d1`; inclui alertas de 80%, memória operacional e testes de privacidade. Tests #75 no PR e Tests #76 pós-merge (run `47955616704`) concluíram com sucesso; 81 testes no log.
- A revisão final independente do Muse para PR #4 não chegou na thread antes da integração; o diff foi revisado tecnicamente e o CI passou. O registro M-20261208-002 preserva essa ressalva.
- Comando `muso collab` implementado: seleciona provedor primário e revisor, executa sequência limitada a duas chamadas e registra ambos no mesmo orçamento.
- CI run [47941746677](https://github.com/thiagolucaslolba-sys/Agente-Musu/actions/runs/47941746677): success; 61 testes aprovados. Os testes da colaboração usam provedores falsos; nenhuma chamada real foi executada.
- A colaboração ainda não foi validada ponta a ponta com duas APIs reais. Groq continua com HTTP 403 na geração.
- Não fazer chamada de teste com dois provedores até confirmar que ambas as cotas Free estão disponíveis e que nenhuma cobrança paga está habilitada.
- Execução autônoma de código gerado permanece bloqueada até existir isolamento adequado.
- PR #5 integrado no commit `bf8ba22`: `muso report --task ID` e `--summary` consultam memória e fila local sem provedor, rede ou escrita. Tests #95 no PR e Tests #96 pós-merge (run `47959274928`) passaram com 107 testes; a revisão formal do Muse cobriu o head `3585ef5`, e os ajustes finais foram revisados tecnicamente e validados no CI #95.
- Próximo foco: separar geração de execução e projetar isolamento de testes antes de habilitar qualquer execução de código gerado.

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
- A única fila operacional continua sendo [QUEUE.md](QUEUE.md); Issue #2 é o painel, Issue #7 recebe revisão do Grok, Gmail thread fixa conecta Muse e ChatGPT.


## Gate de revisão de mudanças

O procedimento obrigatório de revisão vinculada ao SHA está em [CHANGE_REVIEW_GATE.md](CHANGE_REVIEW_GATE.md). Toda mudança permanece em branch e PR; revisão e CI valem somente para o head exato. A integração por agente só ocorre com autorização específica do Muse para PR/head/base exatos e revalidação imediata; nunca há push direto em `main`. Os limites não delegados permanecem inalterados.
