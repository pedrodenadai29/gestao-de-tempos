# Histórico — Gestão de Tempos

## 20261027.3 — 27/10/2026 — entrega consolidada da melhoria 08, sem refatoração visual

- Acompanhar aferições passa ao mesmo componente de Configurar perfis de acesso, com largura completa no rodapé do painel.
- Subtítulo do sidebar simplificado para Operacional.
- Nova importação renomeada para Importar planilha na lista, prévia e breadcrumb, consistente com Roteiros.
- Descrição da Auditoria alinhada à limpeza sem ocorrência automática. Sem mudança de regras, CSS, JavaScript, permissões ou banco.
- 91 testes existentes aprovados; check Django, 32 templates e HTML por HTTP em base isolada. Sem testes novos, migração ou dependência. Renderização visual em navegador/Windows não executada.

## 20261027.2 — 27/10/2026 — entrega consolidada da melhoria 07, sem refatoração visual

- Base mantida em 20261026.4 sem refatoração visual; preservadas as quatro melhorias anteriores.
- Retirado o bloco “Como o aviso funciona” da tela Cobertura e revisões, sem alterar prazos, prioridades ou navegação.
- Limpeza de auditoria passa a excluir fisicamente o histórico confirmado sem cópia, download ou nova ocorrência da limpeza. O histórico vazio deixa de mostrar um registro automático de limpeza; ocorrências antigas também podem ser removidas.
- Mantida a autorização exclusiva de pcicilini no servidor e no serviço, POST/CSRF e confirmação. Campo de motivo retirado. Atividades posteriores à prévia são preservadas; reenvio não as exclui. Filtro da lista não reduz o alcance global informado.
- Rota de download e aviso de cópia retirados. Arquivos de versões anteriores não são apagados automaticamente. Assistente e documentação atualizados.
- 91 testes aprovados; 32 templates, check e verificação de migrações. HTTP em cópias REAL/TESTE com histórico vazio e dados de negócio idênticos antes/depois; bancos originais preservados. Sem nova migração ou dependência. Windows e conferência visual não executados.

## 20261026.4 — melhoria 06; versão sem refatoração empacotada em 27/10/2026

- Ações de materiais/aferições com componente comum, ícones e layout adaptável; exclusão em contorno e status fora da fila de ações.
- Validação da Engenharia com valores e metadados alinhados à direita, incluindo evidências e valor proposto.
- Limpeza global de auditoria exclusiva de pcicilini com acesso completo, por tela de confirmação, motivo, CSRF e token assinado válido por 15 minutos. Prévia delimita IDs para preservar atividades posteriores e impedir repetição destrutiva.
- Cópia privada JSONL antes de remover logs; download também exclusivo de pcicilini. Transação e ocorrência de limpeza com quantidade/hash/motivo. Dados operacionais preservados.
- Administração com apenas Configurar perfis de acesso no bloco Acessos; criação de login permanece dentro dos perfis.
- Conhecimento do assistente atualizado para 32 tópicos; limpeza recuperável apenas pelo administrador principal.
- 88 testes aprovados, 31 templates e renderização HTTP. Sem migração nova e sem alteração nos bancos de origem. Sem teste visual em navegador/Windows.

## 20261026.3 — 26/10/2026 — entrega consolidada da melhoria 05

- Listas pesquisáveis e seletor global fecham ao sair com mouse, preservando escolhas, teclado e toque.
- Exclusão lógica de aferições pelo detalhe, inclusive validadas, com motivo/CSRF/confirmação, escopo de fábrica, auditoria e preservação de etapas/pareceres. As consultas e a cobertura são recalculadas sem o registro excluído.
- Menu Aferições usa total real; Cobertura e revisões ganha contador de materiais por fábrica sem aferição ou com revisão vencida. Renovação automática com proteção contra respostas de outro escopo.
- Tema e tela cheia trocam de posição. Assistente local reúne 31 tópicos, fontes, links, pesquisa de dados autorizados e estatísticas atuais, com arquitetura documentada para evolução futura de RAG. Ainda sem geração por modelo de IA.
- Dois perfis claros: administrador geral ou da unidade, com unidade obrigatória no acesso local. pcicilini global; victorio consulta e modifica somente C003. Inclusão, edição, exclusão e validação de aferições disponíveis no escopo.
- Administração: botões de Acessos brancos com texto preto; configuração do login/perfil destacada; três quadros de governança deixam de ser links.
- Migração 0005; 75 testes aprovados, JS com DOM/HTTP controlados, cópias REAL/TESTE e 30 templates. Bancos originais preservados. Sem execução visual/Windows.

## 20261026.2 — 26/10/2026 — entrega consolidada da correção 04

- Filtro global com Todas, uma fábrica ou um grupo, busca por código/nome, seleção automática e nova barra adaptada aos temas claro/escuro.
- Retirados a linha de atualização, o texto de permissões, o aviso global de cobertura e o recorte separado da Análise e Decisão.
- A seleção é validada no servidor e aplicada como união sem duplicar referências compartilhadas. Sessões unitárias antigas permanecem compatíveis; seleção inválida não amplia para Todas.
- Trocas rápidas são serializadas, a última escolha prevalece e rascunhos/filtros distinguem o conjunto selecionado. Permissões de edição continuam independentes do recorte de consulta.
- 55 testes Django aprovados, verificações do JavaScript e HTTP com Todas/uma/duas fábricas. Evidências e limites em `docs/CORRECAO_04_MULTIPLAS_FABRICAS.md`.

## 20261026.1 — 26/10/2026 — entrega das correções 01, 02 e 03

### Cobertura e revisões

- Prioridade 1, Prioridade 2, Planejamento e Referência vigente passam a agir como filtros da própria tela, preservando a rolagem e sem navegação completa.
- A posição é preservada no momento de aplicar o resultado, inclusive se houver rolagem durante a consulta. Resultados curtos ou vazios mantêm espaço suficiente para não forçar a página ao topo.
- A navegação comum entre abas continua iniciando no topo. Recursos e assinatura do ambiente atualizados para `20261026.1`.

### Consolidação e validação

Este ZIP incorpora as otimizações do login, a troca de fábrica na aba atual, o escopo de roteiros/operações e a posição do gerenciamento de acessos implementados nas etapas 01/02. Documentação e metadados de entrega atualizados.

47 testes Django aprovados, nenhuma migração nova necessária e testes do JavaScript de navegação para os quatro cards, resultados vazios, cache e filtros por fábrica. Atualização/HTTP em cópias REAL/TESTE preservou as contagens de negócio e o administrador. Bancos originais mantidos byte a byte. Ver `docs/VALIDACAO_20261026.md`. Windows e renderização visual em navegador não foram executados.

## 20261022.2 — 22/10/2026 — correção 02 acumulada, sem novo ZIP

### Filtro global de fábrica e Administração

- Removidos o selo REAL/TESTE e o botão Aplicar do seletor.
- Seleção por POST/JSON com CSRF e atualização apenas do conteúdo; mantém a aba, filtros compatíveis, shell e rolagem. O destino considera a URL atual da navegação dinâmica.
- Páginas do escopo anterior são descartadas, respostas atrasadas não entram no cache e contadores do menu são sincronizados. Componentes pré-carregados só são inicializados ao abrir a página.
- Detalhes fora da fábrica selecionada retornam à lista do próprio módulo. Filtros locais de fábrica, paginação e item/roteiro indisponível são removidos.
- Falha de rede permite tentar de novo na própria página, ocultando dados anteriores durante um escopo incerto.
- Roteiros sem vínculo de fábrica ficam apenas em Todas as fábricas. As operações seguem os roteiros efetivamente vinculados ao recorte; referências de várias unidades são contadas uma vez por recorte.
- O botão Gerenciar acessos por fábrica foi integrado ao bloco Usuários e permissões.
- Versão interna e recursos atualizados para `20261022.2`; a correção 01 continua incorporada.

### Validação e dados

47 testes Django aprovados e navegação JavaScript exercitada com DOM/HTTP controlados: troca sem navegação completa, aba, filtros, rolagem, badges, cache, resposta atrasada, CSRF e erro/repetição. HTTP em cópias REAL/TESTE confirmou totais iguais aos vínculos cadastrados. Na base REAL os roteiros recebidos não têm fábrica associada; na TESTE os 50 roteiros estão associados a todas as dez unidades. Nenhum desses vínculos ou bancos originais foi modificado. Ver `docs/CORRECAO_02_FILTRO_FABRICA.md`.

## 20261022.1 — 22/10/2026 — correção 01 acumulada, sem novo ZIP

### Entrada após o login

- Removidas as animações de entrada do shell, menu e conteúdo, que duravam até 800 ms após a resposta do servidor.
- O botão informa “Entrando…” imediatamente e bloqueia reenvios enquanto o POST nativo segue seu fluxo; retornar pelo histórico restaura o botão.
- Os contadores de aferições usam uma consulta agregada e os totais de roteiro usam uma consulta em lote, evitando uma consulta por roteiro na abertura do painel.
- Versão interna e URLs dos recursos atualizadas para `20261022.1`, garantindo que o navegador busque o CSS/JavaScript corrigidos.

### Validação

37 testes Django aprovados, incluindo contagem de consultas estável com mais roteiros, referências primárias/escolhidas, operações inativas e indicadores por fábrica. Testes isolados JavaScript verificam envio imediato, feedback, duplicidade, cancelamento e retorno pelo histórico. Cópias REAL/TESTE mantiveram os mesmos indicadores, listas e rankings antes/depois; painel TESTE: 70 → 18 consultas, REAL: 18 → 15. Detalhes e limites em `docs/CORRECAO_01_LOGIN.md`.

O próximo ZIP será preparado e enviado somente quando o usuário pedir. Metadados e manifesto da última entrega permanecem como referência histórica.

## 20261021.1 — 21/10/2026

### Implementado

- Inicializadores explícitos para REAL (8000) e TESTE (8001), com preparação comum, backup SQLite antes de migração e conferência da assinatura de perfil/versão/instância.
- Cookies, sessões, rascunhos, preferências, filtros, uploads novos e logs separados por perfil. O seed é bloqueado no ambiente REAL.
- Fila Cobertura e revisões, por material/fábrica, com ciclo padrão de 90 dias, aviso de 14 dias e prioridade para itens sem aferição concluída.
- Perfis de acesso por usuário, fábrica de origem, consulta global/opcionalmente local, edição e validação autorizadas. Filtro global no servidor, aplicado também a pesquisas/APIs, análises e contadores.
- Login admin convertido para pcicilini com ID/senha/histórico preservados; victorio configurado para C003. Novas senhas são geradas no primeiro uso local, sem senha fixa no código.
- Tela Administração > Gerenciar acessos por fábrica.
- Login direto no painel/destino autorizado; antiga rota de transição retorna apenas redirecionamento.
- Controle de restauração da rolagem no F5, mantendo o tratamento de histórico da navegação interna.

### Correções associadas

- Valores preparados para edição preservam a precisão dos tempos, inclusive máquina e microetapas; a exibição dos indicadores continua em minutos inteiros.
- Contagem de subitens usa filhos distintos no recorte autorizado.
- Arquivos de importação deixam de ser servidos como mídia pública sem autenticação.

### Migração e preservação

- Nova migração 0004: perfis, vínculos item/fábrica e atribuição explícita opcional de fábrica a roteiro.
- Vínculos legados de itens aproveitam as fábricas das aferições existentes. Itens antigos sem informação de unidade permanecem disponíveis nas fábricas ativas até configuração.
- A lista de fábricas nas colunas M/N não é interpretada como propriedade de cada roteiro. Roteiros sem atribuição explícita continuam compartilhados.
- Bancos originais da pasta principal acompanham a entrega sem alterações de testes; migração/renomeação de usuários ocorre no primeiro BAT.
- Distribuição com uma única pasta operacional; cópia interna duplicada retirada desta distribuição, preservada na baseline anterior.

### Validação

35 testes automatizados aprovados; migrações/bootstraps sobre cópias das duas bases, contagens de negócio e senha/ID do administrador preservados; dois servidores simultâneos e cookies HTTP separados; seed bloqueado em REAL; verificações isoladas de JavaScript para F5 e armazenamento. A instalação nova e a importação CSV foram verificadas separadamente. Limites em docs/VALIDACAO_ATUALIZACAO.md.

Os BAT não foram executados nativamente no Windows e não houve homologação visual em navegador executável neste ambiente.


## GT-BL-20261021 — 21/10/2026

Revisão documental 1.0.0. Versão funcional do código recebido: não declarada de forma consolidada.

### Adicionado

- `PROJECT_CONTEXT.md`: Mapa Mestre com arquitetura, fluxos, dados, regras, interface, persistência, funções críticas e limitações.
- `ARCHITECTURE.md`: mapa de módulos, rotas e relacionamentos.
- `docs/ANALISE_INICIAL.md`: diagnóstico e recomendações priorizadas.
- `docs/VALIDACAO.md`: evidências e limites das verificações executadas.
- `docs/ARQUIVOS.md`: inventário do código próprio com responsabilidades e símbolos.
- `docs/BASELINE_INFO.json` e `docs/BASELINE_MANIFEST.csv`: identificação e hashes SHA-256 dos arquivos originais.
- `LEIA_A_ANALISE.txt`: orientação para localizar a documentação e iniciar o sistema pelo fluxo existente.

### Preservado

Todos os arquivos recebidos no ZIP correto, incluindo código, dados, bancos, configurações, recursos, dependências, logs e segunda cópia interna. A pasta principal é a referência operacional; a interna permanece preservada. As evidências de validação provêm de cópias de trabalho isoladas e não foram gravadas nos bancos entregues.

### Alterações funcionais e migrações

Nenhuma. Os achados identificados permanecem na baseline e estão documentados para evolução posterior. O anexo anterior não foi usado para compor esta entrega.

### Validação

Sintaxe de Python/JavaScript, compilação de templates, checks Django, coerência das migrações, integridade SQLite, leitura da planilha fornecida, renderização HTTP e fluxos de negócio em bases isoladas. Preparação de banco vazio e repetição do seed sem duplicação de contagem. A execução visual no navegador e os inicializadores Windows permanecem pendentes; demais limites em `docs/VALIDACAO.md`.
