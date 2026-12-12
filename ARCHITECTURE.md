# Arquitetura — Gestão de Tempos 20261027.3 — versão sem refatoração

A versão atual mantém Django/templates e acrescenta uma política de acesso aplicada no servidor.

```mermaid
flowchart TD
  B["Navegador e filtro global"] --> M["Autenticação e escopo por fábrica"]
  M --> V["Views e endpoints"]
  V --> S["Serviços transacionais"]
  V --> A["Análises e fila de revisões"]
  S --> D["Banco do perfil"]
  A --> D
  B --> L["Rascunhos e preferências do perfil"]
```

## Contratos principais

| Componente | Contrato |
| --- | --- |
| Wrappers REAL/TESTE | Fixam perfil e chamam o inicializador comum |
| Inicializador comum | Seleciona porta/banco; backup, migração, bootstrap e assinatura |
| FactoryScopeMiddleware | Revalida perfil e seleção global em cada requisição |
| access.py | Querysets de leitura e autorização de escrita compartilhados |
| Forms | Fábricas editáveis, item aplicável e referência compatível |
| Services | Verificam fábrica antes de salvar/concluir/validar; transação preserva consistência |
| reviews.py | Última aferição não rascunho por item/fábrica e priorização de cobertura |
| Context processor | Recorte, contadores e avisos coerentes com o acesso |
| Templates/JS | Contratos DOM existentes; namespace de dados por perfil e recorte |

Links com `data-filter-link`, incluindo os quatro cards de revisões, atualizam o conteúdo como filtros e preservam a rolagem. A altura mínima necessária evita que resultados menores reduzam o deslocamento do navegador; esse espaço é retirado ao abrir normalmente outra página em cache. A navegação entre módulos continua com seu gerenciamento próprio de histórico e rolagem.

## Dados compartilhados e locais

Organização e fábricas → catálogo com aplicabilidade por fábrica → aferições por item/fábrica → etapas e microetapas → validação técnica.

UserFactoryAccess mantém flags internas por compatibilidade. A interface deriva essas flags de dois perfis: geral ou da unidade, sempre com validação permitida no escopo de edição. O perfil local exige unidade de origem e restringe também a consulta. is_staff/is_superuser são reservados ao acesso geral; a política do servidor continua sendo a autorização operacional.

Roteiros importados sem atribuição explícita de fábrica aparecem apenas na consulta global. Nos recortes de unidade, listas, buscas, indicadores e operações consideram somente os roteiros vinculados à fábrica. O administrador pode atribuir fábricas pela administração técnica. A planilha M/N fornece cadastro de unidades, sem comprovar propriedade do roteiro da mesma linha. Itens compartilhados são alterados somente por quem possui edição global.

O seletor global faz POST com CSRF e recebe JSON com o escopo e a URL atual compatível. O cliente invalida o cache, rejeita respostas da revisão anterior, busca o documento atualizado e substitui apenas `.page-content`, sincronizando os avisos e contadores do menu. Detalhes fora do recorte voltam à lista do mesmo módulo. Falhas mostram uma tentativa de atualização na área de conteúdo. O shell e a aba permanecem; a assinatura REAL/TESTE continua no servidor, sem selo no seletor.

## Novas rotas

| Rota | Função |
| --- | --- |
| `/api/ambiente/` | Assinatura pública opaca para identificar servidor/perfil |
| `/preferencias/fabrica/` | POST autenticado com CSRF; valida seleção e retorna JSON com escopo/destino, ou redireciona clientes convencionais |
| `/revisoes/` | Cobertura, revisões vencidas/próximas e itens em dia |
| `/administracao/acessos/` | Usuários e perfis; exige edição global |
| `/administracao/acessos/novo/` | Novo acesso |
| `/administracao/acessos/<id>/` | Configuração do acesso |
| `/media/<caminho>` | Arquivo de lote autorizado, autenticado; sem mídia pública irrestrita |

Permanecem rotas de roteiros, itens, fábricas, aferições, comparação, Analytics, auditoria e APIs de pesquisa/blueprint/feeds/heartbeat. Todas passam pela política de escopo. A antiga `/login/transicao/` é apenas um redirecionamento de compatibilidade.

## Migração e recuperação

0001–0003 preservam o esquema anterior. 0004 acrescenta os vínculos e perfis e adapta o caminho de novos uploads. O bootstrap renomeia admin para pcicilini e prepara victorio. Não apaga aferições nem roteiros operacionais.

O banco acompanha a distribuição no estado recebido. Na primeira execução local, backup consistente SQLite é criado quando há migração pendente, seguido de migração e bootstrap idempotente. Recuperação deve usar o backup correspondente ao perfil e versão compatível do código.

## Limites mantidos

A chave natural de operação ainda contém descrição/GM; referências históricas não congelam os tempos do roteiro; PostgreSQL e execução visual/Windows não foram homologados nesta entrega. Consulte PROJECT_CONTEXT.md e docs/VALIDACAO_ATUALIZACAO.md.

## Seleção de conjuntos — correção 04

O filtro superior é a única seleção de fábricas da análise. A sessão guarda ALL ou uma lista validada de IDs; o middleware aceita sessões unitárias antigas e expõe active_factory_ids. Nenhuma seleção vazia/inválida amplia automaticamente para consulta global. Todos os querysets operacionais recebem a união autorizada; referências compartilhadas não são somadas por unidade. A escolha não concede permissão de escrita. Cache, filtros e rascunhos identificam o grupo, e POSTs rápidos são serializados. O resumo completo é calculado na aba de revisões; o contador lateral de pendências usa uma consulta EXISTS por recorte.

## Evolução 05

`0005` acrescenta deleted_at/deleted_by/deletion_reason em FieldMeasurement, sem excluir dados existentes, e adapta os perfis legados. O gerenciador padrão exclui removidas logicamente. Históricos usam all_objects explicitamente. Serviços de escrita relêem registros com bloqueio transacional; a exclusão preserva relações e registra DELETE_LOGICAL.

`/afericoes/<id>/excluir/` confirma por GET e efetiva por POST autenticado/CSRF. `/api/indicadores-menu/` fornece total de aferições ativas e pendências de cobertura no recorte. `/api/assistente/` é somente leitura: recuperação do corpus versionado e dos registros autorizados, resposta com fontes, links e factory_scope. Não há modelo gerador nem dados enviados para fora. O JS mantém o painel no shell e aborta conversas/respostas ao mudar fábricas. Ver docs/ASSISTENTE_CONHECIMENTO.md.

## Limpeza de auditoria — estado após a melhoria 07

can_clear_audit/require_audit_cleaner em access.py restringem a capacidade à conta pcicilini ativa e com privilégios administrativos completos. Outros administradores globais não recebem esse direito. View e serviço verificam a autorização; o serviço relê a conta dentro da transação.

/auditoria/limpar/ usa GET para a prévia e POST com CSRF e confirmação LIMPAR AUDITORIA. Token assinado inclui usuário, perfil, assinatura da instância e ID máximo, com validade de 15 minutos. O serviço executa DELETE somente nesses AuditLog e não grava outra ocorrência da limpeza. A operação não cria arquivos. Falha de banco reverte a exclusão; eventos posteriores à prévia não são removidos por reenvio. A tela informa o alcance global, independentemente dos filtros.

A rota /auditoria/copias/<nome>/ e o aviso/download de cópia foram removidos. Não há exportação anterior ou dependência de escrita em disco para limpar o histórico. Os dados de negócio não são alvos da exclusão; arquivos privados legados não são apagados automaticamente.

O frontend continua compartilhando record-actions entre itens e aferições, com validation-facts para alinhamento dos valores do parecer. Retirado apenas o callout explicativo da aba de revisões. Sem refatoração visual, dependência ou migração nova.

## Melhoria 08 — componentes existentes

Acompanhar aferições e Configurar perfis de acesso usam panel-footer/admin-access-actions e btn/btn-access, compartilhando a largura e o estilo já implementados. Sidebar usa Operacional. A ação de importação usa Importar planilha nos pontos de entrada e no breadcrumb. Alterações restritas a templates e identificação da versão; CSS, JavaScript e serviços permanecem iguais à entrega 20261027.2.
