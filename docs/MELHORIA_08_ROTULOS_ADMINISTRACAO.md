# Melhoria 08 — Administração e nomes de navegação

Versão 20261027.3, de 27/10/2026, entregue no ZIP 20261027-v3, sobre a base 20261027-v2 sem refatoração visual.

1. Acompanhar aferições, na Atividade operacional da Administração, ocupa toda a largura disponível do rodapé. Reutiliza exatamente panel-footer/admin-access-actions e btn/btn-access, já usados por Configurar perfis de acesso. Não foi criado outro CSS; os dois botões compartilham largura, espaçamento e estilo.
2. O subtítulo Navegação operacional do sidebar passa a Operacional, mantendo Menu principal.
3. Nova importação passa a Importar planilha na lista de Importações, no botão da prévia e no breadcrumb do formulário. O mesmo nome já era usado em Roteiros. Destinos e condições de autorização permanecem iguais.

A breve descrição da Auditoria na Administração deixa de citar registros automáticos de limpeza, conforme o comportamento definido na melhoria 07.

## Validação

91 testes existentes aprovados, check Django e 32 templates compilados. HTML renderizado por HTTP em banco TESTE isolado conferiu o componente comum de largura, o subtítulo, a ação na lista/formulário/Roteiros e a restrição de importar para usuários da unidade. A prévia também teve seu texto conferido no template e foi compilada. Sem testes novos para alterações de texto/layout.

CSS e JavaScript, modelos, serviços, migrações, corpus de pesquisa e bancos originais são idênticos aos da entrega 20261027.2. A consulta e a escrita por fábrica, a limpeza exclusiva de pcicilini e os cálculos permanecem iguais. Não houve migração ou dependência nova. Sem renderização visual em navegador/Windows nesta etapa.
