# Agente Muso

**Primeiro agente próprio da empresa.** Este repositório é a fonte oficial de código, tarefas, decisões e evidências do projeto.

## Objetivo

Construir um agente pequeno que evolui por etapas verificáveis: recebe uma tarefa, planeja, executa, testa, registra o aprendizado e propõe a próxima melhoria. O desenvolvimento começa sem serviços pagos e sem depender de um computador local.

## Central de comando

- [Painel e regras operacionais](CENTRAL/COMMAND_CENTER.md)
- [Fila oficial de trabalho](CENTRAL/QUEUE.md)
- [Registro de decisões](CENTRAL/DECISIONS.md)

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

A estrutura inicial da central está sendo instalada. O agente ainda não está autorizado a executar código arbitrário gerado por IA. Primeiro serão construídos a fila, o núcleo determinístico, os testes e os limites de segurança.

## Trabalhar pelo celular

Abra a aba **Issues** do repositório para registrar solicitações e a aba **Actions** para conferir os testes. A fila oficial também pode ser acompanhada no arquivo `CENTRAL/QUEUE.md`.

Repositório: https://github.com/thiagolucaslolba-sys/Agente-Musu
