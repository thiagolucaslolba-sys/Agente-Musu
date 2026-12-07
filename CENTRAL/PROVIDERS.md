# Avaliação de provedores de IA gratuitos — Agente Muso

**Data da verificação:** 7 de dezembro de 2026  
**Objetivo:** selecionar um primeiro provedor de inferência para prototipagem, sem cobrança e sem expor informações privadas.

> Esta avaliação não autoriza criar credenciais, ativar faturamento, fazer upgrade, nem enviar dados reais. Limites, modelos e políticas podem mudar; revalidar na conta antes de cada integração.

## Critérios de escolha

1. Custo real de US$ 0 sem cadastrar método de pagamento ou habilitar cobrança.
2. Limites suficientes para um agente pessoal, mesmo que modestos.
3. Política de dados compatível com código privado.
4. API estável/documentada e integração independente do restante do Muso.
5. Possibilidade de interromper chamadas ao atingir limites, sem fallback pago.

## Comparação

| Opção | O que a documentação informa | Risco / limite | Avaliação |
|---|---|---|---|
| **Groq Free** | Plano Free com limites de requisições/tokens por modelo. Inferência não retida por padrão; há exceções de confiabilidade e abuso. ZDR pode ser habilitado nas configurações. | Logs temporários de entradas/saídas podem ocorrer por até 30 dias em situações excepcionais; dados retidos ficam em buckets GCP nos EUA. Fazer upgrade para Developer exige método de pagamento e ativa cobrança por uso. | **Primeiro candidato para teste controlado**, somente na camada Free, depois de conferir os limites exatos da organização. |
| **OpenRouter — modelos :free** | Variantes gratuitas custam US$ 0; API compatível com chat completions. A página informa 20 requisições/minuto e 50/dia para variantes `:free`. | Modelos/provedores e disponibilidade variam. A própria documentação explica que políticas de retenção dependem do provedor/modelo; não enviar código privado até validar a política específica. Comprar créditos aumenta limite; não fazer isso. | Boa alternativa de reserva para experiências com dados públicos. |
| **Gemini Developer API — Free** | A tabela oficial lista tokens de entrada/saída gratuitos em modelos elegíveis e limites reduzidos. | A tabela indica que o conteúdo do Free Tier é usado para melhorar os produtos do Google. Não é a escolha inicial para código privado, segredos ou dados pessoais. | Útil para testes com conteúdo público/sintético, não para a memória privada do Muso. |
| **Cloudflare Workers AI** | Plano Free inclui 10.000 Neurons por dia; no Free, exceder a franquia exige upgrade. | No Workers Paid, o consumo acima da franquia custa US$ 0,011 por 1.000 Neurons; alguns modelos exigem método de pagamento. | Candidato para uma fase posterior, quando houver controle explícito de faturamento e monitoramento. |
| **GitHub Models** | O GitHub anunciou aposentadoria em 30 de julho de 2026; playground, catálogo e API de inferência deixaram de estar disponíveis. | Não é mais uma opção para integração nova. | **Descartado.** |

## Fontes oficiais consultadas

- Groq — Rate limits: https://console.groq.com/docs/rate-limits
- Groq — Your Data in GroqCloud: https://console.groq.com/docs/your-data
- Groq — Billing FAQs: https://console.groq.com/docs/billing-faqs
- Groq — Quickstart/API key: https://console.groq.com/docs/quickstart
- OpenRouter — Free models: https://openrouter.ai/collections/free-models
- OpenRouter — Pricing: https://openrouter.ai/pricing
- Google — Gemini API pricing: https://ai.google.dev/gemini-api/docs/pricing
- Cloudflare — Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- GitHub — GitHub Models retired: https://github.blog/changelog/2026-07-30-github-models-is-now-retired/

## Recomendação

Fazer um piloto com **Groq Free**, sem ativar Developer Tier e sem método de pagamento. Antes do primeiro request:

1. Confirmar que a conta está no Free Plan e conferir os limites atuais no painel da organização.
2. Criar uma chave somente depois de autorização do fundador; guardá-la em secret do ambiente, nunca no repositório, Issue ou conversa.
3. Usar somente prompts sintéticos e código público no primeiro teste.
4. Ativar Zero Data Retention, se a opção estiver disponível na organização, e revisar as condições.
5. Configurar allowlist de modelo, timeout, limite diário local, limite de tokens e bloqueio total quando faltar configuração.
6. Não criar fallback automático para provedor pago.
7. Registrar uso e respostas sem gravar conteúdo sensível nos logs.

## Decisão operacional

Groq Free fica como **candidato recomendado**, não como integração ativa. Nenhuma chamada foi feita e nenhuma chave foi criada. A implementação só deve acontecer com chamadas desativadas por padrão e testes simulados; o teste real depende da autorização e da configuração manual do secret.

