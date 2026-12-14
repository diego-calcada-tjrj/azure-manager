# Azure Sprint Planner

Aplicação local para consultar Sprints do Azure Boards e duplicar work items entre iterações.

## Iniciar

- **Windows:** execute `run.bat`.
- **Linux/macOS:** execute `./run.sh` (se necessário, antes rode `chmod +x run.sh`).

A aplicação abre `http://127.0.0.1:8765` no navegador. Python 3.10 ou superior e Azure CLI precisam estar instalados. O comando `curl` também é necessário para consultar a Feriados API. O programa não instala softwares no computador. A extensão `azure-devops` do Azure CLI é instalada automaticamente pelo próprio CLI na primeira operação que a utiliza.

Durante o desenvolvimento, o servidor reinicia automaticamente quando `app.py` ou os módulos em `azure_planner/` mudam. Alterações em `index.html` são detectadas pelo navegador aberto, que recarrega a página em seguida.

## Testes de interface

Os testes E2E usam Playwright Test, TypeScript e Chromium. Instale Node.js 20.19 ou superior e execute na pasta do projeto:

```bash
npm install
npx playwright install chromium
export PLAYWRIGHT_NON_PROD_ORGANIZATION="https://dev.azure.com/sua-organizacao-de-teste"
export PLAYWRIGHT_NON_PROD_PROJECT="Projeto de Teste"
npm run test:e2e
```

O executor confere a organização e o projeto permitidos antes de abrir o navegador e consultar o Azure Boards. A suíte usa Chromium visível e a sessão real do Azure CLI; só inicia login interativo se a sessão expirou e aguarda MFA pelo operador. O servidor usa uma cópia temporária da configuração, preservando `config.json` e o perfil normal do Azure CLI. Requer Azure CLI instalado e organização, projeto e equipe de teste preenchidos.

Instalação oficial do Azure CLI: <https://learn.microsoft.com/cli/azure/install-azure-cli>. Esta aplicação utiliza Azure DevOps Services; a extensão CLI não dá suporte ao Azure DevOps Server.

### Lint, tipos e relatórios

Os testes Playwright estão em TypeScript e organizados por funcionalidade em `tests/e2e/`. Page Objects por tela ficam em `tests/pages/`, fixtures compartilhadas em `tests/fixtures/` e lógica reutilizável de autenticação/configuração em `tests/support/`. As fixtures usam um contexto de navegador novo por teste; `connectedApp` valida a configuração permitida e a sessão real do Azure CLI. Não há criação ou alteração de dados no Boards.

`npm run lint` analisa os arquivos JavaScript, os scripts embutidos em `index.html` e os testes TypeScript. `npm run typecheck` verifica os tipos dos testes. A execução mantém Chromium visível e sequencial para permitir autenticação interativa e MFA. Os cenários E2E permanecem somente leitura; eles não acionam a criação da tela **Duplicar Sprint**.

Antes de iniciar a suíte, defina `PLAYWRIGHT_NON_PROD_ORGANIZATION` e `PLAYWRIGHT_NON_PROD_PROJECT` para a organização e o projeto de teste não produtivos. O executor compara esses valores com a configuração temporária antes de abrir a interface; sem correspondência, nenhum teste de navegador é iniciado. Por exemplo, no Bash:

```bash
export PLAYWRIGHT_NON_PROD_ORGANIZATION="https://dev.azure.com/sua-organizacao-de-teste"
export PLAYWRIGHT_NON_PROD_PROJECT="Projeto de Teste"
npm run test:e2e
```

Screenshots, vídeos e traces são retidos somente quando um teste falha; o relatório HTML fica em `playwright-report/` e o resultado JUnit em `test-results/junit.xml`. Para depurar um teste específico sem perder a validação de ambiente, use:

```bash
npm run test:e2e -- tests/e2e/navigation.spec.ts
npm run test:e2e -- --debug
npx playwright show-report
```

Adicione novos cenários por funcionalidade em `tests/e2e/`, encapsule interações reutilizáveis em Page Objects e compartilhe pré-condições em fixtures. Os valores do Boards vêm da cópia temporária de `config.json`; não adicione dados ou credenciais ao repositório. `PLAYWRIGHT_PORT` pode escolher uma porta livre para o servidor temporário.

O `azure-pipelines.yml` prepara uma execução manual em agente Linux self-hosted. Configure no Azure DevOps Secure Files o `azure-planner-nonprod-config.json`, contendo a configuração de equipe não produtiva; cadastre também as variáveis `PLAYWRIGHT_NON_PROD_ORGANIZATION` e `PLAYWRIGHT_NON_PROD_PROJECT`. O agente precisa de Node, Python, Azure CLI, ambiente gráfico para Chromium visível e uma sessão Azure CLI autorizada. Se a sessão expirar, o fluxo interativo/MFA depende de operador; o pipeline não contorna MFA. O pipeline é somente leitura no Boards. Restrinja acesso aos artefatos: screenshots, vídeos e traces de falhas podem mostrar dados apresentados pela aplicação.

O relatório HTML abre automaticamente fora do CI. No pipeline, HTML e diagnósticos são publicados como artefatos; mantenha o acesso restrito porque podem conter dados apresentados pela aplicação.

## Primeiro uso

1. Na primeira execução de `./run.sh`, a aplicação cria `config.json` a partir de `config.json.example` se o arquivo ainda não existir. Edite a organização, o projeto e a equipe do Azure Boards em **Configurações**.
2. Confirme o caminho `eproc\eproc\DIDEP` e salve as configurações. A duplicação usa os tipos fixos `Product Backlog Item` e `Task`.
3. A faixa de conexão, visível em todas as telas, indica se o acesso está válido. Se necessário, clique em **Entrar com Microsoft** para autenticar pelo Azure CLI.
4. Use **Sprints do time** para consultar a linha do tempo com uma Sprint passada e todas as próximas já carregadas. Cada cartão permite consultar a capacidade agregada e os dias de folga da equipe.
5. Em **Duplicar Sprint**, escolha origem e destino. A lista carrega novamente ao trocar a Sprint de origem; por padrão, o filtro **Somente atribuídos a mim** está ativo e usa a conta autenticada no Azure CLI. Se uma Task atribuída aparecer sem seu PBI no filtro, uma faixa azul informa que o PBI é exibido como contexto e mostra seu responsável. O checkbox **Selecionar Todos**, imediatamente acima da lista, marca os itens exibidos; ao marcá-lo novamente, limpa a seleção. Selecionar um PBI marca todas as Tasks do grupo; selecionar uma Task marca o PBI sem alterar as Tasks irmãs. Desmarcar o PBI desmarca todas as Tasks. Confira a prévia compacta: ela mostra somente os itens selecionados. **Cancelar** fecha a prévia sem enviar alterações. **Criar WI’s** cria os itens selecionados no destino, preservando tipo, título, descrição, tags, área e responsável; o Azure Boards aplica o estado padrão do tipo e as Tasks são relacionadas ao PBI copiado.
6. Em **Sprints do time**, **Editar datas** habilita ajustes de duração para a Sprint atual e as futuras. Cada dia adicionado ou removido desloca as Sprints seguintes, preservando a sequência. **Cancelar** descarta os ajustes locais. **Confirmar alterações** grava cada Sprint no Azure Boards e exibe o andamento; se ocorrer uma falha parcial, a tela informa as Sprints já salvas e recarrega as datas atuais. As datas pertencem ao caminho de iteração do projeto e também afetam outras equipes que usem o mesmo caminho.
7. Ao fim da linha do tempo, **Nova Sprint** prepara um rascunho com o próximo dia útil, a duração padrão configurada e nome baseado no mês final. Com o token da Feriados API configurado, a tela sugere feriados da URL de consulta configurada; desmarque os que não devem ser incluídos e, se necessário, adicione datas manualmente. **Criar Sprint** cria a iteração, adiciona-a à equipe e grava os days off selecionados. A tela também alerta quando o período inclui Carnaval ou termina no fim de semana. Essa ação grava dados no Azure Boards e requer permissão de edição.

O login usa `az login --allow-no-subscriptions`, permitindo que o Azure CLI escolha o fluxo interativo padrão. O parâmetro permite autenticar uma conta sem assinatura Azure; ele não substitui permissões no Azure DevOps. A faixa testa o acesso listando as iterações da equipe, diferenciando login necessário de falta de permissão. O Azure CLI mantém a sessão para reutilização entre consultas.

## Configurações

Organização, projeto, equipe, área, tamanho máximo do log, dias de retenção e duração padrão da Sprint ficam em `config.json` nesta pasta. O tamanho aceita de 1 a 1024 MB (padrão 10 MB), e a retenção de 1 a 3650 dias (padrão 30 dias). A duração da Sprint aceita dias corridos (`30d`, padrão) ou semanas (`4w`); para dias, se a contagem inclusiva terminar no fim de semana, a data final avança até segunda-feira. Em semanas, cai no dia da semana anterior ao início. O código IBGE da cidade usada nas sugestões de feriados é configurável nas Configurações (padrão Rio de Janeiro, `3304557`). O token da Feriados API também fica nesse arquivo local ignorado pelo Git; a tela não o devolve ao navegador após salvá-lo nem o inclui no console. A aplicação grava comandos CLI concluídos e suas respostas em `logs/azure-planner.log`; ao atingir o tamanho configurado, inicia outro arquivo com data no nome e remove arquivos expirados ao iniciar e ao gravar. O diretório `logs/` e `config.json` são ignorados pelo Git. As respostas podem conter dados retornados pelo Azure CLI; mantenha o arquivo local e não o compartilhe sem revisar.

## Verificações locais

Execute os testes unitários isolados com `python3 -m unittest discover -s tests/unit`. Para validar a interface e a integração somente leitura com o Azure Boards, use `npm run test:e2e` conforme as variáveis e pré-requisitos descritos acima.

## Observações

A tela de Sprints consulta os dados do Azure Boards; **Confirmar alterações** grava as datas das iterações editadas, e **Criar Sprint** cria uma iteração para a equipe. A ação **Criar WI’s** da tela **Duplicar Sprint** também grava itens no Azure Boards; confira a origem, o destino e a prévia antes de confirmar. Se a criação falhar parcialmente, a interface informa os IDs já criados e bloqueia uma nova tentativa na mesma prévia para evitar duplicatas. A porta pode ser alterada definindo `AZURE_PLANNER_PORT` antes de iniciar.
