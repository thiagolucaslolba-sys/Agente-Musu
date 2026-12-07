# Configuração segura do Gemini — Agente Muso

## Situação

O adaptador Gemini está implementado e desativado por padrão. Ele usa a Interactions API do Google, sem instalar pacotes adicionais. Os testes usam transporte simulado e não fazem chamadas externas.

## Configuração

O adaptador aceita qualquer uma destas variáveis de ambiente para a chave que já está guardada localmente no Termux:

- `GEMINI_API_KEY`
- `GOOGLE_API_KEY`

A chamada só é habilitada quando `MUSO_GEMINI_ENABLED=1`. A chave só é lida depois dessa habilitação. Não cole a chave no chat, no repositório, em Issues ou em comandos que fiquem gravados no histórico.

## Primeiro teste no Termux

Como a chave já foi configurada no Termux, não é necessário colá-la de novo. Na pasta do repositório, execute:

```bash
git pull
export MUSO_GEMINI_ENABLED=1
PYTHONPATH=src python -m muso ask --provider gemini "Responda apenas: conexão Gemini confirmada." --max-output-tokens 64
```

Esse teste usa um prompt sintético, seleciona apenas Gemini e limita a saída a 64 tokens. Pode consumir a cota gratuita do projeto. O resultado esperado é uma resposta curta.

Se o comando informar que a chave não foi configurada, a variável atual pode ter outro nome. Não envie o valor da chave; confira apenas se `GEMINI_API_KEY` ou `GOOGLE_API_KEY` está definida.

Para conferir apenas a presença da variável sem mostrar seu conteúdo:

```bash
python -c "import os; print('Chave Gemini carregada:', bool(os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY')))"
```

Para desativar:

```bash
unset MUSO_GEMINI_ENABLED
```

## Configuração opcional

- Modelo padrão: `gemini-3.1-flash-lite`.
- Para selecionar outro modelo compatível, defina `GEMINI_MODEL`.
- Timeout padrão: 20 segundos.
- Limite local do adaptador: 2.048 tokens de saída.
- Limite padrão do CLI: 512 tokens.
- Não há retries automáticos.
- A chamada não é executada automaticamente pelo CI.

## Custo e privacidade

A página de preços do Google lista `gemini-3.1-flash-lite` com tokens de entrada e saída gratuitos no Free Tier, sujeito aos limites da conta e à disponibilidade do modelo. O Google também informa que o conteúdo enviado no Free Tier pode ser usado para melhorar seus produtos.

O Muso envia `store=false` para evitar guardar a interação no histórico server-side, mas isso **não** desativa a política de uso de conteúdo do Free Tier. Por isso, use apenas prompts sintéticos ou dados públicos nesse plano. Não envie chaves, senhas, dados pessoais, código privado, documentos internos ou conteúdo confidencial.

Não adicione cartão, não ative plano pago e não configure fallback automático para serviços pagos.

## Documentação oficial

- Interactions API: https://ai.google.dev/gemini-api/docs/interactions-overview
- Referência de criação: https://ai.google.dev/api/interactions
- Modelos e preços: https://ai.google.dev/gemini-api/docs/pricing
- Gerenciamento de chaves: https://aistudio.google.com/apikey
