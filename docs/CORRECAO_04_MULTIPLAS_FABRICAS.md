# Correção 04 — análise de uma ou várias fábricas

Data: 26/10/2026. Entrega: `20261026.2`. ZIP anterior: `20261026.1`.
Estado: implementada, verificada e incorporada à entrega consolidada.

## Interface

O filtro global permite Todas, uma fábrica e conjuntos de duas ou mais, com busca por código/nome, caixas de seleção e resumo dos códigos. A busca desconsidera acentos e mantém seleções que ficam fora do texto pesquisado. A lista permanece aberta para combinar unidades, aceita Escape e pode ser fechada pelo botão ou por clique externo. O botão Todas restaura a consulta global; retirar a última marcação também restaura Todas para quem tem esse acesso. Usuário limitado à própria fábrica conserva essa seleção.

Não há linha de carregamento abaixo da barra nem o texto de permissões anterior. O aviso Cobertura de aferições e seu contador lateral foram retirados; a aba mantém seus cards e filas. Análise e Decisão usa apenas a barra superior, sem Recorte da análise e sem aplicar filtros de fábrica de URLs antigas.

O CSS usa as variáveis dos temas existentes, largura adaptável, lista com rolagem própria, foco visível e hierarquia centrada na seleção. Nenhuma biblioteca visual foi adicionada.

## Escopo e consistência

A sessão guarda ALL ou IDs autorizados ordenados, aceitando o formato unitário anterior. O servidor valida todo o conjunto antes de gravar; um ID não autorizado rejeita a escolha inteira. A remoção/desativação de unidades não amplia a consulta para Todas. As permissões de escrita permanecem por perfil e fábrica: consultar um conjunto não autoriza modificar suas outras unidades.

Visão Geral, consultas, listas, comparações e revisões recebem o conjunto pelo mesmo caminho de autorização. Referências compartilhadas contam uma vez na união. Filtros, cache e rascunhos usam a identificação canônica do grupo; conjuntos diferentes não compartilham estado. As mudanças rápidas são serializadas: resultados intermediários não substituem a escolha mais recente. A troca continua sem navegação completa e mantém a rolagem.

O resumo de revisões é calculado somente na aba correspondente, eliminando consultas desnecessárias nas demais páginas. Não houve alteração de modelo ou migração.

## Verificação

**55 testes Django aprovados.** Oito novos cenários cobrem a união de fábricas, indicadores/listas/filas, referências compartilhadas, recorte único de análise, rejeição de conjuntos indevidos, seleção desativada, sessão antiga e rascunhos por grupo. Os testes anteriores continuam cobrindo login, precisão, conclusão/validação e regras de acesso.

JavaScript real da navegação executado com DOM/HTTP controlados: grupos, alterações rápidas, última seleção prevalecendo, cache, resposta atrasada, erro/repetição, busca sem acentos, manutenção das marcações durante a busca, Escape e rolagem dos quatro cards de revisões.

HTTP na massa TESTE conferiu os totais diretamente com as relações do banco:

| Seleção | Aferições | Comparações válidas | Roteiros | Operações |
| --- | ---: | ---: | ---: | ---: |
| Todas | 501 | 500 | 50 | 150 |
| Uma fábrica | 51 | 50 | 50 | 150 |
| Duas fábricas | 101 | 100 | 50 | 150 |

Os 50 roteiros de demonstração são compartilhados entre as dez unidades, portanto seu total não deve ser somado por fábrica. Na base REAL recebida, os roteiros seguem sem fábrica associada: aparecem em Todas até o cadastro do vínculo. Nenhum vínculo foi inventado ou alterado nos bancos originais.

**Limites:** sintaxe, templates, lógica e HTTP foram verificados; não houve navegador executável para homologar visualmente CSS/responsividade ou os BAT no Windows. Os bancos distribuídos anteriormente permanecem inalterados. Manifesto e identificação foram atualizados para o pacote `20261026.2`.
