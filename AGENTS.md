# Diretrizes para este projeto

## Contexto e produto

- Este projeto é uma aplicação local em Python e HTML/JavaScript para consultar o Azure DevOps Boards e apresentar informações de Sprints e itens recorrentes.
- Preserve o fluxo de uso local, as configurações existentes e a compatibilidade com Linux apenas ao alterar inicialização ou testes.
- A aplicação consulta o Azure Boards. Não crie nem altere work items, Sprints ou outros dados do Azure sem uma solicitação explícita do usuário.

## Implementação

- Antes de editar, leia o código e a documentação relacionados e siga os padrões já existentes. Prefira mudanças pequenas e consistentes com a estrutura atual.
- A interface principal está em `index.html` e o servidor/API em `app.py`. Evite adicionar dependências ou frameworks quando a mudança puder ser feita com as ferramentas existentes.
- Preserve layout responsivo, navegação por teclado, rótulos acessíveis, estados de carregamento, erros claros e feedback de sucesso.
- Exiba datas e períodos de Sprint de forma consistente, considerando as datas fornecidas pelo Azure Boards e a Sprint corrente da equipe.
- Não esconda falhas de comunicação ou de dados. Mostre mensagens úteis sem expor tokens, credenciais, conteúdo sensível ou detalhes internos desnecessários.
- Sempre adicionar ou atualizar os testes automatizados ao alterar a aplicação

## Segurança e dados

- Nunca grave credenciais, tokens, URLs de autenticação, dados pessoais ou configuração local sensível no Git.
- `config.json` contém configuração específica do usuário e é ignorado pelo Git. Não o substitua nem o reescreva durante testes; use o mecanismo temporário existente em `playwright.config.js`.
- Mantenha a preferência de exibição de informações sensíveis no console respeitada em qualquer nova saída de comandos.
- Não envie mensagens, publique conteúdo ou acesse sistemas externos além das operações necessárias ao trabalho solicitado.

## Testes

- Os testes de navegador ficam em `tests/e2e/` e usam Playwright Test. O comando oficial da suíte é `npm run test:e2e`.
- Essa suíte é executada em Chromium visível, usa a sessão real do Azure CLI e consulta o Azure Boards real. Preserve esse comportamento: não adicione mocks, stubs, interceptação de rotas, dados falsos ou um perfil alternativo de testes.
- O teste de autenticação deve reutilizar uma sessão válida e só iniciar o login real quando necessário. Se o MFA for solicitado, aguarde a conclusão pelo usuário; não tente contornar políticas da organização.
- Os testes E2E precisam ser somente leitura no Azure. Não crie, atualize nem exclua recursos para preparar ou limpar testes.
- Ao mudar comportamento da interface ou da integração, atualize os testes reais pertinentes e execute `npm run test:e2e` quando o ambiente e o acesso ao Azure estiverem disponíveis. Informe claramente se uma limitação externa impedir a execução.
- O relatório HTML do Playwright é gerado em `playwright-report/`; resultados temporários ficam em `test-results/`. Esses diretórios não devem ser commitados.

## Git e entrega

- Faça commit no repositório local a cada etapa concluída com sucesso.
- Antes de concluir, revise as alterações, confira `git diff --check` e informe o que mudou, quais verificações foram executadas e eventuais limitações.
- Não reverta alterações preexistentes do usuário nem inclua arquivos locais ou gerados sem necessidade.
