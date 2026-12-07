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

## Primeira chamada no Termux / Linux

Abra uma sessão privada no terminal. Para não gravar a chave no histórico, leia-a silenciosamente:

```bash
printf "Cole sua chave Groq (entrada oculta): "
stty -echo
IFS= read -r GROQ_API_KEY
stty echo
printf "\\n"
export GROQ_API_KEY
export MUSO_GROQ_ENABLED=1
export GROQ_MODEL="openai/gpt-oss-20b"
```

Clone o repositório e faça uma chamada pequena:

```bash
git clone https://github.com/thiagolucaslolba-sys/Agente-Musu.git
cd Agente-Musu
PYTHONPATH=src python -m muso ask "Responda apenas: conexão Groq confirmada." --max-output-tokens 64
```

Esse comando faz uma chamada real à API e consome a cota gratuita da sua conta. O resultado esperado é uma confirmação curta. Não compartilhe a saída se ela contiver informações privadas. Para as próximas sessões do Termux, será necessário habilitar a variável e carregar a chave novamente, a menos que configure um mecanismo de segredo local seguro.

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


## Diagnóstico de HTTP 403

O HTTP 403 significa que a solicitação foi negada por permissões; não confirma sozinho que a chave está errada. O Groq pode restringir modelos no nível da organização ou do projeto, independentemente da chave existente.

1. Abra https://console.groq.com/settings/limits e confira se a organização usa a estratégia "Only Allow". Se usar, confirme que `openai/gpt-oss-20b` está permitido.
2. Selecione no Console o mesmo projeto associado à chave e abra https://console.groq.com/settings/project/limits. Confira a permissão do mesmo modelo.
3. Se a resposta informar `model_terms_required`, abra o modelo no Console e aceite os termos exigidos.
4. Não crie outra chave como primeira tentativa; primeiro verifique permissões do modelo e projeto.

A API do Groq documenta códigos específicos como `model_permission_blocked_org` e `model_permission_blocked_project`. A versão atual do adaptador mostra o código e a mensagem retornados, sem exibir a chave.

Fontes:
- https://console.groq.com/docs/model-permissions
- https://console.groq.com/docs/errors
