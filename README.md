# Agente Muso

**Primeiro agente próprio da empresa.** Este repositório é a fonte oficial de código, tarefas, decisões e evidências do projeto.

## Objetivo

Construir um agente pequeno que evolui por etapas verificáveis: recebe uma tarefa, planeja, executa, testa, registra o aprendizado e propõe a próxima melhoria. O desenvolvimento começa sem serviços pagos e sem depender de um computador local.

## Central de comando

- [Painel e regras operacionais](CENTRAL/COMMAND_CENTER.md)
- [Fila oficial de trabalho](CENTRAL/QUEUE.md)
- [Registro de decisões](CENTRAL/DECISIONS.md)
- [Avaliação de provedores gratuitos](CENTRAL/PROVIDERS.md)
- [Configuração segura do Groq](CENTRAL/GROQ_SETUP.md)
- [Configuração segura do Gemini](CENTRAL/GEMINI_SETUP.md)

## Como o trabalho avança

1. A fila em `CENTRAL/QUEUE.md` define o próximo trabalho.
2. A central escolhe apenas uma tarefa pequena por ciclo.
3. Toda mudança precisa de teste e evidência.
4. O GitHub Actions executa os testes automaticamente em cada push e pull request.
5. Decisões de custo, credenciais, permissões e mudanças irreversíveis ficam reservadas ao fundador.

## Regras

- Custo zero como padrão. Não habilitar serviços pagos nem criar consumo de API sem aprovação.
- Nunca colocar chaves, tokens, senhas ou dados pessoais no repositório.
- Nunca executar código gerado por IA sem revisão e testes apropriados.
- Não alterar workflows, permissões, segredos ou configurações administrativas sem aprovação.
- Não marcar uma tarefa como concluída sem evidência verificável.
- Uma falha deve ser registrada; não deve ser escondida nem contornada desativando testes.

## Estado atual

O núcleo de tarefas, o CLI, a interface neutra de provedores e os adaptadores opt-in Groq e Gemini estão implementados. O CI confirmou **35 testes aprovados** no run [47936703738](https://github.com/thiagolucaslolba-sys/Agente-Musu/actions/runs/47936703738). Os testes usam transportes simulados e não chamam APIs reais. Groq continua com um 403 ainda não resolvido na geração; Gemini está disponível como provedor selecionável. O agente ainda não está autorizado a executar código arbitrário gerado por IA.

## Comandos locais (opcional)

O núcleo de tarefas e os testes não exigem chave de API. Os provedores ficam desativados por padrão. Com Python 3.11+ e pytest instalado para testes:

```bash
PYTHONPATH=src python -m muso status
PYTHONPATH=src python -m muso add "Minha tarefa" --acceptance "Critério de conclusão"
PYTHONPATH=src python -m muso next
PYTHONPATH=src python -m muso list
PYTHONPATH=src python -m muso complete ID_DA_TAREFA

# Escolher o provedor explicitamente (cada chamada usa apenas um)
PYTHONPATH=src python -m muso ask "Sua pergunta" --provider groq --max-output-tokens 64
PYTHONPATH=src python -m muso ask "Sua pergunta" --provider gemini --max-output-tokens 64
```

O Groq exige `MUSO_GROQ_ENABLED=1` e `GROQ_API_KEY`. O Gemini exige `MUSO_GEMINI_ENABLED=1` e `GEMINI_API_KEY` ou `GOOGLE_API_KEY`. Veja os guias de configuração antes da primeira chamada real.

A fila JSON fica em `data/queue.json` por padrão. Para mudar o caminho, defina `MUSO_QUEUE_FILE`.

## Trabalhar pelo celular

Abra a [Central de comando (Issue #2)](https://github.com/thiagolucaslolba-sys/Agente-Musu/issues/2) para ter um ponto de entrada. Crie uma Issue usando o formulário **Nova tarefa para o Muso** para registrar solicitações. A rotina recorrente consulta essas Issues uma vez por hora e, quando não há solicitações novas, avança a fila interna. Consulte a [fila oficial](CENTRAL/QUEUE.md) e a aba **Actions** para acompanhar os testes. Isso é execução horária, não um processo 24 horas por dia.

Repositório: https://github.com/thiagolucaslolba-sys/Agente-Musu
