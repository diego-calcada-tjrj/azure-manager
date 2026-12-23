# Azure Sprint Planner

Aplicação local para consultar Sprints do Azure Boards, ajustar datas de
iterações, criar Sprints e duplicar Work Items entre iterações.

## Requisitos e instalação

### Requisitos obrigatórios

  --------------------------------------------------------------------------------------------------------
  Ferramenta              Versão / observação     Verificar instalação
  ----------------------- ----------------------- --------------------------------------------------------
  Python                  3.10 ou superior        `python3 --version`

  Azure CLI               Versão atual            `az version`

  Extensão `azure-devops` Necessária para os      `az extension show --name azure-devops --output table`
                          comandos do Azure       
                          Boards                  

  curl                    Necessário para         `curl --version`
                          consultar a Feriados    
                          API                     
  --------------------------------------------------------------------------------------------------------

> **Windows:** os comandos de verificação podem ser executados no
> PowerShell, ajustando `python3` para `python` se necessário.\
> **Linux/WSL:** execute os comandos no terminal da distribuição Linux.

### Instalar a extensão do Azure DevOps

Instale a extensão manualmente antes de iniciar a aplicação:

``` bash
az extension add --name azure-devops
```

Confirme a instalação:

``` bash
az extension show --name azure-devops --output table
```

A instalação manual evita que o Azure CLI tente solicitar confirmação
interativa durante uma execução iniciada pela aplicação.

### Obter o projeto

``` bash
git clone https://github.com/diego-calcada-tjrj/azure-manager.git
cd azure-manager
```

### Iniciar a aplicação

-   **Windows:** execute `run.bat`.
-   **Linux/WSL:** execute:

``` bash
chmod +x run.sh
./run.sh
```

A aplicação abre em `http://127.0.0.1:8765`.

O programa não instala Python, Azure CLI ou outras ferramentas no
computador.

### Configuração do navegador no WSL

Se o Azure CLI não conseguir abrir o navegador automaticamente,
configure o WSL para encaminhar a URL ao Windows.

Teste:

``` bash
explorer.exe "https://login.microsoftonline.com"
```

Se o navegador padrão do Windows abrir, configure permanentemente:

``` bash
echo 'export BROWSER="explorer.exe"' >> ~/.bashrc
source ~/.bashrc
```

Se preferir usar o Chrome diretamente, ajuste o caminho conforme a
instalação do Windows. Exemplo:

``` bash
export BROWSER="/mnt/c/Program Files (x86)/Google/Chrome/Application/chrome.exe"
```

## Primeiro uso

1.  Na primeira execução, a aplicação cria `config.json` a partir de
    `config.json.example`, caso o arquivo ainda não exista.
2.  Em **Configurações**, informe a organização, o projeto e a equipe do
    Azure Boards.
3.  Confirme o caminho da área e da iteração, conforme a configuração do
    projeto, e salve.
4.  Na faixa de conexão, clique em **Entrar com Microsoft** se for
    necessário autenticar.
5.  O login utiliza `az login --allow-no-subscriptions`. Esse parâmetro
    permite autenticar uma conta sem assinatura Azure; não concede
    permissões no Azure DevOps.
6.  A aplicação testa o acesso consultando as iterações da equipe. A
    conta precisa ter as permissões adequadas no Azure Boards.

A extensão `azure-devops` deve estar instalada antes da primeira
consulta. A sessão do Azure CLI é mantida para reutilização entre
consultas.

## Funcionalidades

### Sprints do time

A tela consulta a linha do tempo da equipe, incluindo uma Sprint passada
e as próximas Sprints carregadas. Cada cartão permite consultar a
capacidade agregada e os dias de folga da equipe.

**Editar datas** permite ajustar a duração da Sprint atual e das
futuras. Cada dia adicionado ou removido desloca as Sprints seguintes,
preservando a sequência.

-   **Cancelar:** descarta os ajustes locais.
-   **Confirmar alterações:** grava as datas no Azure Boards e informa o
    andamento. Em caso de falha parcial, a tela informa as Sprints já
    salvas e recarrega as datas atuais.

As datas pertencem ao caminho de iteração do projeto e também afetam
outras equipes que utilizem o mesmo caminho.

### Duplicar Sprint

Escolha as Sprints de origem e destino. A lista é recarregada quando a
Sprint de origem é alterada.

-   O filtro **Somente atribuídos a mim** fica ativo por padrão e
    utiliza a conta autenticada no Azure CLI.
-   **Selecionar Todos** marca ou desmarca os itens exibidos.
-   Selecionar um PBI marca todas as Tasks do grupo. Selecionar uma Task
    marca o PBI, sem alterar as Tasks irmãs.
-   Desmarcar o PBI desmarca todas as Tasks.
-   A prévia mostra somente os itens selecionados. **Cancelar** fecha a
    prévia sem enviar alterações.
-   **Criar WI's** cria os itens selecionados no destino, preservando
    tipo, título, descrição, tags, área e responsável. O Azure Boards
    aplica o estado padrão do tipo e as Tasks são relacionadas ao PBI
    copiado.

A duplicação utiliza os tipos fixos `Product Backlog Item` e `Task`.

### Nova Sprint

Ao final da linha do tempo, **Nova Sprint** prepara um rascunho com o
próximo dia útil, a duração padrão configurada e um nome baseado no mês
final.

Com o token da Feriados API configurado, a tela sugere feriados da URL
de consulta definida. É possível desmarcar feriados ou adicionar datas
manualmente.

**Criar Sprint** cria a iteração, adiciona-a à equipe e grava os dias de
folga selecionados. A tela também alerta quando o período inclui
Carnaval ou termina no fim de semana. Essa operação exige permissão de
edição no Azure Boards.

## Configurações

As configurações ficam em `config.json`, na pasta do projeto:

-   Organização, projeto, equipe e área do Azure Boards.
-   Tamanho máximo do log e período de retenção.
-   Duração padrão da Sprint: dias corridos (por exemplo, `30d`, padrão)
    ou semanas (por exemplo, `4w`).
-   Código IBGE da cidade usada nas sugestões de feriados (padrão Rio de
    Janeiro: `3304557`).
-   Token da Feriados API.

Para durações em dias, se a contagem inclusiva terminar no fim de
semana, a data final avança até segunda-feira. Em semanas, a Sprint
termina no dia da semana anterior ao início.

O arquivo `config.json` é ignorado pelo Git. O token da Feriados API
permanece nesse arquivo local; a tela não o devolve ao navegador após
salvá-lo nem o inclui no console.

A aplicação registra comandos CLI concluídos e suas respostas em
`logs/azure-planner.log`. Ao atingir o tamanho configurado, inicia outro
arquivo com data no nome e remove arquivos expirados ao iniciar e ao
gravar. O diretório `logs/` também é ignorado pelo Git. Como as
respostas podem conter dados retornados pelo Azure CLI, revise o
conteúdo antes de compartilhar os logs.

A porta padrão é `8765`. Para alterá-la, defina `AZURE_PLANNER_PORT`
antes de iniciar a aplicação.

## Desenvolvimento e testes

O servidor reinicia automaticamente quando `app.py` ou os módulos em
`azure_planner/` mudam. Alterações em `index.html` são detectadas pelo
navegador, que recarrega a página.

### Testes unitários

Não exigem Node.js:

``` bash
python3 -m unittest discover -s tests/unit
```

### Testes de interface (E2E)

Os testes E2E utilizam Playwright Test, TypeScript e Chromium. Requerem
Node.js 20.19 ou superior.

Instale as dependências e o navegador:

``` bash
npm install
npx playwright install chromium
```

Configure uma organização e um projeto **não produtivos**:

``` bash
export PLAYWRIGHT_NON_PROD_ORGANIZATION="https://dev.azure.com/sua-organizacao-de-teste"
export PLAYWRIGHT_NON_PROD_PROJECT="Projeto de Teste"
```

Execute os testes:

``` bash
npm run test:e2e
```

O executor valida a organização e o projeto permitidos antes de abrir o
navegador e consultar o Azure Boards. A suíte utiliza Chromium visível e
a sessão real do Azure CLI; se a sessão expirar, o login interativo e a
MFA dependem da atuação do operador.

Os testes E2E são somente leitura no Azure Boards. Não executam a
criação de Sprints nem a duplicação de Work Items.

Comandos adicionais:

``` bash
npm run lint
npm run typecheck
npm run test:e2e -- tests/e2e/navigation.spec.ts
npm run test:e2e -- --debug
npx playwright show-report
```

Screenshots, vídeos e traces são retidos quando um teste falha. O
relatório HTML fica em `playwright-report/` e o resultado JUnit em
`test-results/junit.xml`.

### Organização dos testes

-   Cenários E2E: `tests/e2e/`.
-   Page Objects: `tests/pages/`.
-   Fixtures compartilhadas: `tests/fixtures/`.
-   Suporte de autenticação e configuração: `tests/support/`.

Os testes utilizam uma cópia temporária da configuração, preservando
`config.json` e o perfil normal do Azure CLI. Não adicione dados ou
credenciais ao repositório.

### Pipeline

O `azure-pipelines.yml` prepara uma execução manual em agente Linux
self-hosted. Configure no Azure DevOps Secure Files o arquivo
`azure-planner-nonprod-config.json` com a configuração de equipe não
produtiva e cadastre as variáveis `PLAYWRIGHT_NON_PROD_ORGANIZATION` e
`PLAYWRIGHT_NON_PROD_PROJECT`.

O agente precisa de Node.js, Python, Azure CLI, ambiente gráfico para
Chromium visível e uma sessão Azure CLI autorizada. Se a sessão expirar,
o fluxo interativo/MFA depende de um operador; o pipeline não contorna
MFA.

Restrinja o acesso aos artefatos do pipeline: screenshots, vídeos,
traces e relatórios podem apresentar dados exibidos pela aplicação.

## Observações de segurança e operação

As operações **Confirmar alterações**, **Criar Sprint** e **Criar WI's**
gravam dados no Azure Boards. Confira os dados e a prévia antes de
confirmar.

Se a criação de Work Items falhar parcialmente, a interface informa os
IDs já criados e bloqueia uma nova tentativa na mesma prévia para evitar
duplicatas.

A aplicação utiliza Azure DevOps Services. A extensão `azure-devops` do
Azure CLI não oferece suporte ao Azure DevOps Server.

Documentação oficial para instalar o Azure CLI:
<https://learn.microsoft.com/cli/azure/install-azure-cli>.
