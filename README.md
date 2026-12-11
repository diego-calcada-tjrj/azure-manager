# Azure Sprint Planner

Aplicação local para consultar o Azure Boards e sugerir PBI's e Tasks recorrentes para uma Sprint.

## Iniciar

- **Windows:** execute `run.bat`.
- **Linux/macOS:** execute `./run.sh` (se necessário, antes rode `chmod +x run.sh`).

A aplicação abre `http://127.0.0.1:8765` no navegador. Python 3.10 ou superior e Azure CLI precisam estar instalados. O programa não instala softwares no computador. A extensão `azure-devops` do Azure CLI é instalada automaticamente pelo próprio CLI na primeira operação que a utiliza.

Durante o desenvolvimento, o servidor reinicia automaticamente quando `app.py` é alterado. Alterações em `index.html` são detectadas pelo navegador aberto, que recarrega a página em seguida.

## Testes de interface

Os testes E2E usam Playwright Test, TypeScript e Chromium. Instale Node.js 20.19 ou superior e execute na pasta do projeto:

```bash
npm install
npx playwright install chromium
npm run test:e2e
```

Um único comando executa toda a suíte em Chromium visível: navegação e chamadas reais ao Azure Boards. O teste reutiliza a sessão real do Azure CLI e só abre o login/MFA se o Boards indicar que ela expirou. Ele usa uma cópia temporária de `config.json` para preservar as configurações do projeto; a sessão do Azure CLI permanece no perfil normal do usuário. Requer Azure CLI instalado e organização, projeto e equipe preenchidos.

Instalação oficial do Azure CLI: <https://learn.microsoft.com/cli/azure/install-azure-cli>. Esta aplicação utiliza Azure DevOps Services; a extensão CLI não dá suporte ao Azure DevOps Server.

### Lint, tipos e relatório Allure

Os testes Playwright estão em TypeScript e organizados por funcionalidade em `tests/e2e/`. Page Objects ficam em `tests/pages/`, fixtures compartilhadas em `tests/fixtures/` e utilitários de configuração de execução em `tests/data/`. As fixtures criam um contexto de navegador novo por teste; `connectedApp` espera a validação real da sessão do Azure CLI. Não há criação ou alteração de dados no Boards.

`npm run lint` analisa os arquivos JavaScript, os scripts embutidos em `index.html` e os testes TypeScript. `npm run typecheck` verifica os tipos dos testes. A execução mantém Chromium visível e sequencial para permitir autenticação interativa e MFA.

Screenshots, vídeos e traces são retidos somente quando um teste falha; o relatório HTML fica em `playwright-report/`, JUnit em `test-results/junit.xml` e resultados Allure em `allure-results/`. Para depurar um teste específico, use:

```bash
npx playwright test tests/e2e/navigation.spec.ts --headed --workers=1
npx playwright show-report
```

Adicione novos cenários por funcionalidade em `tests/e2e/`, encapsule interações reutilizáveis em Page Objects e compartilhe pré-condições em fixtures. Os valores do Boards usados no teste vêm da cópia temporária da configuração local; não adicione dados/credenciais ao repositório. `PLAYWRIGHT_PORT` pode escolher uma porta livre para o servidor temporário.

O `azure-pipelines.yml` prepara uma execução manual em agente Linux self-hosted. O agente precisa de Node, Python, Azure CLI, ambiente gráfico para Chromium visível, configuração local ignorada pelo Git apontando a um projeto/equipe de teste não produtivos e uma sessão Azure CLI autorizada. Se a sessão expirar, o fluxo interativo/MFA depende de operador; o pipeline não contorna MFA. O pipeline é somente leitura no Boards. Não publique artefatos do relatório em pipelines com acesso amplo: screenshots, vídeos e traces de falhas podem conter dados exibidos pela aplicação.

Cada execução do Playwright gera o relatório HTML em `playwright-report/` (aberto automaticamente fora do CI) e também grava resultados Allure em `allure-results/`. Para gerar e abrir o relatório Allure:

```bash
npm run allure:generate
npm run allure:open
```

Ou gere e abra o relatório em um único comando:

```bash
npm run allure:serve
```

## Primeiro uso

1. Em **Configurações**, informe a URL da organização, o projeto e o nome da equipe do Azure Boards.
2. Confirme o caminho `eproc\eproc\DIDEP` e o tipo de item de backlog do processo do projeto (`Product Backlog Item` ou `User Story`, por exemplo); salve as configurações.
3. A faixa de conexão, visível em todas as telas, indica se o acesso está válido. Se necessário, clique em **Entrar com Microsoft** para autenticar pelo Azure CLI.
4. Use **Sprint atual** para consultar os itens da Sprint corrente, **Sprints do time** para navegar pelo calendário (três anteriores e três próximas inicialmente; role à esquerda para carregar mais anteriores e use o botão para carregar todas as próximas) e abrir, em cada Sprint, a capacidade agregada e os dias de folga da equipe consultados no Azure Boards. Em **Criar novo planejamento**, altere a Sprint selecionada para recalcular as sugestões e confira o responsável pela ocorrência mais recente de cada PBI.

O login usa `az login --allow-no-subscriptions`, permitindo que o Azure CLI escolha o fluxo interativo padrão. O parâmetro permite autenticar uma conta sem assinatura Azure; ele não substitui permissões no Azure DevOps. A faixa testa o acesso listando as iterações da equipe, diferenciando login necessário de falta de permissão. O Azure CLI mantém a sessão para reutilização entre consultas.

## Regras

- A Sprint de destino é a Sprint corrente se ela começou há menos dias que o limite configurado; caso contrário, é a Sprint seguinte.
- O histórico inclui a quantidade configurada de iterações anteriores à Sprint de destino.
- Um PBI é sugerido quando aparece em pelo menos o limite de recorrência configurado. O mesmo vale para Tasks, agrupadas pelo PBI pai.
- Títulos são comparados sem diferença entre maiúsculas/minúsculas, acentos e pontuação.
- Tasks recorrentes aparecem agrupadas sob o respectivo PBI pai.
- Configuração de organização, projeto, equipe e recorrência fica em `config.json` nesta pasta. O arquivo é ignorado pelo Git.

## Observações

O sistema só sugere itens que consegue associar a um PBI pai recorrente. Nesta versão, as consultas são somente leitura: nenhum item é criado ou alterado no Azure Boards. A porta pode ser alterada definindo `AZURE_PLANNER_PORT` antes de iniciar.
