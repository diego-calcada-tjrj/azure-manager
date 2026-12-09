# Azure Sprint Planner

Aplicação local para consultar o Azure Boards e sugerir PBI's e Tasks recorrentes para uma Sprint.

## Iniciar

- **Windows:** execute `run.bat`.
- **Linux/macOS:** execute `./run.sh` (se necessário, antes rode `chmod +x run.sh`).

A aplicação abre `http://127.0.0.1:8765` no navegador. Python 3.10 ou superior e Azure CLI precisam estar instalados. O programa não instala softwares no computador. A extensão `azure-devops` do Azure CLI é instalada automaticamente pelo próprio CLI na primeira operação que a utiliza.

## Testes de interface

Os testes E2E usam Playwright Test e Chromium. Instale Node.js 20 ou superior e execute na pasta do projeto:

```bash
npm install
npx playwright install chromium
npm run test:e2e
```

O Playwright inicia o servidor Python automaticamente. Os testes interceptam a API e não precisam de login no Azure nem acessam o `config.json`. Os novos fluxos podem ser adicionados em `tests/e2e/`.

Para exercitar o login real com o Azure CLI e concluir MFA no Chromium visível:

```bash
npm run test:e2e:login
```

Esse fluxo usa o comando normal `az login --allow-no-subscriptions`, abre a URL de autorização real gerada pelo Azure CLI numa aba do Chromium e aguarda você concluir o login e o MFA. As chamadas à aplicação, ao Azure CLI e ao Azure Boards são reais; o teste usa uma cópia temporária de `config.json` para preservar suas configurações. O Azure CLI mantém a sessão no perfil normal do usuário. Requer Azure CLI instalado e organização, projeto e equipe preenchidos.

Instalação oficial do Azure CLI: <https://learn.microsoft.com/cli/azure/install-azure-cli>. Esta aplicação utiliza Azure DevOps Services; a extensão CLI não dá suporte ao Azure DevOps Server.

## Primeiro uso

1. Em **Configurações**, informe a URL da organização, o projeto e o nome da equipe do Azure Boards.
2. Confirme o caminho `eproc\eproc\DIDEP` e o tipo de item de backlog do processo do projeto (`Product Backlog Item` ou `User Story`, por exemplo); salve as configurações.
3. A faixa de conexão, visível em todas as telas, indica se o acesso está válido. Se necessário, clique em **Entrar com Microsoft** para autenticar pelo Azure CLI.
4. Use **Sprint atual** para consultar os itens da Sprint corrente ou **Criar novo planejamento** para ver a Sprint sugerida e a lista de itens recorrentes.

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
