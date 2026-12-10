# Projeto de isolamento para testes de código gerado

**Status:** proposta técnica; desenho apenas. Nenhum executor ou sandbox é criado por este documento.  
**Dependência:** `main`, com a governança e a fila oficial integradas pelo PR #9.  
**Princípio de segurança:** até que a implementação e seus testes sejam aprovados em outro ciclo, código gerado permanece dado inerte e não pode ser executado pelo Agente Muso.

## 1. Objetivo e não objetivos

Definir uma arquitetura mínima para avaliar código gerado em um ambiente efêmero, separado do processo de controle do Muso, com privilégios mínimos, sem segredos e com rede desativada por padrão.

Este documento **não** habilita execução. Não implementa runner, subprocesso, contêiner, máquina virtual, serviço remoto, chamada de API, download de imagem, instalação de dependências nem alteração de permissões. Não seleciona fornecedor, plataforma ou tecnologia final. A aprovação deste desenho não equivale à aprovação de implementação ou uso.

## 2. Modelo de ameaça

Tratar todo artefato gerado, dependência, saída e log do ambiente de teste como não confiável. Considerar, no mínimo:

- **Confidencialidade:** tentativa de ler chaves, tokens, variáveis de ambiente, arquivos do host, histórico, dados de outros projetos ou metadados de serviços.
- **Integridade:** tentativa de alterar o repositório, a branch, o processo de controle, arquivos do host, configuração, fila oficial ou dados persistentes.
- **Disponibilidade:** loops, fork bombs, consumo excessivo de CPU/memória/disco, processos órfãos, saída ilimitada ou bloqueio do worker.
- **Escape de isolamento:** exploração do kernel, runtime, contêiner, hipervisor, montagens, sockets ou interfaces administrativas.
- **Confusão de autoridade:** saída de teste contendo instruções, comandos ou pedidos que um agente posterior interprete como autorização.
- **Exfiltração indireta:** tentativa de usar rede, DNS, HTTP, pacotes, telemetria ou canais laterais para enviar conteúdo.

Premissa conservadora: um teste pode ser malicioso, comprometido ou simplesmente imprevisível. A validação estática reduz risco, mas não torna seguro executar o artefato.

## 3. Separação de componentes

### Plano de controle (Muso)

- Lê solicitações e metadados do artefato, calcula hash e registra decisão.
- Não importa nem executa o código gerado.
- Não entrega segredos, tokens, credenciais, arquivos do host ou acesso de escrita ao repositório.
- Mantém aprovação, orçamento e auditoria fora do worker.

### Worker descartável

- Recebe somente uma cópia do artefato e os arquivos de teste explicitamente autorizados.
- Executa com identidade não privilegiada, sem privilégios administrativos e sem acesso ao socket do runtime/host.
- Não recebe credenciais nem variáveis de ambiente do plano de controle.
- Não tem montagem do repositório original nem acesso a outros projetos.
- É criado para uma única tarefa e destruído ao final, inclusive após timeout ou falha.

### Retorno de resultados

- O worker devolve apenas código de saída, duração, contadores limitados e arquivos de resultado explicitamente permitidos.
- Saídas são dados não confiáveis: nunca executar comandos sugeridos por stdout/stderr, nem transformar logs em instruções de agente.
- Resultados passam por validação de tamanho, tipo e hash antes de serem anexados ao relatório.

## 4. Controles mínimos obrigatórios

| Área | Controle exigido | Comportamento padrão |
|---|---|---|
| Identidade | Usuário sem privilégios, sem sudo/capacidades administrativas | Negar privilégios |
| Arquivos | Sistema raiz somente leitura; workspace temporário isolado; sem montagens do host | Negar acesso ao host |
| Segredos | Nenhuma chave, token, cookie, credencial ou variável sensível no ambiente | Ausência total |
| Rede | Sem interface/rede/DNS de saída; nenhuma conexão com serviços internos ou metadados | Desativada |
| Processos | Limite de processos, proibição de privilégios, encerramento de árvore inteira | Limites estritos |
| Recursos | CPU, memória, disco, tamanho de saída e tempo limitados | Falhar fechado |
| Runtime | Imagem/base mínima, identificada por digest e mantida fora do alcance do código testado | Imutável |
| Dependências | Conjunto previamente aprovado e disponível localmente; sem `pip install`, npm install ou downloads durante a execução | Sem instalação dinâmica |
| Persistência | Worker e diretório temporário destruídos ao final; somente resultados permitidos sobrevivem | Efêmera |
| Auditoria | Hash do artefato, configuração, versão do runtime, limites, aprovação e resultado registrados | Evidência obrigatória |

Controles de isolamento de sistema operacional (por exemplo, namespaces, cgroups, seccomp e um mecanismo LSM) podem ser avaliados em uma plataforma Linux, mas a presença de um contêiner, sozinha, não é prova suficiente de isolamento. Não usar modo privilegiado, socket Docker/Podman, diretórios do host, dispositivos, PID namespace compartilhado ou rede do host. Se os controles equivalentes não puderem ser comprovados, não executar.

## 5. Fluxo proposto

1. **Receber como dado:** armazenar o artefato apenas como texto inerte; limitar tamanho e validar metadados.
2. **Identificar:** calcular SHA-256 do artefato e registrar origem, tarefa e objetivo do teste, sem persistir prompts privados.
3. **Revisar estaticamente:** inspecionar diff, dependências e intenção; uma análise estática não substitui o isolamento.
4. **Obter autorização específica:** Thiago aprova o artefato/hash, o caso de teste e a classe de ambiente. Aprovação não pode ser inferida de silêncio, de uma aprovação de PR diferente ou de um resultado de IA.
5. **Pré-voo do worker:** comprovar ausência de segredos, rede, montagens de host e privilégios; comprovar limites de recurso e descarte. Qualquer verificação inconclusiva bloqueia.
6. **Executar uma única tarefa:** worker efêmero, limites fixos e timeout; nenhuma comunicação com plano de controle durante a execução.
7. **Coletar com limites:** aceitar somente saídas permitidas e limitadas; tratar texto e artefatos de retorno como não confiáveis.
8. **Destruir e verificar:** encerrar todos os processos e remover o ambiente temporário; verificar que não restou worker ou arquivo fora da área permitida.
9. **Revisar independentemente:** revisor examina o hash exato, configuração, logs e resultados; nenhuma execução subsequente é autorizada automaticamente.

## 6. Critérios de bloqueio imediato

Não iniciar ou interromper o teste se ocorrer qualquer uma destas condições:

- rede, DNS ou acesso a metadados estiver disponível sem autorização específica;
- segredo, credencial, socket administrativo, dispositivo ou montagem do host estiver presente;
- worker estiver privilegiado, compartilhar namespaces críticos ou não puder ser descartado;
- limites de CPU, memória, disco, processos, saída e tempo não forem impostos e comprovados;
- base/runtime não puder ser identificado e reproduzido;
- dependências exigirem download ou instalação dinâmica;
- logs/resultados puderem orientar comandos executáveis no plano de controle;
- hash do artefato, configuração ou aprovação não corresponder ao material executado;
- isolamento depender apenas de instrução no prompt ou da boa conduta do código gerado.

Falhar fechado significa: registrar o motivo e manter o código sem execução. Não tentar um modo menos restritivo como alternativa silenciosa.

## 7. Privacidade, custos e operação

- Orçamento incremental autorizado neste projeto: R$ 0,00. Não contratar serviço de sandbox, compute, registry privado ou créditos.
- Não usar APIs de modelo para executar, avaliar ou revisar o artefato nesta fase.
- Não enviar código privado a terceiros nem a provedores Free sem uma decisão específica sobre privacidade e custo.
- A opção local/open source só pode ser considerada quando houver host compatível, isolamento verificável, manutenção definida e evidência de que não exige acesso amplo ao dispositivo do fundador.
- Custo financeiro zero não significa custo operacional zero: manutenção, atualização de runtime, resposta a vulnerabilidades e revisão continuam necessários.

## 8. Plano de validação antes de qualquer implementação

Uma implementação futura só pode ser proposta depois que uma prova de conceito isolada demonstre, em ambiente descartável e sem dados reais:

1. leitura do host e de diretórios não montados negada;
2. ausência de segredos e variáveis sensíveis no worker;
3. rede externa, DNS e acesso a metadados negados;
4. limites de tempo, CPU, memória, disco, processos e saída efetivos;
5. encerramento de toda a árvore de processos após timeout;
6. destruição do ambiente sem resíduo entre duas tarefas;
7. impossibilidade de alterar branch, fila, credenciais ou processo de controle;
8. logs tratados como dados e sem comandos executados pelo plano de controle;
9. reprodutibilidade por hash do artefato, imagem e configuração;
10. revisão independente e aprovação explícita de Thiago antes de qualquer piloto.

Os testes devem incluir casos negativos e tentativas controladas de violação de cada fronteira. Não usar malware real, dados pessoais, credenciais reais ou sistemas de produção.

## 9. Decisões ainda abertas

- Qual plataforma local/hosted oferece isolamento forte e comprovável sem custo incremental?
- O host disponível é Linux com recursos de isolamento habilitados e atualizados? Isso precisa ser observado, não presumido a partir de Termux ou de um contêiner de desenvolvimento.
- Qual runtime mínimo e conjunto de dependências aprovadas serão necessários?
- Qual perfil de recurso por tarefa é aceitável?
- Como produzir evidência independente de ausência de rede, segredos e acesso ao host?

Até que essas decisões sejam respondidas com evidência, a resposta operacional permanece **não executar**.

## 10. Limites de aprovação

Este documento autoriza somente discussão e revisão do desenho. Implementação do worker, habilitação de execução, instalação de ferramentas, mudança de sandbox, acesso a arquivos/rede, uso de serviços pagos ou execução de qualquer código gerado exigem aprovação específica de Thiago e revisão de segurança separada.

**Resultado esperado desta etapa:** especificação versionada e criticável; nenhum novo caminho de execução; custo e uso de provedores iguais a zero.


**Rastreabilidade da fronteira atual:** o PR #8 (`feat/code-execution-boundary-v2`, registro M-20261208-004) adiciona `GeneratedCodeArtifact` e `CodeExecutionGate.execute()`, que recusa localmente a execução de artefatos tipados. Esse gate não está conectado a `ask`/`plan`/`collab`, não é uma barreira global e não substitui o worker isolado proposto aqui. A existência ou eventual integração do PR #8 não autoriza executar código gerado nem reduz os critérios deste desenho.
