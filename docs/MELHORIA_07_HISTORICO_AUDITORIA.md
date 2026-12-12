# Melhoria 07 — revisões e histórico de auditoria

Versão 20261027.2, de 27/10/2026, entregue no ZIP 20261027-v2 sobre a base 20261026.4 sem refatoração visual.

## Resultado

1. Retirado da aba Cobertura e revisões o bloco “Como o aviso funciona” e seu parágrafo. Sem alterar a regra trimestral, os estados, a ordem de prioridade, os contadores ou a rolagem dos cards.
2. A limpeza de auditoria remove fisicamente os AuditLog confirmados. Não gera arquivo de cópia, aviso/link de download ou um novo registro da própria limpeza. As antigas ocorrências de limpeza também são removidas quando incluídas na confirmação. Com o histórico confirmado removido, a lista apresenta “Nenhum registro de auditoria encontrado”.
3. Somente pcicilini ativo e com acesso administrativo completo pode abrir ou executar a limpeza. Outros usuários, inclusive outros administradores globais, são bloqueados pela view e pelo serviço. A conta é relida no serviço para não confiar em uma permissão antiga em memória.
4. Confirmação mantém POST com CSRF e o texto LIMPAR AUDITORIA. O motivo foi retirado, pois não é criado um registro da limpeza. O token assinado vincula usuário, perfil/instância e maior ID exibido na prévia, com validade de 15 minutos. O alcance é global e explicitado; filtros não reduzem o que será excluído. Atividades posteriores à abertura da confirmação permanecem e o reenvio não as apaga.

## Preservação

A operação é transacional e afeta apenas AuditLog. Aferições, etapas, microetapas, validações, itens, roteiros, fábricas, vínculos e perfis permanecem iguais. Não é executada pelo bootstrap, ao abrir uma página ou pelo assistente. Os bancos distribuídos permanecem nos bytes originais; testes de remoção ocorreram somente em bases isoladas.

A rota antiga /auditoria/copias/<nome>/ foi retirada. Um parâmetro backup em um endereço antigo não mostra aviso. A função não depende mais de pasta de backup gravável. Arquivos de cópias criados antes desta versão não são removidos automaticamente. O backup geral antes de migrações do inicializador permanece independente da limpeza de auditoria.

## Validação

91 testes Django aprovados: 75 regressões anteriores e 16 casos da manutenção da auditoria. Cobrem exclusão física com lista vazia e sem cópia/ocorrência, remoção de ocorrências antigas, preservação de todos os campos das tabelas de negócio e seus vínculos, permissão exclusiva, conta com permissão antiga, confirmação, CSRF, token adulterado/expirado ou de outro ambiente, alcance global, reenvio, eventos novos, erro transacional, ausência de dependência de escrita em disco, rota antiga indisponível e assistente somente leitura.

Check Django aprovado, nenhuma mudança de migração, 32 templates compilados. HTTP com Django TestClient em cópias das bases REAL e TESTE confirmou histórico zerado, dados de negócio idênticos antes/depois, bloqueio de victorio e retirada da observação de revisões. TESTE continua com 501 aferições ativas. O SHA-256 das duas bases originais é o mesmo da base 20261026.4.

Sem execução nativa dos BAT no Windows, renderização visual em navegador ou homologação PostgreSQL nesta etapa. Relatório estruturado em VALIDACAO_MELHORIA_07.json.
