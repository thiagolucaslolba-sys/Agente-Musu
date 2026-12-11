# Avaliação de provedores de IA gratuitos — Agente Muso

**Data da verificação:** 7 de dezembro de 2026  
**Objetivo:** usar provedores com cotas Free de forma controlada, sem custo pago e sem expor informações privadas.

> Esta avaliação não autoriza ativar faturamento, fazer upgrade nem ultrapassar cotas gratuitas. Limites, modelos e políticas podem mudar; revalidar na conta antes de cada integração.

## Critérios de escolha

1. Custo real de US$ 0 dentro da cota Free, sem cadastrar método de pagamento ou habilitar cobrança.
2. Limites suficientes para um agente pessoal, mesmo que modestos.
3. Política de dados compatível com o tipo de conteúdo enviado.
4. API documentada e integração independente do restante do Muso.
5. Possibilidade de interromper chamadas ao atingir limites, sem fallback pago.

## Comparação

| Opção | O que a documentação informa | Risco / limite | Avaliação |
|---|---|---|---|
| **Groq Free** | O reteste local Windows relatado em 2026-12-11 confirmou HTTP 200 e `CONEXAO_GROQ_OK` após o patch de User-Agent; a validação posterior de colaboração sintética usou `openai/gpt-oss-20b` e retornou `COLAB_OK`. | Evidência sanitizada recebida do Muse, não reproduzida nesta sessão. Billing/cota Groq não foi auditado; não afirmar custo zero. | Adaptador validado no relato local; chamadas reais continuam opt-in e devem respeitar orçamento e autorização específica. |
| **Gemini Developer API — Free** | A documentação lista modelos elegíveis com tokens de entrada e saída sem custo no Free Tier. O modelo padrão do Muso é `gemini-3.1-flash-lite`. | O Google informa que conteúdo do Free Tier pode ser usado para melhorar produtos. Limites por modelo e disponibilidade dependem do projeto. | Segundo provedor implementado; usar somente para prompts sintéticos ou conteúdo público, não para segredos, dados pessoais ou código privado. |
| **OpenRouter — modelos :free** | Variantes gratuitas custam US$ 0; API compatível com chat completions. A página informa 20 requisições/minuto e 50/dia para variantes `:free`. | Modelos/provedores e disponibilidade variam. Políticas de retenção dependem do provedor/modelo; não enviar código privado até validar a política específica. Comprar créditos aumenta limite; não fazer isso. | Alternativa futura para experiências com dados públicos. |
| **Cloudflare Workers AI** | Plano Free inclui 10.000 Neurons por dia; no Free, exceder a franquia exige upgrade. | No Workers Paid, o consumo acima da franquia custa US$ 0,011 por 1.000 Neurons; alguns modelos exigem método de pagamento. | Candidato para fase posterior, com controle de faturamento e monitoramento. |
| **GitHub Models** | O GitHub anunciou aposentadoria em 30 de julho de 2026; playground, catálogo e API de inferência deixaram de estar disponíveis. | Não é mais uma opção para integração nova. | Descartado. |

## Arquitetura dos adaptadores

- O núcleo usa `GenerationRequest`, `GenerationResult` e `AIProvider`; não depende de um fornecedor.
- Groq e Gemini ficam desativados por padrão e exigem opt-in individual.
- O CLI escolhe um provedor por chamada: `--provider groq` ou `--provider gemini`.
- Não há fallback automático nem chamada paralela aos dois provedores.
- Adaptadores usam apenas a biblioteca padrão do Python, timeout e limites locais; não repetem automaticamente chamadas com falha.
- Testes usam transporte simulado e nunca acessam as APIs reais.

## Gemini — configuração e privacidade

A integração usa a **Interactions API**, a interface recomendada pelo Google para novos projetos desde junho de 2026. O pedido envia `store=false` para não persistir a interação no histórico do servidor. Isso não muda a regra de uso de dados do Free Tier: o Google informa que o conteúdo pode ser usado para melhorar produtos. Por isso, usar apenas conteúdo sintético/público.

- Guia: [CENTRAL/GEMINI_SETUP.md](GEMINI_SETUP.md)
- API de Interactions: https://ai.google.dev/gemini-api/docs/interactions-overview
- Criar/gerenciar chave: https://aistudio.google.com/apikey
- Preços e uso de dados: https://ai.google.dev/gemini-api/docs/pricing

## Fontes oficiais consultadas

- Groq — Rate limits: https://console.groq.com/docs/rate-limits
- Groq — Your Data in GroqCloud: https://console.groq.com/docs/your-data
- Groq — Billing FAQs: https://console.groq.com/docs/billing-faqs
- Groq — Quickstart/API key: https://console.groq.com/docs/quickstart
- Groq — Model permissions: https://console.groq.com/docs/model-permissions
- Google — Gemini Interactions API: https://ai.google.dev/gemini-api/docs/interactions-overview
- Google — Gemini Interactions API reference: https://ai.google.dev/api/interactions
- Google — Gemini API pricing and data use: https://ai.google.dev/gemini-api/docs/pricing
- OpenRouter — Free models: https://openrouter.ai/collections/free-models
- OpenRouter — Pricing: https://openrouter.ai/pricing
- Cloudflare — Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- GitHub — GitHub Models retired: https://github.blog/changelog/2026-07-30-github-models-is-now-retired/

## Recomendação operacional

Manter os dois adaptadores disponíveis, mas escolher explicitamente um por chamada:

1. Groq Free continua como opção; não aumentar plano nem cadastrar cartão para contornar o 403.
2. Gemini Free fica como opção para testes sintéticos/públicos, considerando a política de dados do Free Tier.
3. Não fazer fallback automático nem chamar ambos a cada tarefa; primeiro implementar orçamento local de tokens e execuções.
4. Registrar o resultado real, modelo e uso retornado pelo provedor; nunca registrar chaves.
5. Não enviar segredos, dados pessoais ou código privado aos provedores externos.


## Observação operacional — validação Groq + Gemini em 2026-12-11

- Relatório local sanitizado: `collab-20261211T172133Z-3c6f45837c05`; execução única Windows reportada pelo Muse, sem reprodução nesta sessão.
- Groq `openai/gpt-oss-20b` respondeu; Gemini `gemini-3.1-flash-lite` realizou revisão independente. Ambos retornaram `COLAB_OK`. Uso reportado: Groq 148 entrada/213 saída; Gemini 127 entrada/252 saída; teto local por chamada 256 tokens.
- O projeto Gemini foi observado como “Teste sem custo financeiro”, com pré-pagamento não configurado. Isto é somente uma observação de configuração/Free Tier no momento relatado; não comprova ausência de qualquer cobrança ou custo financeiro zero. Revalidar billing antes de novas chamadas.
- A primeira tentativa Gemini falhou com HTTP 400 `API_KEY_INVALID` por texto extra no clipboard; após correção local da chave, diagnóstico direto retornou HTTP 200. Nenhuma chave foi compartilhada ou registrada.
- Execução com prompt sintético, sem `--save-content`, sem dados pessoais/privados; limite local de 4096 autorizado apenas para aquela execução. Não extrapolar essa autorização para outras chamadas.
- Referência: `CENTRAL/MEMORY.md`, registro M-20261211-005. Não usar dados privados ou segredos em provedores externos; sem fallback automático.
