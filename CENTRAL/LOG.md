# Diário operacional — Agente Muso

## 2026-12-07 — Fundação e primeiro ciclo

### Central
- Criados README, painel operacional, fila oficial e registro de decisões.
- Criado o formulário GitHub Issue para novas tarefas.
- Criada a Issue principal #2: https://github.com/thiagolucaslolba-sys/Agente-Musu/issues/2
- Criado workflow de CI com permissões de leitura e execução de testes.

### Núcleo Python
- Implementada fila JSON sem dependências externas: src/muso/queue.py.
- Implementados cadastro, listagem, seleção, conclusão, bloqueio e persistência atômica.
- Testes: 7 passaram.
- Evidência CI: run 47928021122 (success).
- Commit principal de testes: a9e81e1b38c0018b7fc06fac65c8dcd9cf8c37ad.

### Interface de comando
- Implementado CLI python -m muso: status, list, add, next, complete e block.
- Testes totais: 9 passaram.
- Evidência CI: run 47928258658 (success).
- Commit de testes do CLI: 39a86bd8fb0bd1a99cc3d6c7f7f11692207ba658.
- Ciclo local add → next → complete → status/list executado com sucesso, sem chave de API ou chamada externa.

### Próxima etapa
- Definir uma interface de provedor de IA independente de fornecedor, sem ativar API nem inserir credenciais.
- Depois pesquisar opções gratuitas, limites e privacidade antes de qualquer integração.

### Contrato de provedores
- Criados GenerationRequest, GenerationResult, AIProvider e ProviderRegistry em src/muso/providers/.
- Contrato sem chamadas de rede, leitura de credenciais ou consumo de API.
- Testes totais: 13 passaram.
- Evidência CI: run 47928599417 (success).
- Commit dos testes: 1e6f36fb5bb1573fec6b278f20472a7af86038fc.
- Próxima tarefa: pesquisar opções gratuitas, limites e privacidade; não implementar chamada de API ainda.


## 2026-12-07 — Avaliação de provedores gratuitos
- Consultadas documentações oficiais de Groq, OpenRouter, Gemini API, Cloudflare Workers AI e GitHub Models.
- Criado CENTRAL/PROVIDERS.md com comparação, riscos, fontes e condições de segurança.
- Recomendação: Groq Free como primeiro candidato, ainda não integrado.
- Gemini Free não recomendado para dados privados porque a tabela de preços informa uso de conteúdo para melhoria de produtos.
- OpenRouter :free é alternativa para protótipos com dados públicos/sintéticos; variantes :free têm limite publicado de 50 requests/dia.
- Cloudflare Workers AI tem franquia de 10.000 Neurons/dia; upgrade pode gerar cobrança.
- GitHub Models descartado: serviço aposentado em 30/07/2026.
- Nenhuma chave criada e nenhuma chamada de API realizada.
- Próxima tarefa: implementar adaptador Groq com chamadas desativadas por padrão e testes simulados; credencial e teste real permanecem bloqueados até autorização.


## 2026-12-07 — Adaptador Groq e primeiro comando de IA
- Implementado src/muso/providers/groq.py com urllib da biblioteca padrão; nenhuma nova dependência.
- Chamada desativada por padrão; habilitação explícita por MUSO_GROQ_ENABLED=1 e GROQ_API_KEY.
- Modelo padrão configurado: openai/gpt-oss-20b (confirmar modelo ativo e limites no painel da organização).
- Limite local de 2.048 tokens de saída, timeout padrão de 20 segundos e sem retries automáticos.
- Tratamento de 401/403, 429, timeout, falhas HTTP e resposta inválida sem imprimir segredo ou corpo de resposta.
- Testes simulados adicionados em tests/test_groq_provider.py; não realizam chamadas externas.
- Comando CLI muso ask criado, com limite padrão de 512 tokens.
- Teste de CLI usa provedor falso; nenhuma chave real nem chamada de API usada no CI.
- Guia de configuração do Termux criado em CENTRAL/GROQ_SETUP.md.
- Aguardando evidência final dos últimos testes GitHub Actions; primeira chamada real fica dependente da execução manual segura do smoke test por Thiago.


## 2026-12-07 — Validação do adaptador Groq
- GitHub Actions run 47930581432 concluído com success.
- Saída de pytest: 23 testes aprovados (23 pontos, sem falhas).
- O teste de CLI utilizou provedor falso; todos os testes do adaptador usaram transporte simulado.
- Nenhuma chamada real foi feita à API Groq.
- Primeiro smoke test fica pendente da execução segura por Thiago no Termux, conforme CENTRAL/GROQ_SETUP.md.


## 2026-12-07 — Diagnóstico do HTTP 403
- O usuário executou o smoke test no Termux e recebeu HTTP 403.
- A documentação Groq esclarece que 403 indica restrição de permissões; restrições de modelo podem existir no nível da organização e do projeto. Fontes: https://console.groq.com/docs/errors e https://console.groq.com/docs/model-permissions.
- O modelo openai/gpt-oss-20b existe no catálogo Groq; a existência do modelo não garante permissão no projeto do usuário.
- Melhorado src/muso/providers/groq.py: lê o corpo JSON de erro de forma limitada, mostra message/code e orienta para as telas corretas do Console.
- A mensagem remove a chave e padrões Bearer antes de exibir detalhes.
- Adicionados testes para model_permission_blocked_project e redação de chave.
- GitHub Actions run 47932398832: success; 25 testes passaram (linha de pytest: 25 pontos, sem falhas).
- Guia CENTRAL/GROQ_SETUP.md atualizado com diagnóstico e URLs de permissões.
- Nenhuma chamada adicional foi feita à API e nenhuma chave foi lida por esta equipe.
- Próximo passo operacional: atualizar o clone do Termux com git pull e repetir uma única chamada de 64 tokens para receber o código de erro específico. Se aparecer model_permission_blocked_org/project, ajustar apenas a permissão correspondente no Groq Console.
