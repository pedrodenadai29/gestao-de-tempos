# Melhoria 06 — ações de registro, parecer técnico e auditoria

**Registro histórico:** a melhoria 07 substitui o fluxo de auditoria deste documento: não há cópia, download, motivo ou ocorrência automática da limpeza. Botões, alinhamento e Administração continuam aplicados. Consulte MELHORIA_07_HISTORICO_AUDITORIA.md.

Melhoria de 26/10/2026 — versão 20261026.4, empacotada em 27/10/2026 como opção sem refatoração visual. Inclui todas as melhorias anteriores.

1. **Botões padronizados:** materiais e aferições usam o mesmo componente record-actions, com ícones SVG, altura mínima, espaçamento, foco e adaptação ao celular. Excluir aferição usa o estilo de contorno de Apagar item. A ação primária fica por último e o status da aferição está junto aos demais metadados. A edição de uma validada continua bloqueada, e a exclusão preserva seu fluxo de confirmação.
2. **Validação da Engenharia:** rótulos ficam à esquerda e valores à direita em todos os cartões do parecer, incluindo metadados, carimbo/data, tempo e desvio. Evidências e entrada do tempo proposto seguem o alinhamento à direita. Nenhum cálculo ou valor persistido foi modificado.
3. **Limpeza de auditoria:** somente pcicilini ativo, staff/superuser e com edição global recebe a capacidade. Outros usuários, inclusive outros administradores globais, são bloqueados no GET, POST, serviço e download. A tela informa explicitamente o alcance global, independentemente dos filtros. A prévia não remove nada; a confirmação exige motivo, texto LIMPAR AUDITORIA, CSRF e token assinado de 15 minutos, vinculado ao usuário, ambiente/instância e ID máximo existente na abertura. Eventos posteriores ficam preservados; reenviar a mesma confirmação não apaga novos eventos.
4. **Administração:** o bloco Acessos contém apenas Configurar perfis de acesso. A opção Criar login permanece na lista de perfis, evitando duplicação sem retirar o recurso.

## Cópia anterior e preservação

Antes do DELETE de logs, o serviço grava um arquivo JSONL completo em backups/<perfil>/auditoria, fora das pastas públicas. O primeiro registro contém formato, ambiente, autor, data e quantidade; os demais mantêm os campos originais de cada AuditLog, com seu ID e usuário. O hash SHA-256 é registrado na ocorrência da limpeza. A cópia tem nome gerado internamente, arquivo exclusivo e permissões privadas no sistema operacional quando suportadas.

O serviço confirma escrita/flush/fsync antes de remover registros. Falha nessa etapa impede a exclusão. A operação de banco é transacional e preserva aferições, etapas, validações, itens e cadastros. Ao terminar, grava uma ocorrência com autor, motivo, quantidade e nome/hash da cópia, visível na auditoria global. Se houver uma falha após a cópia, a transação reverte o banco e a cópia pode permanecer para recuperação.

O download também é exclusivo de pcicilini; valida o padrão do nome e limita o caminho à pasta do perfil atual. Não há acesso pelo diretório de mídia. Não foi acrescentada restauração automática na interface: a cópia JSONL é material de recuperação para manutenção técnica, e deve acompanhar os backups da instalação. A limpeza só ocorre pela confirmação do usuário; não é executada durante inicialização, leitura de página ou pesquisa no assistente.

## Verificação

88 testes Django aprovados (75 anteriores e 13 novos). Os casos cobrem outros administradores globais sem permissão, usuário principal sem perfil completo, acesso anônimo, confirmação/motivo/CSRF, token alterado ou expirado e ambiente/instância incorretos, cópia completa/hash, falha de gravação, rollback, preservação dos dados operacionais, eventos novos, reenvio, download restrito e busca assistida somente leitura.

Check Django e makemigrations --check --dry-run passaram; nenhuma migração ou dependência nova foi necessária. 31 templates foram compilados. HTTP em uma cópia isolada TESTE conferiu ações em rascunho/concluída/validada, grupo comum de ações de materiais, botão único de perfis, criação de login dentro dos perfis e prévia de limpeza sem remoção. Os bancos originais foram conferidos por SHA-256 e continuam inalterados. Não houve execução visual em navegador/Windows nem homologação PostgreSQL.

O assistente contém agora 32 tópicos. O tópico da limpeza é recuperado somente por pcicilini e leva à tela de confirmação, sem executar a ação. RELEASE_INFO/MANIFEST identificam este ZIP sem refatoração, versão 20261026.4.
