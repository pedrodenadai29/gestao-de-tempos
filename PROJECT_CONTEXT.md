# Mapa Mestre — Gestão de Tempos

**Versão de entrega: 20261027.3 — 27/10/2026. Base entregue: 20261027.2, sem refatoração visual.** A evolução mantém as quatro melhorias da etapa 06 e todas as anteriores. O ZIP dessa base permanece preservado. A INSTRUÇÃO MESTRE e a baseline GT-BL-20261021 continuam sendo as referências do projeto.

## Melhoria 08 — largura dos botões e nomes da navegação

Na Administração, Acompanhar aferições usa exatamente as classes e o rodapé de Configurar perfis de acesso: ocupa a largura disponível com o mesmo espaçamento e estilo. O componente existente é reaproveitado, sem CSS novo. A descrição da Auditoria deixa de mencionar ocorrências de limpeza, coerente com a etapa 07.

O subtítulo do sidebar passa de Navegação operacional para Operacional. A ação Nova importação passa a Importar planilha na lista de Importações e na prévia; o breadcrumb do formulário usa o mesmo termo da ação já existente em Roteiros. URLs, permissões e o fluxo de importação não foram alterados.

91 testes existentes aprovados, check Django, 32 templates compilados e conferência de HTML por HTTP em banco isolado. Conferidos o padrão comum do botão, os nomes e a ausência do botão de importar para usuário da unidade. Nenhum teste novo, migração ou dependência foi acrescentado. Cálculos, serviços, auditoria e bancos originais permanecem iguais aos da entrega 20261027-v2. Sem validação visual em navegador/Windows nesta etapa. O ZIP 20261027-v3 consolida estas alterações e todas as correções anteriores, sem refatoração visual. Ver docs/MELHORIA_08_ROTULOS_ADMINISTRACAO.md e docs/VALIDACAO_MELHORIA_08.json.

## Melhoria 07 — observação de revisões e limpeza definitiva da auditoria

Retirado somente o bloco “Como o aviso funciona” da tela Cobertura e revisões. O cálculo do ciclo de 90 dias, a prioridade dos itens não aferidos, os cards, filtros, contadores e comportamento de rolagem permanecem iguais.

A limpeza agora exclui fisicamente os registros confirmados de AuditLog, sem gerar cópia JSONL, link/download, parâmetro backup ou uma nova ocorrência da própria limpeza. Aferições, etapas, microetapas, pareceres, cadastros, vínculos e perfis não são removidos. Com os registros confirmados excluídos, a lista apresenta o estado vazio; registros de limpezas antigas também são removidos. A proteção continua exclusiva de pcicilini ativo e com acesso administrativo completo, tanto na tela como no serviço.

A confirmação mantém POST/CSRF e o texto LIMPAR AUDITORIA. O motivo foi retirado porque não há ocorrência a registrar. O token assinado de 15 minutos delimita os IDs existentes ao abrir a confirmação e vincula usuário, perfil e instância. Atividades posteriores são preservadas e repetir a mesma confirmação não as remove. O alcance global continua explícito, independentemente dos filtros. A rota antiga de cópias não existe mais; arquivos privados criados por versões anteriores não são apagados automaticamente.

91 testes Django aprovados, check sem problemas, nenhuma migração nova e 32 templates compilados. HTTP em cópias isoladas REAL/TESTE confirmou histórico vazio, preservação de todos os campos/tabelas de negócio e bloqueio de victorio. As bases originais permanecem com os mesmos hashes. Sem execução nativa no Windows ou conferência visual em navegador nesta etapa. O ZIP 20261027-v2 consolida esta melhoria e todas as anteriores sobre a base sem refatoração visual. Ver docs/MELHORIA_07_HISTORICO_AUDITORIA.md e docs/VALIDACAO_MELHORIA_07.json.

## Melhoria 06 incorporada — ações de registro, parecer e Administração

Materiais e aferições usam o mesmo componente `record-actions`: dimensões, ícones, espaçamento, foco e adaptação de largura padronizados. Excluir aferição passa ao mesmo estilo de contorno de Apagar item. A ação primária fica ao final, e o status da aferição aparece junto aos metadados. Os bloqueios de edição de validadas e as permissões existentes continuam aplicados.

A Validação da Engenharia usa `validation-facts` com rótulos à esquerda e todos os valores à direita, inclusive metadados, carimbo/data, badges, tempos e desvio. Evidências do formulário e o valor proposto também seguem o alinhamento à direita. Não há mudança nos cálculos.

A etapa 06 introduziu a limpeza exclusiva de pcicilini. Seu antigo fluxo de cópia anterior e ocorrência de limpeza foi substituído pela melhoria 07 descrita acima. A documentação histórica da etapa 06 registra o comportamento daquela versão.

A Administração exibe apenas Configurar perfis de acesso no bloco Acessos. Criar login continua disponível na própria lista de perfis, preservando o fluxo. O assistente foi atualizado para 32 tópicos; o novo link de limpeza só é oferecido a pcicilini e nunca executa a limpeza pelo chat.

88 testes Django aprovados (75 anteriores + 13 específicos), checks/migrações sem alterações e 31 templates compilados. Renderização HTTP conferiu detalhes em rascunho, concluída e validada, cabeçalho de materiais, Administração e a prévia de limpeza sem remover registros. Os bancos originais foram conferidos por hash e não foram alterados. CSS foi revisado; não houve renderização visual em navegador/Windows nem homologação PostgreSQL. Ver `docs/MELHORIA_06_BOTOES_AUDITORIA.md` e `docs/VALIDACAO_MELHORIA_06.json`.


## Melhoria 05 incorporada — interface, exclusão, contadores, pesquisa e perfis

O seletor global e as listas pesquisáveis fecham ao sair com o mouse, com 180 ms de tolerância para atravessar a distância até o menu. Reentrar cancela o fechamento. Toque mantém os controles explícitos; Escape e clique fora continuam disponíveis. As escolhas não são desfeitas.

Aferições têm Excluir aferição no detalhe, inclusive quando validadas. GET abre a confirmação; POST exige CSRF, motivo de 5–1.000 caracteres e confirmação. A exclusão lógica registra autor/data/motivo, preserva etapas e pareceres e retira o registro das consultas, análises, pesquisas e contadores. O gerenciador padrão retorna apenas aferições ativas; `all_objects` é reservado ao histórico. Auditoria restrita inclui eventos das aferições excluídas. A fila de revisão recua à evidência restante mais recente. O seed reconhece registros excluídos e não os recria ao abrir o TESTE novamente.

O número 350 anterior representava apenas pendências de validação. O menu Aferições agora apresenta todas as aferições ativas, incluindo rascunhos e validadas. Cobertura e revisões apresenta o total de combinações material/fábrica sem aferição concluída ou com revisão vencida. O contador usa EXISTS em consulta limitada ao recorte, sem montar a fila inteira. Contadores são renovados na navegação, retorno à janela e a cada 45 segundos com a janela visível; respostas de outro escopo são descartadas. Não há alerta global de cobertura.

A configuração de usuário tem dois perfis explícitos: Administrador geral (consulta/alteração em todas) e Administrador da unidade (consulta/alteração somente na unidade do funcionário, obrigatória). Ambos podem incluir, editar, excluir e validar aferições no escopo autorizado. Os antigos toggles separados saíram da interface; flags internas continuam por compatibilidade. A migração 0005 normaliza perfis existentes, prepara pcicilini global e restringe victorio a C003. Senhas, IDs e histórico são preservados. Administradores da unidade não recebem acesso à administração técnica nem a manutenção de cadastros compartilhados. Os dois botões de Acessos têm fundo branco e texto preto; os quadros de governança são informativos.

O cabeçalho troca a ordem de tema/tela cheia e acrescenta Assistente de Tempos. A primeira etapa é recuperação local: 31 tópicos versionados em `core/knowledge/system.json`, busca lexical BM25 com aliases e fontes, busca de registros nos querysets autorizados e estatísticas consultadas no momento. Links abrem a navegação existente; textos são renderizados como texto, sem HTML de registros. A conversa fica somente na memória do navegador e é limpa ao mudar fábricas; respostas antigas são rejeitadas. Sem modelo de IA, embeddings, consulta externa ou alteração de dados pelo chat. O contrato de fontes/recorte já permite evolução futura de RAG; ver `docs/ASSISTENTE_CONHECIMENTO.md`.

75 testes Django, verificação de migrações e sintaxe JS aprovados. Funções JavaScript reais foram exercitadas com DOM/HTTP controlados, incluindo mouse/toque, chat, links seguros e rejeição de respostas antigas. Atualização e renderização de 30 templates em cópias REAL/TESTE preservaram as contagens de negócio e o antigo administrador. Bancos originais permanecem byte a byte. Windows/BAT e renderização visual em navegador não foram executados. Ver `docs/MELHORIA_05_INTERFACE_ACESSOS.md` e `docs/VALIDACAO_MELHORIA_05.json`.


## Correção 04 incorporada — seleção global de várias fábricas

A barra permite Todas, uma fábrica ou um conjunto, com busca por código/nome, caixas de seleção e resumo. Usa HTML nativo, CSS adaptável aos temas e JavaScript próprio. A seleção é automática, sem Aplicar, linha de atualização ou texto de permissões. As escolhas continuam disponíveis durante a consulta; POSTs são serializados e uma resposta anterior não aparece se a escolha já mudou.

O servidor guarda uma lista de IDs ou ALL na sessão por usuário, com compatibilidade para valores unitários antigos. `active_factory_ids=None` representa consulta global; uma tupla representa o conjunto exato, inclusive vazio quando a seleção deixa de ser válida. `active_factory_id` permanece somente para o caso unitário. `factory_scope_key` usa IDs ordenados separados por vírgula e identifica caches, filtros e rascunhos. IDs desativados/removidos não ampliam a consulta para Todas. O filtro não altera a permissão de escrita.

Visão Geral, listas, buscas, comparações, auditoria e revisões usam a união do conjunto autorizado. Roteiros/operações compartilhados contam uma vez no conjunto. Análise e Decisão usa exclusivamente o filtro superior; o recorte próprio e a leitura de parâmetros antigos de fábrica foram removidos. O aviso global de Cobertura de aferições foi retirado, inclusive o contador lateral; o resumo é calculado somente nessa aba.

55 testes Django aprovados. O JavaScript foi exercitado com DOM/HTTP controlados: grupos, alterações rápidas, busca com acentos, teclado, cache e rolagem. HTTP na massa TESTE confirmou 501/51/101 aferições para Todas/uma/duas fábricas e 500/50/100 comparações. As 50 referências compartilhadas permaneceram sem duplicação. Ver `docs/CORRECAO_04_MULTIPLAS_FABRICAS.md`. Os bancos originais permanecem inalterados. A correção integra o ZIP 20261026.2, com metadados e manifesto atualizados.

## Correção 03 incorporada — cards de Cobertura e revisões

Prioridade 1, Prioridade 2, Planejamento e Referência vigente usam `data-filter-link` e passam pelo mesmo fluxo de filtros da tela, mantendo a posição horizontal/vertical e substituindo apenas o conteúdo. O deslocamento é lido no momento de montar o resultado, preservando também uma rolagem feita enquanto a requisição estava em andamento. A altura mínima do conteúdo mantém o espaço necessário para que resultados curtos ou vazios não forcem o navegador a reduzir a rolagem. A navegação comum entre módulos mantém seu comportamento de iniciar no topo.

As quatro situações foram verificadas pelo JavaScript de navegação com DOM/HTTP controlados, incluindo resultado vazio, descarte de cache e navegação normal. Os 47 testes Django passaram novamente; atualização de cópias REAL/TESTE e renderização dos quatro cards por HTTP preservaram as contagens e o escopo. Detalhes em `docs/CORRECAO_03_ROLAGEM_REVISOES.md` e `docs/VALIDACAO_20261026.md`.

## Correção 02 incorporada — filtro global e Administração

O seletor não exibe o ambiente nem o botão Aplicar. A troca faz POST autenticado com CSRF e busca novamente apenas o conteúdo da aba atual, mantendo o shell, o tema, a posição de rolagem e filtros compatíveis. O destino usa a URL atual da navegação dinâmica, inclusive subpáginas de Administração e Importações. Um detalhe que não pertence à nova fábrica retorna à lista do mesmo módulo. Filtros locais de fábrica, paginação e referências indisponíveis são retirados para não ocultar os dados do novo recorte.

O cache anterior é descartado e respostas antigas são rejeitadas por revisão de escopo. Avisos, contadores do menu e componentes da página são atualizados; componentes de páginas pré-carregadas só são inicializados quando montados. Em falha de rede, a área anterior não fica disponível para edição sob um escopo incerto e há uma tentativa de atualização sem recarregar o documento. Na Administração, o gerenciamento de acessos fica no bloco Usuários e permissões.

Roteiros/ operações de uma fábrica consideram vínculos explícitos. Roteiros sem fábrica são exibidos apenas na consulta global. A base REAL recebida tem 17.833 roteiros sem vínculos de fábrica; eles não compõem os totais de uma unidade até serem associados. A massa TESTE possui seus 50 roteiros explicitamente vinculados a todas as dez fábricas; nesse caso, 50 roteiros/150 operações em cada fábrica é consistente com os dados. Não se inventaram vínculos nem alteraram os bancos originais. Há 47 testes Django aprovados, verificações HTTP dos dois bancos e testes do JavaScript de navegação. Detalhes em `docs/CORRECAO_02_FILTRO_FABRICA.md`.

## Correção 01 incorporada — entrada após o login

Removidas as animações que revelavam o shell, menu e conteúdo em até 800 ms. O POST de login continua imediato e nativo, com CSRF e destino autorizado; o botão passa a mostrar “Entrando…” no envio, bloqueia submissões duplicadas e volta ao estado inicial ao retornar pelo histórico. A validação de senha permanece a do Django.

O painel reúne os quatro contadores de aferições em uma consulta e carrega os totais de todos os roteiros de referência em uma consulta agrupada, mantendo operações ativas, referências escolhidas ou primárias e o filtro global de fábrica. Em cópias dos bancos, o total de consultas do painel passou de 70 para 18 no TESTE e de 18 para 15 no REAL, com os mesmos indicadores e registros apresentados. Na validação dessa etapa, passaram 37 testes automatizados, além dos testes isolados do formulário JavaScript. Evidências, tempos e limites em `docs/CORRECAO_01_LOGIN.md`.

A entrega 20261026.1 reúne as correções 01, 02 e 03. `docs/RELEASE_INFO.json` e `docs/RELEASE_MANIFEST.csv` identificam o novo pacote. Os bancos distribuídos continuam com os mesmos bytes da entrega anterior; verificações usam somente cópias isoladas.

## Finalidade e tecnologias

Aplicação de cronoanálise industrial: importa roteiros por arquivo, organiza produtos/conjuntos/peças, registra aferições por fábrica, compara os tempos observados com referências de roteiro e preserva o parecer da Engenharia.

Python 3.12+, Django 6.0.x (6.0.8 incluído), HTML/templates Django, CSS, JavaScript próprio, openpyxl/XLSX, xlrd/XLS e CSV. SQLite nos inicializadores; PostgreSQL continua configurável, sem homologação nesta entrega. Não há chamada de API SAP ou gravação automática no ERP. O `index.html` é um template Django e depende do servidor.

## Mudanças desta versão

1. REAL e TESTE têm portas, bancos, cookies, sessões, armazenamento local, filtros e logs independentes; o inicializador confirma a identidade do servidor antes de reutilizá-lo.
2. Cobertura e revisões por item/fábrica, com ciclo de 90 dias, aviso antecipado de 14 dias e prioridade inicial para itens sem aferição concluída.
3. Perfis de administrador geral ou da unidade definem consulta e alterações autorizadas. O filtro global é aplicado no servidor e não concede permissão de escrita.
4. Login direto no destino autorizado; a antiga rota de transição apenas redireciona, sem tela intermediária.
5. F5 assume o controle da restauração de rolagem e posiciona no topo; a navegação interna continua com seu gerenciamento de histórico.
6. Ao adaptar os fluxos de revisão e consulta, foram corrigidas a perda de precisão no carregamento de uma edição e a contagem de subitens multiplicada por joins.

## Pacote e baseline

A entrega usa uma única pasta operacional. A cópia interna duplicada do ZIP recebido não é distribuída novamente; seus códigos eram iguais e seus bancos de teste diferiam em sessões/metadados. A baseline original permanece identificada pelos documentos e hashes recebidos. O ambiente Python de terceiros da pasta principal pode acompanhar a distribuição, sem incorporar a segunda cópia.

Os bancos que acompanham o pacote são os arquivos originais da pasta principal, sem registros usados nos testes desta evolução. A primeira execução do BAT faz backup se houver migração pendente, aplica `0004` e prepara os acessos. Os dados operacionais não são apagados. Não houve cópia de dados TESTE para REAL.

## Estrutura principal

| Componente | Responsabilidade |
| --- | --- |
| `iniciar-gestao-tempos-real.bat` | Seleciona explicitamente REAL |
| `iniciar-gestao-tempos-teste.bat` | Seleciona explicitamente TEST |
| `iniciar-gestao-tempos.bat` | Inicialização comum, backup, migração, perfis, assinatura e servidor |
| `manage.py`, `gestao_tempos/settings.py` | Comandos e configuração do perfil |
| `gestao_tempos/urls.py`, `core/urls.py` | Rotas de autenticação, negócio, APIs e arquivos protegidos |
| `core/models.py` | Entidades, vínculos e restrições |
| `core/access.py` | Política única de consulta e escrita por fábrica |
| `core/middleware.py` | Perfil e filtro global por requisição |
| `core/reviews.py` | Amostra mais recente, prioridade, prazo e contadores de revisão |
| `core/views.py` | Telas, endpoints e orquestração |
| `core/forms.py` | Validações e escolhas limitadas pelo perfil |
| `core/services.py` | Salvamento, conclusão, validação e auditoria transacionais |
| `core/importer.py` | Leitura, pré-análise, hash e importação incremental |
| `core/analytics.py` | Normalização, desvios, mediana e diagnóstico |
| `core/context_processors.py` | Escopo, avisos, contadores e contexto do ambiente |
| `core/management/commands/` | Bootstrap, seed, carga, backup e assinatura do ambiente |
| `templates/core/access/`, `templates/core/reviews/` | Novas telas de acessos e cobertura/revisões |
| `templates/`, `index.html`, `static/` | Interface e navegação contínua existente |
| `core/tests/` | Testes de acesso, revisão, login e preservação de precisão |

## Perfis REAL e TESTE

| Aspecto | REAL | TESTE |
| --- | --- | --- |
| URL padrão | `http://127.0.0.1:8000` | `http://127.0.0.1:8001` |
| Banco | `gestao_tempos_real.sqlite3` | `gestao_tempos_teste.sqlite3` |
| Massa demonstrativa | Bloqueada inclusive no comando de seed | Habilitada, com geração idempotente |
| Arquivo de acesso inicial | `acessos-iniciais-real.txt` | `acessos-iniciais-test.txt` |
| Backup anterior a migração | `backups/real/` | `backups/test/` |
| Log da aplicação | `gestao_tempos_real.log` | `gestao_tempos_test.log` |

Cookies de sessão/CSRF incluem perfil e identificação da pasta da instância. LocalStorage/SessionStorage recebem o mesmo namespace de instância/perfil. Filtros incluem usuário e recorte de fábrica; rascunhos de nova aferição incluem usuário e recorte. O navegador não restaura os rascunhos antigos sem identificação de ambiente, evitando reaproveitar um rascunho de teste em REAL.

O endpoint público `/api/ambiente/` retorna somente aplicação, perfil, versão e assinatura opaca, sem caminho de banco ou credenciais. O inicializador compara a assinatura esperada e recusa abrir um servidor de outro perfil, versão ou pasta. Portas ocupadas por versões antigas geram orientação de encerramento, sem matar processos automaticamente.

## Usuários e permissões

`UserFactoryAccess` relaciona usuário a fábrica de origem e flags `can_view_all`, `can_edit_all`, `can_validate`. A edição global exige consulta global. Um acesso restrito precisa de fábrica de origem. Usuários sem perfil não recebem acesso operacional por padrão; superusuários existentes têm fallback de recuperação até o bootstrap.

| Login preparado | Consulta | Edição | Validação |
| --- | --- | --- | --- |
| `pcicilini` | Todas as fábricas | Todas | Todas |
| `victorio` | Somente C003 — RIO PRETO I | Somente C003 | Somente C003 |

O antigo `admin` é renomeado para `pcicilini`, preservando ID, hash de senha e vínculos históricos. Se já houver ambos, a conta legada é inativada, sem apagar seu histórico. Outros usuários recebidos permanecem preservados. A nova conta `victorio` recebe senha aleatória criada no primeiro uso local e registrada no arquivo de acessos do perfil. A senha não está escrita no código ou previamente preenchida na entrega.

O menu **Administração → Configurar perfis de acesso** configura login, senha, perfil, unidade do funcionário e ativação. O perfil da unidade limita conjuntamente a consulta e as alterações à origem; o geral atua em todas. O usuário não pode retirar seu próprio acesso global/ativação pela tela e se bloquear administrativamente.

`FactoryScopeMiddleware` confere o perfil em toda requisição. A seleção global pode restringir a consulta, nunca ampliar a autorização do perfil. `access.py` limita querysets de aferições, catálogo, referências vinculadas, auditoria, pesquisas, APIs e análises. Views e serviços verificam a escrita por fábrica, inclusive em POSTs forjados ou acesso por URL direta. A administração técnica também exige edição global.

## Dados de fábrica e cadastros compartilhados

O catálogo tem vínculo N:N com as fábricas onde o material será aferido. A fila de revisão usa esse cadastro de aplicabilidade. Novos itens precisam de fábrica; um editor restrito cadastra automaticamente na sua origem. Na migração, itens com aferições recebem as fábricas já observadas. Itens antigos sem aferição e sem informação de unidade preservam visibilidade nas fábricas ativas até ajuste pelo administrador. Não é permitido remover do item uma fábrica que já possui aferições.

Um item exclusivo de C003 pode ser editado por `victorio`. Um cadastro compartilhado com outras unidades exige edição global, pois mudar sua descrição ou suas associações afetaria outras fábricas. As aferições do item compartilhado continuam editáveis de acordo com a fábrica de cada registro.

Roteiros admitem atribuição explícita de fábricas na administração técnica. Sem atribuição, aparecem somente em Todas as fábricas; não são contabilizados nem listados em uma unidade específica. Um roteiro pode atender várias unidades, contando uma vez em cada recorte aplicável. **As colunas M e N da planilha são tratadas como cadastro de fábricas, sem inferir que cada roteiro pertence à fábrica da mesma linha.** Arquivos/lotes globais de importação só são expostos a quem pode consultar todas as unidades; sua edição/carga exige edição global.

## Modelo e persistência

Permanecem `Organization`, `Factory`, `ImportBatch`, `Route`, `RouteVersion`, `RouteOperation`, `RouteOperationVersion`, `CatalogItem`, `ItemRouteLink`, `FieldMeasurement`, `MeasurementStep`, `MeasurementSubstep`, `MeasurementValidation` e `AuditLog`. `0004_factory_access_and_reviews` acrescenta fábricas de item/roteiro, `UserFactoryAccess`, preparação dos vínculos legados e caminho de upload por perfil. `0005_operational_admins_and_measurement_deletion` acrescenta a exclusão lógica e normaliza os perfis administrativos por unidade. Não modifica tempos nem remove registros existentes.

Código de item é único; roteiro usa `source_key`; operação usa roteiro/código/descrição/grupo de máquina. Há no máximo um roteiro principal por item. Relações históricas são protegidas. A hierarquia valida ciclos e sua exibição continua limitada a oito níveis.

O banco é a fonte oficial do estado. Rascunho local é apenas recuperação do formulário antes do salvamento. Não foi introduzido IndexedDB nem sincronização com serviços externos. Sessões continuam com timeout de 30 minutos e expiração ao fechar navegador, apoiadas por heartbeat e atividade do frontend.

## Cálculos preservados

- Tempos persistidos em segundos com Decimal; importação SS × 1, MM × 60, HH × 3.600.
- Tempo homem por peça: tempo medido da macroetapa × pessoas ÷ quantidade da macroetapa.
- Tempo decorrido por peça: tempo medido ÷ quantidade da etapa.
- O total da aferição soma as macroetapas; a quantidade total do cabeçalho não substitui os divisores das etapas.
- Microetapas detalham a execução e não somam automaticamente ao total macro.
- Preparação, homem e máquina permanecem separados; setup não é amortizado por lote automaticamente.
- Desvio: `(aferido − roteiro) / roteiro × 100`; referência zero resulta em desvio indisponível.
- Classes por desvio absoluto: até 5% adequado; até 10% atenção; até 20% divergente; acima de 20% crítico.
- Comparação multifábrica usa a aferição não rascunho mais recente de cada fábrica no recorte; Analytics considera todas as comparáveis no recorte.
- Mediana, desvio padrão populacional, amplitude e diagnósticos existentes permanecem de apoio à Engenharia.

A exibição dos indicadores segue minutos inteiros. O valor preparado para edição agora preserva frações; 90 segundos carregam como 1,5 minuto, sem mudar para 2 minutos. O campo oculto de máquina recebe o mesmo cuidado.

## Revisões periódicas

O ciclo padrão é **90 dias**, recomendação operacional para tempos relativamente estáveis, sem caráter de exigência normativa. Isso oferece uma checagem trimestral sem competir excessivamente com a primeira cobertura. Avisos antecipam o vencimento em 14 dias; mudanças de método, máquina ou ferramental justificam antecipar a aferição.

`CatalogItem.factories.through` fornece as combinações aplicáveis. Subqueries localizam a última aferição por item/fábrica nos status `CONCLUDED`, `UNDER_REVIEW` ou `VALIDATED`, ordenando data/ID. Rascunho não conta como cobertura e não renova prazo. A data da medição, não a data de validação do parecer, define o próximo ciclo.

Ordem da fila: sem aferição concluída → vencida (mais antiga primeiro) → vencendo em até 14 dias → em dia. No próprio dia do vencimento, o item já entra na fila de revisão. A contagem é por combinação de material/fábrica. Uma aferição nova concluída renova somente essa combinação.

Avisos aparecem automaticamente nas páginas autenticadas, no menu e em **Cobertura e revisões**. Não há envio de mensagens, agendamento externo ou necessidade de serviço de tarefas. A consulta calcula a situação atual. `MEASUREMENT_REVIEW_DAYS` permite ajuste técnico do intervalo, com padrão 90.

## Fluxos e componentes críticos

1. Inicializador seleciona perfil → valida ambiente/dependências → backup se necessário → migração → bootstrap/seed permitido → assinatura → servidor correspondente.
2. Login Django abre diretamente o destino interno autorizado. A transição antiga retorna redirecionamento compatível.
3. Catálogo registra aplicabilidade por fábrica e referências de roteiro.
4. Aferição seleciona item/fábrica/roteiro compatível → salva etapas/microetapas → rascunho no banco → conclusão → validação autorizada.
5. Aferição validada permanece bloqueada para edição; recomenda-se nova aferição. Ao editar concluída/em análise, volta a rascunho.
6. Revisões usam as últimas aferições concluídas por unidade e priorizam ampliar a cobertura.

Funções sensíveis: `policy_for`, `visible_*`, `require_*_editor`, `review_queryset`, `save_measurement`, `conclude_measurement`, `validate_measurement`, `_resolve_analysis_route`, `route_source_key`, `_operation_key`, `execute_import`, `measurement_metrics`, `_step_to_form_row`, `initSmoothNavigation`, `initPageScope` e o editor de aferições.

O frontend mantém o shell, troca `.page-content` por fetch e usa cache de até 24 páginas. A troca do filtro global faz POST em JSON, invalida todas as páginas do recorte anterior, descarta respostas atrasadas e atualiza apenas o conteúdo da aba e os contadores do menu. Filtros e rascunhos usam a chave canônica do conjunto. POSTs de mudanças rápidas são serializados; a última escolha é a que aparece. Não há texto de carregamento sob o seletor. O fallback de rede dessa troca mostra uma tentativa de atualização dentro da página; a navegação completa fica restrita à expiração de autenticação. Temas, busca, feeds, gráficos HTML/CSS/SVG, voz, tela cheia e componentes existentes foram preservados.

## Dados recebidos e validação

REAL: 17.833 roteiros, 51.736 operações, 55 fábricas, nenhum item ou aferição, quatro importações. TESTE: 50 itens, 50 roteiros, 150 operações, 501 aferições, 1.503 etapas e 3.001 microetapas. Essas quantidades de negócio foram preservadas nas simulações de atualização; a fábrica demonstrativa inicial passa a identificar C003/RIO PRETO I para permitir o teste do perfil restrito.

Há 55 testes automatizados de acesso, revisão, login, seleção, integridade de edição, carga do painel, escopo de roteiros/operações e mudança de fábrica. A navegação foi exercitada com DOM/HTTP controlados, incluindo cache, respostas atrasadas, filtros e falha/repetição; cópias dos bancos REAL/TESTE foram verificadas por HTTP. Na entrega anterior também foram executadas migrações, repetição de bootstrap/seed, dois servidores simultâneos com o mesmo conjunto de cookies HTTP e testes isolados de JavaScript para armazenamento/F5. Coerência das migrações e sintaxe foram verificadas.

**Limites:** não há navegador executável disponível neste ambiente; não foi declarada homologação visual, F5 manual em Chrome ou execução nativa dos BAT no Windows. PostgreSQL, voz, tela cheia, concorrência de gravação e expiração real de 30 minutos continuam pendentes. Detalhes em `docs/VALIDACAO_ATUALIZACAO.md`.

## Pontos conhecidos que permanecem

- Alterar descrição ou grupo de máquina muda a chave natural da operação e pode manter duas operações ativas na carga incremental; exige regra de reconciliação antes de corrigir.
- A comparação aponta ao roteiro atual, sem congelar o conjunto de tempos da época; parecer guarda desvio, mas indicadores atuais podem mudar após carga posterior.
- Auditoria registra eventos e alguns antes/depois, sem cópia integral de cada campo; o texto de assinatura na validação não é assinatura criptográfica.
- Há limites de autocomplete/blueprint e materialização em memória de análises; precisam de avaliação em volumes maiores.
- Cache de páginas não representa atualização em tempo real entre usuários.

Evoluções seguintes partem desta entrega, mantendo os dados, a segregação entre sistemas, os testes de permissão e os documentos atualizados.
