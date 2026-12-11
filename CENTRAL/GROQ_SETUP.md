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

O HTTP 403 significa que a solicitação foi negada por uma regra de permissão ou política; não confirma sozinho que a chave está errada. O Groq documenta que permissões de modelo podem ser aplicadas à organização e ao projeto. As regras da organização prevalecem e as restrições valem independentemente da chave utilizada.

### Comparar com a integração Groq do site Eloísa

Como o Groq já funciona no site Eloísa, a primeira hipótese a verificar no Muso é a diferença entre **modelo**, **chave** e **projeto** usados pelas duas aplicações.

1. Consulte no código/configuração do backend da Eloísa o identificador exato do modelo (por exemplo, o valor da variável GROQ_MODEL ou do campo model). Não confunda o identificador técnico com o nome comercial exibido na interface.
2. O padrão do Muso é openai/gpt-oss-20b. Para usar no Muso o mesmo modelo da Eloísa, configure no terminal o identificador exato encontrado com:
   export GROQ_MODEL="IDENTIFICADOR_EXATO_DO_MODELO_DA_ELOISA"
3. Confira se a chave carregada no Muso pertence ao projeto Groq esperado. O site e o Muso podem estar usando chaves de projetos diferentes. Não copie a chave para o repositório, para screenshots ou para esta conversa.
4. A resposta HTTP 200 de GET /models confirma que a chave foi autenticada para consultar o catálogo; não garante que a geração esteja permitida para cada modelo listado.
5. Antes de fazer uma nova geração, confirme no Console Groq que o identificador escolhido está permitido nas configurações da organização e do projeto.

### Como interpretar o erro

- model_permission_blocked_org: o modelo foi bloqueado na organização. A configuração da organização prevalece sobre a do projeto.
- model_permission_blocked_project: o modelo foi bloqueado no projeto associado à chave.
- Outro HTTP 403: examine a mensagem retornada, sem compartilhar credenciais. O adaptador agora preserva detalhes de respostas JSON e texto simples, ocultando chaves e tokens Bearer.
- O parâmetro max_completion_tokens enviado pelo Muso é compatível com a referência atual da API Groq; não o troque por max_tokens como tentativa aleatória.

### Configurações oficiais

1. Organização: https://console.groq.com/settings/limits
2. Projeto: https://console.groq.com/settings/project/limits
3. Permissões de modelos: https://console.groq.com/docs/model-permissions
4. Projetos e chaves por projeto: https://console.groq.com/docs/projects
5. Referência de geração: https://console.groq.com/docs/text-chat
6. Códigos de erro: https://console.groq.com/docs/errors

Não faça upgrade, não cadastre cartão e não habilite faturamento para contornar o bloqueio. A próxima chamada real só deve ocorrer depois de confirmar o modelo e o projeto; use um prompt sintético curto e o orçamento local.



## Verificação com o site Eloísa — 2026-12-10

Evidências observadas:
- No checkout do site Eloísa, `app/src/routes/api/chat.ts` define `MODEL = "openai/gpt-oss-20b"` e envia esse valor ao endpoint Groq Chat Completions.
- `app/src/lib/bindings.server.ts` declara o binding de servidor `GROQ_API_KEY`; a consulta de configuração do site confirmou que existe um segredo com esse nome. Nenhum valor foi lido ou exibido.
- O status de produção do site estava `deployed`.
- Smoke test sintético no endpoint publicado: `GET /api/chat` → HTTP 200, `configured=true`, `consent=false`; em seguida, um único `POST /api/chat` com `consent=false`, contexto vazio e a mensagem não privada “Responda apenas: CONEXAO_GROQ_OK.” → HTTP 200 e resposta `CONEXAO_GROQ_OK`.
- O POST não inseriu mensagens de conversa no histórico porque o consentimento foi falso. O endpoint pode registrar a requisição no contador operacional `chat_requests`; o teste não reutilizou nem acessou histórico de visitante.
- Nenhuma chave foi consultada, copiada, impressa ou enviada.

Interpretação:
- O site e o padrão atual do Muso usam o mesmo identificador: `openai/gpt-oss-20b`. Portanto, divergência do nome do modelo não explica o HTTP 403 do Muso.
- A geração do site respondeu com sua própria configuração Groq. Isso não comprova que a chave local do Muso pertença ao mesmo projeto nem que tenha as mesmas permissões de geração.
- O bloqueio do Muso permanece aberto até uma chamada sintética local, pelo CLI do Muso, usando a chave que já está no ambiente local. Não trocar `GROQ_MODEL`: o padrão já coincide.
- Não houve alteração de código, upgrade, cadastro de cartão, mudança de faturamento nem deploy. O painel de billing/cota não foi consultado; não afirmar custo financeiro zero com base apenas no HTTP 200.

Próximo teste local, quando o ambiente Termux estiver disponível:

```bash
PYTHONPATH=src python -m muso ask --provider groq "Responda apenas: CONEXAO_GROQ_OK." --max-output-tokens 64
```

Executar somente com `MUSO_GROQ_ENABLED=1` e `GROQ_API_KEY` já configurados localmente. Não copiar a chave para o chat, Gmail, Issue ou Git.

## Diagnóstico atualizado — User-Agent (2026-12-11)

O diagnóstico sanitizado mais recente, fornecido pelo Muse, isolou uma diferença de cabeçalho HTTP:

- Com User-Agent: Agente-Muso/1.0, o cliente de diagnóstico relatou HTTP 200 em GET /models e POST /chat/completions.
- Sem User-Agent próprio, o adaptador do Muso recebeu HTTP 403 com código 1010.
- O modelo reportado nos dois caminhos foi openai/gpt-oss-20b; o diagnóstico atribuiu o resultado à identificação do cliente, não à chave, projeto ou payload.
- O adaptador agora declara um User-Agent estável. O teste automatizado verifica o cabeçalho usando transporte simulado; não realiza chamadas de rede.

Este resultado é evidência relatada pelo Muse e não foi reproduzido por esta sessão. A correção só será considerada operacionalmente confirmada após CI verde no head exato, revisão, aprovação direta de Thiago para o head exato, merge e reteste sintético local no Windows com HTTP 200. Não compartilhar, copiar ou solicitar a chave; não habilitar billing ou upgrade.
