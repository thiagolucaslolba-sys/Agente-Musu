# Roadmap de implantação do THIAGO-OS

## Fase 0 — Fundação documental (esta PR)
- [x] Definir propósito, princípios e limites.
- [x] Registrar os oito repositórios visíveis.
- [x] Definir papéis independentes de modelo.
- [x] Definir fluxo de tarefa e continuidade sem tokens.
- [ ] Revisão independente e CI desta PR.

## Fase 1 — Portfólio confiável
- [ ] Auditar README, branches, PRs, issues e workflows de cada repositório.
- [ ] Criar um registro canônico de objetivos, entregáveis, riscos e estado.
- [ ] Resolver duplicidades e dependências entre projetos.
- [ ] Importar tarefas relevantes sem duplicar filas existentes.
- [ ] Criar um relatório de saúde que leia os repositórios sem modificá-los.

## Fase 2 — Central operacional
- [ ] Definir esquema versionado para projetos, tarefas, agentes, evidências e eventos.
- [ ] Construir painel web somente leitura primeiro.
- [ ] Exibir estado real do GitHub: PRs, CI, issues, últimos commits e bloqueios.
- [ ] Manter trilha de auditoria e links para evidências originais.
- [ ] Não exigir banco pago nem API de modelo para leitura do painel.

## Fase 3 — Orquestração substituível
- [ ] Separar contratos de agente dos adaptadores de provedores.
- [ ] Implementar adaptadores opcionais (local e APIs gratuitas quando disponíveis).
- [ ] Implementar limites, timeout, circuit breaker e estado persistente.
- [ ] Permitir execução determinística sem modelo.
- [ ] Implementar despacho manual primeiro; agendamento somente após prova e autorização.

## Fase 4 — Matheus como projeto piloto
- [ ] Auditar PRs #1/#2, issues #3/#4 e branches atuais.
- [ ] Separar backlog: portal/editor de vídeo e jogo 3D.
- [ ] Definir uma fatia jogável mínima para o jogo 3D, com critérios objetivos.
- [ ] Corrigir primeiro os bloqueadores reproduzíveis, sem regressão no portal.
- [ ] Testar local/CI e Preview autenticado; produção somente com autorização.

## Fase 5 — Expansão
- [ ] Incorporar Agente A e Ponte como adaptadores/transportes, não como fontes concorrentes de verdade.
- [ ] Integrar ViralRadar, Eloísa e demais projetos por etapas.
- [ ] Avaliar execução local com hardware disponível e custo energético aceitável.
- [ ] Medir entregas concluídas, tempo bloqueado, regressões e consumo real.

## Critério de sucesso
A indisponibilidade de qualquer modelo não pode apagar contexto, perder tarefas ou impedir leitura do estado. A operação deve sempre indicar o que está concluído, o que está bloqueado, qual evidência sustenta isso e qual é a próxima ação segura.
