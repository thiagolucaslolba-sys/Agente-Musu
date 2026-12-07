# Central de Comando — Agente Muso

**Dono:** Thiago  
**Gerente de trabalho:** Muse (orquestração)  
**Projeto:** Agente Muso  
**Repositório oficial:** https://github.com/thiagolucaslolba-sys/Agente-Musu  
**Prioridade permanente:** custo zero, segurança, evidência e avanço incremental.

## 1. Para que serve

Este documento é o contrato operacional da central. Ele reduz a necessidade de o fundador repetir instruções: as tarefas, limites, decisões e resultados ficam registrados aqui e na fila oficial.

## 2. Equipe de IA

| Membro | Responsabilidade principal | Limite |
|---|---|---|
| Thiago | Fundador e aprovador | Aprova gastos, credenciais, permissões e decisões irreversíveis |
| Muse | Gerente e orquestrador | Organiza a fila, escolhe a próxima tarefa e consolida evidências |
| ChatGPT | Engenharia e execução | Implementa tarefas pequenas e testáveis |
| Claude | Arquitetura e revisão crítica | Usar apenas quando a complexidade ou o risco justificar |
| Gemini | Pesquisa e documentação | Preferir fontes oficiais; não enviar segredos |
| Grok | Tendências e pesquisa atual | Não é fonte única para decisões técnicas |

As IAs externas não têm acesso automático umas às outras. A central coordena o trabalho por arquivos, prompts, resultados e integrações realmente autorizadas.

## 3. Ciclo autônomo

Em cada ciclo de trabalho:

1. Ler este documento, a fila, as decisões e o estado mais recente do repositório.
2. Selecionar a primeira tarefa desbloqueada e de baixo risco.
3. Conferir dependências, impacto e critério de aceitação.
4. Implementar somente o escopo da tarefa.
5. Adicionar ou atualizar testes.
6. Conferir o diff e executar os testes disponíveis.
7. Registrar evidências, limitações e arquivos alterados.
8. Atualizar a fila.
9. Parar diante de gasto, credenciais, permissões, dados sensíveis, alteração irreversível ou mudança de rumo.

Um ciclo deve produzir uma melhoria pequena e verificável, não uma reescrita ampla.

## 4. Regras de autonomia

### Permitido sem aprovação individual
- Ler arquivos do repositório Agente Muso.
- Criar e alterar código/documentação dentro deste repositório.
- Adicionar testes sem efeitos colaterais.
- Corrigir falhas de lint e testes.
- Criar commits pequenos na branch principal quando todos os critérios de segurança forem atendidos.
- Abrir Issues e registrar bloqueios.
- Pesquisar ferramentas gratuitas e documentação oficial.

### Exige aprovação de Thiago
- Qualquer contratação, assinatura, crédito pago ou consumo de API.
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

## 7. Evidência e prestação de contas

Cada tarefa concluída precisa registrar:
- ID/nome da tarefa;
- resumo do que mudou;
- arquivos alterados;
- testes executados e resultado;
- commit/PR relacionado;
- limitações ainda conhecidas.

Se não houver evidência, o estado permanece **em validação**, não concluído.

## 8. Como o fundador interage

O fundador pode registrar uma nova solicitação:
- criando uma Issue no GitHub; ou
- adicionando uma tarefa ao fim de `CENTRAL/QUEUE.md`.

A rotina recorrente consulta, uma vez por hora, as Issues abertas com título iniciado por [TAREFA], em ordem de criação, ignorando a Issue #2 do painel. Depois consulta a fila interna. Ao concluir uma Issue, registra comentário com commit e testes e fecha a solicitação; se houver bloqueio, mantém aberta e explica o motivo.

A central não deve pedir confirmação para tarefas rotineiras já autorizadas. Deve solicitar aprovação somente nos limites definidos na seção 4.

## 9. Estado operacional

- Repositório: central, fila JSON, CLI e contrato neutro de provedores implementados.
- Validação: 13 testes aprovados no GitHub Actions (run 47928599417).
- Execução autônoma de código de IA: bloqueada até existir isolamento adequado.
- Integração Groq: adaptador opt-in implementado e testado; primeiro request real retornou HTTP 403. Diagnóstico melhorado; aguarda confirmar permissões do modelo no Console.
- Testes mais recentes: run 47932398832, success; 25 testes aprovados.
- Nenhuma chave é armazenada no repositório; nenhuma nova chamada real é executada pelo CI.
- Próximo passo: identificar código de permissão 403 e corrigir somente o acesso necessário.


## Groq: ativação controlada
- Adaptador opt-in em src/muso/providers/groq.py.
- Habilitação exige MUSO_GROQ_ENABLED=1 e GROQ_API_KEY.
- Testes devem usar transporte simulado; nunca fazer chamadas reais no CI.
- Comando python -m muso ask faz uma chamada real e consome cota; saída padrão limitada a 512 tokens.
- Chave não deve ser enviada ao chat ou commitada.
- Primeira chamada real deve ser feita manualmente pelo fundador no Termux, seguindo CENTRAL/GROQ_SETUP.md.
