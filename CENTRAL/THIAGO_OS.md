# THIAGO-OS — Central de Operações

## Propósito
Ser a fonte de verdade para objetivos, projetos, agentes, tarefas, decisões, evidências e limites operacionais de Thiago. A central coordena; os repositórios de cada projeto continuam sendo donos do próprio código.

## Princípios
- GitHub é o registro durável; conversas e provedores de IA são interfaces substituíveis.
- Custo zero por padrão. Nenhuma chamada paga, contratação, upgrade ou consumo faturável sem autorização explícita.
- Nenhum provedor/modelo é obrigatório. Falha ou esgotamento de cota não pode apagar estado nem bloquear tarefas determinísticas.
- Uma tarefa ativa por ciclo de execução, com escopo, responsável, critérios de aceite e evidência.
- Alterações de código por branch + PR; nunca push direto em main.
- Testes e revisão independente antes de merge. Merge permanece sujeito às regras de autorização vigentes de Thiago.
- Secrets nunca entram em código, documentação, prompts, issues ou logs.
- Deploy, produção, permissões, secrets, billing, cron ativo e integrações externas exigem autorização explícita.
- Agentes não afirmam execução/autonomia sem evidência operacional observável.

## Arquitetura de responsabilidades
- CENTRAL / Orquestrador: mantém visão global, prioriza objetivos, distribui tarefas e consolida evidências. Não depende de um modelo específico.
- EXECUTOR: implementa uma tarefa delimitada em branch, produz diff e testes.
- ANALISTA: investiga alternativas, riscos, dependências e critérios de aceite.
- QA: revisa independentemente o diff, reproduz testes e registra bloqueadores.
- PESQUISADOR: busca documentação, ferramentas e referências atuais.
- GESTOR: mantém registro de projetos, fila, prazos, bloqueios e relatórios.
- THIAGO: proprietário; decide prioridades, custos, credenciais, produção e ações reservadas.

Os papéis são contratos de trabalho, não exigem um modelo, conta ou processo de agente dedicado. Uma mesma IA pode desempenhar mais de um papel, desde que a revisão seja realmente independente.

## Fluxo padrão
1. Registrar objetivo e resultado verificável.
2. Escolher uma tarefa pequena e não ambígua.
3. Verificar estado atual do repositório e tarefas abertas.
4. Analisar antes de modificar.
5. Implementar em branch isolada.
6. Executar testes apropriados e registrar SHA/evidências.
7. Solicitar revisão independente.
8. Abrir/atualizar PR; não mesclar sem autorização aplicável.
9. Atualizar registro central e indicar próximo passo.

## Continuidade sem tokens
A fila, decisões, estado e evidências persistem em arquivos versionados. Provedores de IA são opcionais. Quando nenhum modelo estiver disponível, tarefas determinísticas, testes locais, CI e organização documental podem continuar; decisões que exigem julgamento ficam pendentes, sem simular execução.

## Estado desta entrega
Esta PR estabelece a camada documental inicial. Ela não cria ainda um painel web, um runtime de agentes, despacho automático, worker agendado ou integração entre repositórios.
