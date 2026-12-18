# Plano de reaproveitamento do Agente Muso como infraestrutura

**Estado:** proposta técnica em retomada controlada  
**Data:** 2026-12-17  
**Autoridade:** Thiago, fundador  
**Escopo deste documento:** orientar evolução técnica; não autoriza chamadas pagas, credenciais, dispatch, execução de código gerado, deploy ou ativação de workers.

## 1. Decisão de direção

O Agente Muso deixa de ser tratado como gerente operacional ou agente gestor da THIAGO HQ. O repositório será preservado e avaliado como **infraestrutura técnica reutilizável para colaboração econômica entre agentes**.

A retirada do papel gerencial não significa apagar, arquivar ou abandonar o código. Não renomear nem excluir o repositório nesta fase.

## 2. Componentes existentes e aproveitamento

| Componente | Evidência no repositório | Reaproveitamento proposto | Limite atual |
|---|---|---|---|
| CLI `muso` | `src/muso/cli.py`, README | Interface local para inspeção, orçamento, planejamento e relatórios | Não é daemon, dispatcher nem runtime persistente |
| Fila oficial | `CENTRAL/QUEUE.md` | Registro canônico de trabalho do próprio projeto | Não é lida automaticamente pela CLI |
| TaskQueue local | `data/queue.json` e CLI | Estado auxiliar local | Não substitui a fila oficial nem autoriza execução |
| Memória | `CENTRAL/MEMORY.md` | Histórico curto com referências a evidências | Não é memória automática compartilhada entre agentes |
| Budget | `src/muso/budget.py` | Limites locais e ledger sem prompts/respostas | Ledger local sequencial; não é faturamento oficial nem quota do provedor |
| Provedores | `src/muso/providers/groq.py`, `gemini.py` | Adaptadores opt-in para experimentos autorizados | Chamadas desativadas por padrão; estado atual de credenciais/cotas não confirmado |
| Colaboração | CLI `collab` e relatórios | Handoff primário + revisão secundária com metadados | Até duas chamadas; colaboração real entre provedores não está comprovada no estado atual |
| Worker Fase 2 | `src/muso/worker_phase2.py` e workflow manual | Referência para execução restrita futura | TASK-091 permanece pendente; não executar nem repetir sem gates e autorização |
| Observador | `.github/workflows/muso-worker-observe.yml` | Diagnóstico somente leitura | Execuções recentes foram `skipped`; não comprova trabalho ou autonomia ativa |

## 3. Arquitetura-alvo

O Muso não será o chefe dos agentes. A arquitetura-alvo é:

```text
Thiago / Direção da empresa
          |
Claude (Diretor de Operações; coordenação estratégica)
          |
REGENTE (gestão da fila e acompanhamento operacional)
          |
Central compartilhada de tarefas, memória e evidências
          |
  +-------+---------+---------+
  |                 |         |
Pesquisa         Engenharia  Análise
  |                 |         |
  +-----------------+---------+
                    |
              Auditor / QA
                    |
             Entregas verificadas
```

O papel de cada serviço/agente depende de integração real e ACK verificável. Documentação de papéis não prova que um agente está conectado ou executando.

**Papel futuro do Muso:** fornecer componentes reutilizáveis (CLI, orçamento, formatos de tarefa, relatórios e adaptadores) por meio de contratos explícitos. Não assumir coordenação empresarial, autoridade de aprovação ou execução 24/7.

## 4. Regras econômicas

1. Reutilizar o código existente antes de adicionar frameworks ou serviços.
2. Um executor por vez no primeiro piloto.
3. Não duplicar histórico: armazenar contexto e resultados na central; passar ao agente seguinte apenas o resumo e os artefatos necessários.
4. Usar scripts determinísticos antes de chamadas de IA.
5. Usar o auditor somente quando o risco/valor justificar uma chamada adicional.
6. Não fazer retries automáticos de chamadas de provedores.
7. Manter os limites locais do ledger e declarar que são estimativas/controles locais, não medição oficial de cobrança.
8. Não habilitar provedores, criar secrets, comprar créditos ou aumentar limites sem aprovação explícita de Thiago.
9. Medir custo total por entrega aceita, não apenas tokens do agente coordenador.

## 5. Fases de retomada

### Fase A — Governança e inventário (este ciclo)
- Corrigir a documentação que ainda apresenta Muse como gestor.
- Preservar D-019, fila única e PR-only.
- Registrar o novo propósito técnico do repositório.
- Não alterar workflows, credenciais ou runtime.

### Fase B — Prova offline de reutilização
- Executar apenas testes offline já existentes para CLI, orçamento, planejamento, relatório e colaboração simulada.
- Confirmar comportamento sem chaves, sem rede e sem gravação inesperada.
- Registrar resultados e limitações em PR própria.
- Não disparar TASK-091 nem chamar Groq/Gemini.

### Fase C — Contrato de handoff
- Definir schema mínimo de tarefa/entrega: id, objetivo, responsável, contexto mínimo, status, artefato, evidência, bloqueio, custo estimado.
- Verificar se os relatórios existentes podem ser adaptados sem duplicar a fila oficial.
- Fazer teste offline de ponta a ponta entre dois papéis simulados.

### Fase D — Integração controlada
- Somente após revisão de segurança, autorização específica e confirmação de cota gratuita: avaliar uma chamada sintética com um provedor.
- Uma chamada por ciclo; sem paralelismo e sem fallback.
- Auditoria independente antes de qualquer ampliação.
- A prova real da TASK-091 permanece separada e não é autorizada por este plano.

## 6. Critérios de sucesso

- Documentação não atribui gestão ao Muso/Muse.
- A fila oficial permanece única.
- O orçamento bloqueia antes da rede e não registra conteúdo sensível.
- O fluxo offline conclui uma tarefa sintética com artefato e evidência.
- O consumo total pode ser comparado com execução feita apenas pelo coordenador.
- Nenhuma ação não autorizada, chamada paga, execução de código gerado ou alteração em produção ocorre.

## 7. Bloqueios e decisões reservadas

- Estado atual das chaves/cotas Groq e Gemini: **não verificado nesta retomada**.
- Execução real da TASK-091: **pendente e não autorizada por este plano**.
- Worker contínuo/schedule: **não autorizado**.
- Criação de agentes externos, contas, billing ou permissões: **não autorizado**.
- Merge: sujeito ao gate D-019 e à revisão/CI no SHA exato.

## 8. Próxima tarefa

Executar a Fase B como uma prova estritamente offline, sem rede e sem credenciais, em uma tarefa por ciclo. Se o ambiente de execução não estiver disponível, registrar a limitação em vez de declarar os testes executados.
