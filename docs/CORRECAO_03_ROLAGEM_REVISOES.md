# Correção 03 — rolagem nos cards de Cobertura e revisões

Data: 26/10/2026. Entrega: `20261026.1`, com as correções 01 e 02 incorporadas.

Prioridade 1, Prioridade 2, Planejamento e Referência vigente passam a usar o fluxo de filtros da própria tela, identificado por `data-filter-link`. Alteram a situação consultada e o conteúdo, preservando a posição da página. O histórico atual é atualizado sem navegação completa.

A posição de rolagem é lida imediatamente antes de trocar o conteúdo, incluindo eventual rolagem manual durante a consulta. O conteúdo recebe a altura mínima necessária para que uma lista menor ou vazia não faça o navegador reduzir o deslocamento. A reposição usa comportamento instantâneo, sem animação de rolagem. Ao navegar normalmente para outra aba, o gerenciamento habitual de rolagem permanece.

Arquivos funcionais: `templates/core/reviews/list.html`, `static/js/script.js`; versão de recursos e assinatura em `templates/base.html` e `gestao_tempos/settings.py`. Sem alteração de modelo, migração ou registros de negócio.

O JavaScript da navegação foi exercitado com DOM/HTTP controlados para os quatro cards, resultados vazios, invalidação de cache e troca de fábrica. Todos preservaram o deslocamento vertical testado; uma navegação normal voltou ao topo. A renderização HTTP confirmou os quatro links conectados e os dados filtrados por situação/fábrica. Os 47 testes Django passaram novamente.

Ver `VALIDACAO_20261026.md` para evidências e limites. A execução visual em navegador e os inicializadores nativos Windows continuam sem homologação neste ambiente.
