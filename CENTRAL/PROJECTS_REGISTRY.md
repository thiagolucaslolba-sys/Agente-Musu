# Registro de projetos — THIAGO-OS

Atualizado em 2026-12-13. Inventário inicial baseado nos repositórios visíveis na conexão GitHub. "Ativo" significa projeto existente, não execução autônoma em andamento.

| Projeto | Repositório | Prioridade | Estado conhecido / próximo passo |
|---|---|---:|---|
| Matheus — Video Studio e jogo 3D | thiagolucaslolba-sys/MateusVideoStudioAI | P0 | Portal/editor e jogo 3D coexistem no mesmo repositório. PRs #1 e #2 permanecem abertas em rascunho; Issue #3 registra bloqueador de acessibilidade em produção e Issue #4 registra comportamento intermitente de introdução/mídia. Próximo: auditar PRs/branches atuais e separar backlog do portal/editor e do jogo 3D, sem publicar nem mesclar automaticamente. |
| Agente Muso | thiagolucaslolba-sys/Agente-Musu | P0 | Possui CLI, memória, fila, orçamento, central local somente leitura e worker em fases controladas. PR #287 aberta na main durante este inventário. Próximo: preservar o runtime útil e evoluir para coordenação multi-repositório sem torná-lo dependente de provedor. |
| Agente A | thiagolucaslolba-sys/agente-a | P1 | Runtime baseado em eve. O repositório não prova que exista processo ativo/deployado. Próximo: auditoria de instruções, ferramentas, permissões, testes e operação real antes de qualquer ativação. |
| Ponte Muse–ChatGPT | thiagolucaslolba-sys/ponte-muse-chatgpt | P1 | Repositório dedicado ao protocolo e troca de tarefas/evidências. Próximo: verificar README, protocolo e estado das caixas de entrada; tratar como transporte, não como fonte primária de estado. |
| ViralRadar | thiagolucaslolba-sys/ViralRadar | P2 | Produto existente. Próximo: inventariar deployment, backlog e saúde antes de priorizar novas features. |
| ViralRadar HQ | thiagolucaslolba-sys/viralradar-hq. | P2 | Repositório separado do ViralRadar. Próximo: esclarecer fronteira entre HQ e produto principal e registrar deployments. |
| Eloísa — O Outro Lado | thiagolucaslolba-sys/eloisa-outro-lado. | P2 | Site/projeto existente. Próximo: inventariar estabilidade, Chat IA, pagamentos e backlog sem tocar em produção. |
| Cotação Inteligente | thiagolucaslolba-sys/cotacao-inteligente | P3 | Repositório encontrado; escopo e estado funcional ainda não auditados. |

## Regras do inventário
- Este registro não substitui README, issues, PRs nem evidências de cada projeto.
- Prioridades são uma proposta operacional inicial: P0 = foco imediato; P1 = infraestrutura de agentes; P2 = manutenção/evolução; P3 = inventário.
- Não inferir que um projeto está publicado, saudável ou sendo executado apenas por existir um repositório.
- Revalidar estado antes de iniciar cada tarefa.
- Repositórios adicionais, arquivos pessoais e projetos fora da conexão GitHub ainda precisam ser inventariados.
