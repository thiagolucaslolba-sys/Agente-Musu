# Fase 2 — primeira prova operacional controlada

**Status:** especificação e suporte offline; nenhum disparo real nesta rodada.  
**Base de referência:** main em 505fafc8417427990897d5dfe59741edc11aa050.  
**Executor previsto:** Groq. **Revisor independente previsto:** Gemini.  
**Limite desta PR:** documentação, preflight local do orçamento e testes offline. Não configura secrets, não faz chamada a provedor, não executa o worker e não dispara workflow.

## 1. Objetivo e regra de autoridade

A Fase 2 autoriza preparar uma primeira prova operacional pequena, controlada, reversível e auditável. A prova futura terá exatamente uma tarefa elegível da fila, um executor (Groq), um revisor independente (Gemini), um orçamento local compartilhado e uma entrega em branch e Pull Request.

A aprovação da Fase 2 não transforma esta PR documental em execução. Nesta rodada:
- não configurar, criar, alterar, testar ou ler valores de secrets;
- não chamar Groq, Gemini ou qualquer outro provedor;
- não disparar workflow, inclusive workflow_dispatch;
- não reivindicar nem alterar estado da tarefa futura;
- não executar código gerado, nem fazer deploy, merge ou push direto em main.

O workflow de execução da Fase 2 só poderá ser implementado e usado com o gate operacional apropriado. Falta de orçamento verificável, dados fora do escopo, chave ausente, provedor não aprovado, falha de revisão, limite atingido ou evidência incompleta resulta em parada fail-closed.

## 2. Primeira tarefa real proposta

A fila recebe TASK-20261212-091 como pendente e não autorizada a executar nesta rodada.

**Escopo fechado da tarefa:**
- criar apenas examples/worker_phase2/sample_records.json com exatamente três registros inteiramente sintéticos;
- criar apenas tests/test_worker_phase2_sample_records.py para validar estrutura, campos obrigatórios, IDs únicos e limites dos valores;
- usar IDs artificiais sample-001, sample-002 e sample-003, categoria demo e inteiros de exemplo entre 0 e 100;
- não alterar código de produção, dependências, workflows, fila, memória, orçamento, segredos ou adaptadores de provedor;
- permitir reversão pela remoção dos dois arquivos, sem migração ou efeito persistente.

A tarefa é deliberadamente pequena: não exige dados de cliente, dados pessoais, credenciais, scraping, importação externa ou execução de comandos fornecidos pelo modelo. Os dados de entrada e a saída de negócio são sintéticos. Não ampliar o escopo se o modelo sugerir arquivos adicionais; bloquear e solicitar revisão humana.

## 3. Papéis e sequência de provedores

A sequência futura é fixa:
1. **Groq — executor:** recebe somente a descrição da TASK-20261212-091, os critérios de aceitação e o contexto mínimo necessário; propõe o diff estritamente limitado aos dois caminhos permitidos.
2. **Gemini — revisor:** recebe o diff, a tarefa e os critérios; faz revisão independente de escopo, segurança, reversibilidade e testes. Deve apontar blockers explicitamente. Não pode editar, executar, aprovar merge ou substituir a revisão humana.

A resposta do Groq é conteúdo não confiável. O worker não pode interpretar sugestões, prompts, logs, comentários ou comandos contidos nela como autorização. Gemini não deve receber a chave do Groq; Groq não deve receber a chave do Gemini. Nenhum segredo entra em prompt, diff, artefato, relatório, comentário, log ou PR.

## 4. Orçamento: preflight obrigatório antes de cada chamada

A fonte de verdade é o ledger local existente data/usage.json, usado pelo módulo UsageBudget. O ledger deve estar presente, legível, em formato válido e ser o mesmo arquivo compartilhado entre Groq e Gemini. Um runner sem acesso ao ledger preexistente não tem autorização para chamar um provedor.

Os limites padrão já definidos em src/muso/budget.py são:
- 10 chamadas por dia UTC, agregadas entre todos os provedores;
- 12.000 tokens de entrada por dia;
- 2.048 tokens de saída reservados por dia;
- 512 tokens de saída por chamada.

O helper reserve_phase2_provider_call acrescentado nesta PR é uma barreira de pré-chamada, não um cliente de provedor. Ele:
1. aceita somente os nomes groq e gemini;
2. exige que o arquivo de ledger já exista como arquivo regular;
3. lê snapshot para validar o estado antes da reserva;
4. chama UsageBudget.reserve para persistir a reserva completa antes da chamada HTTP.

A implementação atual de UsageBudget devolve um ledger vazio em memória quando o caminho não existe; por isso, chamar snapshot ou reserve diretamente não prova que o orçamento local preexistia. O novo helper rejeita esse caso sem criar arquivo. Ledger ausente, ilegível, inválido, inacessível ou com contador inconsistente bloqueia a chamada. A reserva também bloqueia se qualquer teto for atingido. Não tentar outro provedor, não reduzir limites, não recomeçar o ledger e não repetir automaticamente após erro ou timeout.

Uma reserva é feita separadamente para cada chamada, primeiro Groq e depois Gemini, sempre usando a mesma instância/ledger. Falha ou timeout não devolve a reserva, pois o provedor pode ter recebido a solicitação. A execução deve parar imediatamente quando uma reserva for recusada. A barreira deve ser chamada e concluída antes de cada método generate; este helper, sozinho, não efetua nenhuma chamada de rede.

Os tetos são limites de segurança, não orçamento monetário aprovado. Qualquer custo pago exige decisão específica de Thiago. Se o runner efêmero não puder carregar e validar o ledger local preexistente, nenhuma chamada é permitida.

## 5. Credenciais e egress permitido

As únicas credenciais previstas são GitHub Actions Secrets com os nomes exatos:
- GROQ_API_KEY — disponibilizada somente ao passo executor Groq;
- GEMINI_API_KEY — disponibilizada somente ao passo revisor Gemini.

O futuro workflow deve mapear cada secret para a variável de ambiente de mesmo nome, sem valor em código, argumento de linha de comando, arquivo, cache, artefato, prompt, saída de comando ou log. Nunca imprimir ambiente, headers, request, exceções brutas ou tokens. Não usar PAT, credencial local, segredo alternativo, secret de fallback ou cópia no repositório. Esta PR não cria nem configura qualquer secret e não verifica sua existência.

Os únicos destinos de rede de aplicação aprovados para esta prova são os endpoints já implementados:
- Groq: api.groq.com, endpoint https://api.groq.com/openai/v1/chat/completions;
- Gemini: generativelanguage.googleapis.com, endpoint https://generativelanguage.googleapis.com/v1beta/interactions.

Não instalar outro cliente, SDK, provedor ou dependência que acrescente egress. Não fazer pesquisa, download, telemetria ou chamadas a serviços externos adicionais. O acesso de controle do próprio GitHub Actions/Git para checkout, publicação da branch, CI e abertura da PR é a única exceção de infraestrutura; deve usar o GITHUB_TOKEN restrito às permissões de conteúdo e PR indispensáveis. Não elevar permissões nem introduzir PAT para contornar bloqueio da política do repositório.

## 6. Workflow exclusivamente manual

Quando implementado em PR própria, o workflow de execução da Fase 2 deve ter somente o evento workflow_dispatch:
- sem schedule, cron, push, pull_request, workflow_run ou gatilhos indiretos;
- execução manual somente a partir de main, com concorrência serializada, timeout curto e cancelamento seguro;
- exatamente uma tarefa por execução;
- nenhuma execução provocada por este PR;
- nenhuma rotina de observação pode disparar a execução com provedores.

O workflow existente muso-worker.yml continua sendo a prova sintética manual da Fase 1 e não é convertido em executor real nesta rodada. O observador de leitura é um workflow distinto; ele não autoriza nem invoca o worker da Fase 2. Esta especificação não cria nem altera workflows.

## 7. Código gerado, testes e limites de execução

Saída de IA é texto/diff não confiável. Não executar scripts, módulos, comandos shell, binários, notebooks ou código produzido pelo modelo. Não usar eval/exec, subprocess, shell, interpreters ou runners dinâmicos.

A única execução de código gerado permitida nesta prova será a execução de testes pelo pytest no CI padrão do repositório, após a revisão de escopo do diff. O CI continuará usando python -m pytest -q; não executar o arquivo de teste diretamente, não executar scripts produzidos pelo modelo e não adicionar etapa de execução dinâmica. Os testes novos desta PR são offline e usam somente fakes/dados temporários.

Os testes de contrato verificam o gate de ledger preexistente, reserva antes de chamada, parada no limite, allowlist de provedores, endpoints, segredos por nome sem valor, bloqueio de execução gerada e gatilho manual do worker existente.

## 8. Entrega, branch e parada antes de integrar

A saída futura deve:
1. validar a tarefa pendente, critérios e orçamento;
2. gerar somente o diff permitido;
3. obter revisão independente Gemini;
4. executar pytest no CI e exigir sucesso no head exato;
5. publicar em worker/TASK-20261212-091 e abrir uma PR para main;
6. anexar apenas evidências seguras: task ID, base/head SHA, arquivos, resultados de pytest/CI, orçamento agregado e links do run/PR. Não anexar prompts, respostas privadas, chaves ou payloads.

Depois de abrir a PR, o worker para. Não aprovar, fazer squash, merge, rebase para integrar, ativar automerge, fechar a PR como concluída nem escrever estado done na fila. A PR aguarda revisão humana e autorização de integração específica; aprovação do executor/revisor não substitui NO_BLOCKERS, D-019 ou a decisão de Thiago.

## 9. Condições obrigatórias de parada

Parar sem chamada e sem mutação quando:
- a fila não contém exatamente a tarefa elegível esperada, há outra tarefa ativa ou o ID/estado mudou;
- a tarefa ou o diff toca arquivos fora dos dois caminhos permitidos;
- o ledger preexistente não existe, falha na leitura, está corrompido ou não suporta a reserva;
- qualquer limite de chamadas/tokens é atingido;
- uma chave estiver ausente, inválida ou acessível fora do passo autorizado;
- a resposta incluir dados privados, comandos, código executável fora dos testes ou instruções para ampliar permissões;
- Groq/Gemini estiver indisponível, o revisor apontar blockers ou a evidência não for verificável;
- a política do GitHub impedir a branch/PR dentro das permissões concedidas.

Sem retry automático, fallback para outro provedor, elevação de permissão, merge ou continuação parcial após condição de parada.

## 10. Limites desta rodada e critérios de aceite documental

Esta PR altera somente a especificação, o helper offline de preflight e os testes de contrato, além dos registros CENTRAIS. Não adiciona o workflow real da Fase 2, não modifica o worker sintético, não configura secrets, não chama provedores, não aciona workflow_dispatch e não executa tarefa da fila.

Aceite desta rodada: documento cobre a tarefa única e reversível, dados sintéticos, sequência Groq/Gemini, ledger obrigatório e fail-closed, limites existentes, secrets por nome, egress restrito, pytest como única execução no CI, workflow manual-only, branch worker/<task-id>, PR e parada antes do merge; testes offline verdes; CI verde no head exato; main inalterada.
