# Azure Sprint Planner

Aplicação local para sugerir PBI's e Tasks recorrentes no Azure Boards e criar os itens selecionados em uma Sprint.

## Iniciar

- **Windows:** execute `run.bat`.
- **Linux/macOS:** execute `./run.sh` (se necessário, antes rode `chmod +x run.sh`).

A aplicação abre `http://127.0.0.1:8765` no navegador. Python 3.10 ou superior e Azure CLI precisam estar instalados. O programa não instala softwares no computador. A extensão `azure-devops` do Azure CLI é instalada automaticamente pelo próprio CLI na primeira operação que a utiliza.

Instalação oficial do Azure CLI: <https://learn.microsoft.com/cli/azure/install-azure-cli>. Esta aplicação utiliza Azure DevOps Services; a extensão CLI não dá suporte ao Azure DevOps Server.

## Primeiro uso

1. Em **Configurações**, informe a URL da organização, o projeto e o nome da equipe do Azure Boards.
2. Confirme o caminho `eproc\eproc\DIDEP` e o tipo de item de backlog do processo do projeto (`Product Backlog Item` ou `User Story`, por exemplo); salve as configurações.
3. Clique em **Entrar com Microsoft** para autenticar pelo Azure CLI.
4. Use **Sprint atual** para consultar os itens da Sprint corrente ou **Criar novo planejamento** para ver a Sprint sugerida e a lista de itens recorrentes.

O login usa `az login --allow-no-subscriptions`, permitindo que o Azure CLI escolha o fluxo interativo padrão. O parâmetro permite autenticar uma conta sem assinatura Azure; ele não substitui permissões no Azure DevOps. Se o login concluir e a extensão CLI aceitar a autenticação, as operações `az devops` usam a sessão Entra. Usuários convidados podem precisar autenticar por PAT conforme as limitações documentadas pelo Azure DevOps.

## Regras

- A Sprint de destino é a Sprint corrente se ela começou há menos dias que o limite configurado; caso contrário, é a Sprint seguinte.
- O histórico inclui a quantidade configurada de iterações anteriores à Sprint de destino.
- Um PBI é sugerido quando aparece em pelo menos o limite de recorrência configurado. O mesmo vale para Tasks, agrupadas pelo PBI pai.
- Títulos são comparados sem diferença entre maiúsculas/minúsculas, acentos e pontuação.
- Tasks são criadas somente junto com o PBI pai selecionado e são vinculadas a ele após a criação.
- Configuração de organização, projeto, equipe e recorrência fica em `config.json` nesta pasta. O arquivo é ignorado pelo Git.

## Observações

O sistema só sugere itens que consegue associar a um PBI pai recorrente. Nesta versão, as consultas são somente leitura: nenhum item é criado ou alterado no Azure Boards. A porta pode ser alterada definindo `AZURE_PLANNER_PORT` antes de iniciar.
