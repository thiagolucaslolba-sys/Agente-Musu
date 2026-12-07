# Fila oficial — Agente Muso

Esta é a única fila oficial do projeto. Trabalhar na primeira tarefa pendente e desbloqueada. Uma tarefa por ciclo.

Estados:
- `[ ]` pendente
- `[~]` em andamento
- `[x]` concluída com evidência
- `[!]` bloqueada; explicar o motivo

## Fundação da central

- [x] Criar o repositório e estabelecer este documento como fila oficial.
- [x] Definir regras de autonomia, aprovações e segurança.
- [x] Criar núcleo Python determinístico para cadastrar, listar, selecionar e concluir tarefas. (evidência: `src/muso/queue.py`, commit `38f7047`; sete testes passaram)
- [x] Criar testes automatizados para o núcleo de tarefas. (evidência: `tests/test_queue.py`, commit `a9e81e1`; GitHub Actions run `47928021122` concluído com sucesso)
- [x] Criar interface de terminal simples: status, listar, adicionar, iniciar, bloquear e concluir tarefa. (evidência: src/muso/cli.py, commit 39a86bd; nove testes no CI)
- [x] Fazer o primeiro ciclo completo sem API externa. (evidência: CLI add → next → complete → status/list, executado localmente sem chave ou API)

## Inteligência e integração

- [x] Definir interface abstrata para provedores de IA, sem acoplar o núcleo a um fornecedor. (evidência: src/muso/providers/base.py e tests/test_providers.py; CI run 47928599417 success; 13 testes no total)
- [x] Pesquisar e documentar opções gratuitas, limites e privacidade antes de implementar. (evidência: CENTRAL/PROVIDERS.md, fontes oficiais consultadas em 2026-12-07; Groq Free recomendado para piloto controlado, sem chave ou chamadas ativas.)
- [x] Implementar adaptador Groq com chamadas reais desativadas por padrão, transporte simulado e sem dependências adicionais. (evidência: src/muso/providers/groq.py; tests/test_groq_provider.py; GitHub Actions run 47930581432 (success; 23 testes))
- [x] Adicionar comando muso ask com opção explícita de habilitação e limite local de saída. (evidência: src/muso/cli.py; tests/test_cli_groq.py; GitHub Actions run 47930581432 (success; 23 testes))
- [!] Primeira chamada real: aguarda novo diagnóstico HTTP 403 no Termux após `git pull`, ou ajuste das permissões do modelo no Console Groq. Não colar chave no chat nem no repositório.
- [x] Melhorar diagnóstico dos erros HTTP 401/403 sem expor credenciais. (evidência: códigos/mensagens Groq extraídos com redação de chave; testes simulados; Actions run 47932398832 success)
- [ ] Criar formato de prompt e resposta estruturados com validação estrita.
- [ ] Adicionar orçamento de tokens/execuções e limite de tentativas.

## Segurança e evolução

- [ ] Separar geração de código de execução de código.
- [ ] Projetar ambiente de testes isolado, sem segredos e com permissões mínimas.
- [ ] Criar revisão de diff e aprovação explícita antes de mudanças no próprio agente.
- [ ] Registrar memória útil, curta, datada e ligada a evidências.
- [ ] Criar relatório de execução e histórico por tarefa.

## Critérios para marcar uma tarefa como concluída

1. A alteração está no repositório.
2. O teste relevante passou no GitHub Actions ou em ambiente de validação documentado.
3. O diff foi revisado.
4. A evidência está registrada.
5. Não houve gasto nem ampliação de permissões não autorizada.

Não apagar itens concluídos. Registrar novas tarefas no final.
