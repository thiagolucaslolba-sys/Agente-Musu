# Registro de decisões — Agente Muso

## D-001 — GitHub como fonte oficial
**Data:** 2026-12-07  
**Decisão:** manter código, fila, histórico e evidências no repositório Agente Muso.  
**Motivo:** acessível pelo celular e com histórico de alterações.

## D-002 — Custo zero como padrão
**Data:** 2026-12-07  
**Decisão:** não habilitar API paga, assinatura, crédito ou serviço com cobrança sem aprovação explícita de Thiago.

## D-003 — Núcleo independente de fornecedor
**Data:** 2026-12-07  
**Decisão:** construir primeiro a fila e as funções centrais em Python sem dependência de API de IA. Provedores serão adaptadores separados.

## D-004 — Não executar código arbitrário de IA
**Data:** 2026-12-07  
**Decisão:** bloquear execução automática de código gerado até existir ambiente isolado, sem segredos, com permissões mínimas, timeout e revisão.

## D-005 — Mudanças pequenas e comprovadas
**Data:** 2026-12-07  
**Decisão:** uma tarefa por ciclo, testes e evidência antes de marcar como concluída.

## D-006 — Central recorrente
**Data:** 2026-12-07  
**Decisão:** usar a central do repositório como fonte de verdade e uma rotina recorrente de orquestração para avançar trabalho sem depender de novas mensagens do fundador. A frequência e o sucesso de cada execução precisam ser observados; não prometer operação 24/7.

## D-007 — Contrato neutro de provedores
**Data:** 2026-12-07  
**Decisão:** manter o núcleo independente de fornecedor por meio de GenerationRequest, GenerationResult, AIProvider e ProviderRegistry. Nenhum provedor concreto é ativado sem verificação de custo, privacidade e aprovação quando exigir credenciais.
