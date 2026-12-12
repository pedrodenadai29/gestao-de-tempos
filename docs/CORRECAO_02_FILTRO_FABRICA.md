# Correção 02 — filtro de fábrica e posição dos acessos

Data: 22/10/2026. Código em trabalho: `20261022.2`. Último ZIP enviado: `20261021.1`.
Estado: implementada e verificada; incorporada à entrega `20261026.1`. Inclui a correção 01.

## Comportamento

O seletor não mostra REAL/TESTE nem um botão Aplicar. Alterar a opção faz POST autenticado com CSRF para `/preferencias/fabrica/`, recebe JSON com escopo e destino, busca o conteúdo atualizado e substitui apenas `.page-content`. A aba ativa, o shell e a rolagem permanecem; os avisos e contadores do menu acompanham a seleção.

O destino vem da URL atual da navegação dinâmica. Filtros como busca, estado, tipo e origem permanecem; paginação e filtro local de fábrica são reiniciados. Item/roteiro que não pertence ao novo recorte é retirado dos parâmetros. Detalhes não disponíveis voltam à lista do próprio módulo, preservando a aba. Clientes convencionais continuam recebendo redirecionamento seguro, sem destino externo.

O cache anterior é descartado integralmente, inclusive páginas pré-carregadas. Cada consulta guarda a revisão do escopo; respostas atrasadas não podem repopular o cache após uma troca. A chave de filtros passa a usar o recorte atual. Os componentes de uma página pré-carregada só são inicializados quando ela é aberta. O evento de descarte existente preserva o rascunho de aferição sob a chave anterior.

Durante a atualização, o conteúdo anterior fica indisponível para interação. Se a rede falhar, ele é substituído por uma tentativa de atualização na própria aba: o POST pode ter sido confirmado pelo servidor mesmo que sua resposta se perca. Esse tratamento impede edições sobre dados de um escopo incerto. Expiração de autenticação segue o fluxo normal de login.

O botão **Gerenciar acessos por fábrica** agora integra as ações do bloco **Usuários e permissões**, junto de Gerenciar usuários, sem ocupar uma linha isolada antes do cabeçalho.

## Regra dos dados

Nos recortes de fábrica, roteiros, operações, buscas e listas consideram o vínculo explícito `Route.factories`. Roteiros sem fábrica não são atribuídos a todas as unidades por ausência de informação: ficam em **Todas as fábricas**. Um roteiro vinculado a várias unidades aparece uma vez em cada unidade correspondente e uma vez no total global.

A base REAL recebida tem 17.833 roteiros e 51.736 operações, sem vínculos de roteiro/fábrica. Portanto, a consulta global os apresenta e uma unidade específica não os contabiliza até o cadastro do vínculo pela administração técnica. As colunas M/N são cadastro de unidades e não comprovam a fábrica de cada roteiro.

A massa TESTE tem 50 roteiros explicitamente vinculados a todas as dez fábricas. Assim, 50 roteiros/150 operações em cada uma dessas unidades é correto para essa massa; as aferições, avisos e demais dados locais continuam filtrados. Os testes de regressão também usam roteiros exclusivos, compartilhados e sem fábrica para verificar reduções e zeros. Não foi alterada a massa demonstrativa para forçar números diferentes.

## Verificações

- **47 testes Django aprovados.** Os dez novos casos cobrem destinos de abas, filtros compatíveis, detalhes dentro/fora do recorte, fallback convencional, autorização, CSRF, roteiros sem fábrica, roteiros compartilhados e atualização de indicadores/avisos.
- JavaScript real da navegação executado com DOM e HTTP controlados: URL corrente de SPA, POST imediato, conteúdo substituído, ausência de navegação completa na troca, aba e rolagem preservadas, badges atualizados, cache limpo, resposta antiga descartada, armazenamento por fábrica e erro/repetição.
- Django Client em cópias REAL/TESTE: seleção global → fábricas → global, totais conferidos diretamente com os vínculos de banco, ausência de selo/botão no seletor e ação de acessos dentro do bloco de usuários.
- Regressões isoladas de login, F5, armazenamento por ambiente, sintaxe JavaScript e assinatura dos inicializadores preservadas.

Não houve mudança de modelo ou migração. Bancos originais permanecem byte a byte iguais aos da última entrega. As verificações de JavaScript usam ambiente controlado, não renderização visual em navegador; Windows, responsividade visual e execução real dos BAT continuam sem homologação neste ambiente.

## Arquivos e pacote

Código: `core/access.py`, `core/views.py`, `core/tests/test_factory_access_and_reviews.py`, `static/js/script.js`, `static/css/style.css`, `templates/base.html`, `templates/core/administration/index.html`, `gestao_tempos/settings.py`.

Esta etapa foi acumulada em 22/10 e incorporada ao pacote `20261026.1`, autorizado em 26/10. A documentação corrente, `docs/RELEASE_INFO.json` e `docs/RELEASE_MANIFEST.csv` foram atualizados para a entrega consolidada.
