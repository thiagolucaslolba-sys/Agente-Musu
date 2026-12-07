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
- Ciclo local add → next → complete → status/list executado com sucesso, sem chave de API ou chamada externa.

### Contrato de provedores
- Criados GenerationRequest, GenerationResult, AIProvider e ProviderRegistry em src/muso/providers/.
- Contrato sem chamadas de rede, leitura de credenciais ou consumo de API.
- Testes totais: 13 passaram.
- Evidência CI: run 47928599417 (success).
- Commit dos testes: 1e6f36fb5bb1573fec6b278f20472a7af86038fc.

### Avaliação de provedores gratuitos
- Consultadas documentações oficiais de Groq, OpenRouter, Gemini API, Cloudflare Workers AI e GitHub Models.
- Criado CENTRAL/PROVIDERS.md com comparação, riscos, fontes e condições.
- Groq Free escolhido como primeiro candidato.
- Gemini Free identificado como útil para prompts públicos/sintéticos; o conteúdo do Free Tier pode ser usado para melhoria de produtos.
- OpenRouter :free é alternativa futura para dados públicos/sintéticos.
- GitHub Models descartado após aposentadoria em 30/07/2026.

### Adaptador Groq
- Implementado src/muso/providers/groq.py com urllib da biblioteca padrão.
- Chamada desativada por padrão; habilitação explícita por MUSO_GROQ_ENABLED=1 e GROQ_API_KEY.
- Modelo padrão: openai/gpt-oss-20b.
- Limite local de 2.048 tokens de saída, timeout padrão de 20 segundos e sem retries automáticos.
- Tratamento de erros HTTP sem exibir chave ou corpo sensível.
- Testes simulados em tests/test_groq_provider.py e CLI com provedor falso.
- GitHub Actions run 47930581432: success; 23 testes aprovados.
- Diagnóstico posterior: GET /models respondeu HTTP 200, listou openai/gpt-oss-20b, e a tela da organização mostrou o modelo permitido; geração continua retornando HTTP 403. Nenhuma inferência Groq bem-sucedida foi confirmada.

### Adaptador Gemini
- Implementado src/muso/providers/gemini.py usando a Interactions API do Google e apenas a biblioteca padrão do Python.
- Opt-in por MUSO_GEMINI_ENABLED=1; lê GEMINI_API_KEY ou GOOGLE_API_KEY somente após habilitação.
- Modelo padrão gemini-3.1-flash-lite; limite local 2.048 tokens; timeout 20 segundos; sem retries.
- Requisições enviam store=false para manter o uso sem estado/histórico no servidor.
- CLI passou a aceitar --provider groq ou --provider gemini, mantendo Groq como padrão.
- Adicionados testes simulados de transporte, limite de tokens, chave, privacidade, resposta, erro HTTP 429 e CLI.
- Commit: ab5632cd9c90760a91ce3c142e61dc885f238b5c.
- GitHub Actions run 47936703738: success; 35 testes aprovados (35 pontos na saída do pytest).
- CI não usou credenciais e nenhuma chamada real foi feita durante a implementação.
- Primeiro smoke test real, executado pelo fundador no Termux: resposta "Conexão Gemini confirmada." para uma instrução sintética com limite solicitado de 64 tokens.
- Resultado: autenticação, conectividade, modelo e adaptador Gemini confirmados ponta a ponta.
- A CLI imprime a resposta, mas ainda não imprime o uso de tokens retornado pela API; custo/consumo exato dessa chamada não foi medido na saída compartilhada.

### Próxima etapa
- Criar formato de prompt e resposta estruturados com validação estrita; o plano deve ser salvo como proposta e não executar comandos ou código por conta própria.
- Depois adicionar orçamento local de chamadas/tokens antes de qualquer coordenação com mais de um provedor.
