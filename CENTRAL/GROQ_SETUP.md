# Configuração segura do Groq — Agente Muso

## Situação

O adaptador Groq está implementado, mas permanece desativado por padrão. Os testes usam transporte simulado e não fazem chamadas de rede.

## Credenciais

Nunca cole sua chave em código, Issues, commits, screenshots ou nesta conversa.

O código lê a chave apenas quando a integração está explicitamente habilitada:

- GROQ_API_KEY: chave secreta criada na sua conta Groq.
- MUSO_GROQ_ENABLED=1: opção explícita para permitir chamadas reais.
- GROQ_MODEL: modelo opcional; padrão atual do adaptador: openai/gpt-oss-20b.

Para manter custo e risco controlados, não habilite Developer Tier, não adicione cartão e não configure fallback pago. Confira os limites atuais no painel da sua organização antes de qualquer chamada real.

## Teste local no Termux / Linux

Abra uma sessão privada no terminal. Para não gravar a chave no histórico, leia-a silenciosamente:

```bash
read -s -p "Cole sua chave Groq: " GROQ_API_KEY
echo
export GROQ_API_KEY
export MUSO_GROQ_ENABLED=1
export GROQ_MODEL="openai/gpt-oss-20b"
```

O adaptador pode então ser construído com GroqProvider.from_environment(). Uma chamada feita por generate() consumirá a cota da sua conta. Não faça chamada real até decidir ativá-la.

Para desativar imediatamente:

```bash
unset MUSO_GROQ_ENABLED
unset GROQ_API_KEY
```

## GitHub Actions

Não adicione a chave aos arquivos do repositório. Se futuramente autorizarmos um teste de integração no GitHub Actions, crie um secret chamado GROQ_API_KEY em Settings → Secrets and variables → Actions. O workflow de testes atual não precisa da chave e nunca faz chamadas externas.

## Limites de segurança implementados

- Integração desativada por padrão.
- Chave lida somente se o adaptador for explicitamente habilitado.
- Requisição limitada a 2048 tokens de saída.
- Timeout de conexão limitado a 60 segundos (padrão 20).
- Nenhuma tentativa automática em erros HTTP, incluindo 429.
- Mensagens de erro não exibem chave nem corpo de resposta.
- Testes usam transporte simulado; nunca chamam a API real.
- Nenhuma chave é persistida em arquivo.

Consulte os limites exatos e a política de dados atuais:
- https://console.groq.com/docs/rate-limits
- https://console.groq.com/docs/your-data
- https://console.groq.com/docs/api-reference
