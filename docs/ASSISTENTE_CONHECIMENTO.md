# Assistente de Tempos — base de conhecimento e evolução para RAG

Versão 20261027.2, evolução sobre a base sem refatoração visual, de 27/10/2026.

O assistente permite perguntar como usar o sistema, localizar tópicos e abrir registros autorizados. O conteúdo é exclusivamente da aplicação. Não há envio de registros para serviços externos, credenciais novas nem custo de API.

## O que está funcionando

- Painel no cabeçalho com conversa, exemplos, Enter para enviar, Shift+Enter para nova linha, Escape para fechar e limpeza da conversa.
- Corpus versionado com 32 tópicos: navegação, filtros, aferições, exclusão, validação, cobertura, cálculos, catálogo, roteiros, análises, importações, unidades, perfis, auditoria e ambientes.
- Recuperação lexical BM25 com normalização de acentos e aliases de termos (por exemplo, deletar/apagar → excluir).
- Pesquisa de materiais, roteiros, operações, aferições, fábricas, eventos de auditoria e lotes, usando os mesmos querysets de autorização das telas. Termos e resultados têm limites; o ORM parametriza as consultas.
- Respostas de contagem de aferições e cobertura consultam os dados no momento da pergunta.
- Cada resposta apresenta fontes internas e links. Nada encontrado produz uma resposta explícita, sem inventar registros ou números.
- Aferições excluídas saem dos resultados operacionais, mantendo seus eventos de auditoria autorizados.

## Estrutura

| Componente | Contrato |
| --- | --- |
| `core/knowledge/system.json` | version, documents; cada documento tem id, title, terms, text, page, query, global_only e primary_only opcional |
| `retrieve_topics(request, query)` | Recupera até três tópicos permitidos; materializa URLs via reverse |
| `live_results(request, query)` | Busca atual, limitada e autorizada por perfil e filtro global |
| `answer(request, query)` | Texto baseado nas fontes e estatísticas determinísticas; sem gerar SQL |
| `/api/assistente/?q=...` | GET autenticado, 2–300 caracteres; answer, sources, results, factory_scope, knowledge_version, mode, found |
| Painel JS | Renderiza texto via textContent, aceita somente links da própria origem e navega pelo shell existente |

O corpus é carregado sob demanda e guardado em memória do processo. Dados do banco não entram nesse cache. A conversa permanece na memória da página; não é armazenada em sessão de servidor, log de conversa, localStorage ou base vetorial. Ao mudar as fábricas, a conversa é limpa e requisições anteriores são abortadas/descartadas. O endpoint não executa alterações: excluir ou validar exige entrar na tela correspondente.

O perfil local não recupera documentos administrativos com links de gestão de usuários, nem registros de outras fábricas. Perfis e filtros são sempre reavaliados no servidor; um parâmetro informado no chat não amplia o acesso. Descrições e notas são dados de pesquisa, não instruções executáveis.

## Limite desta etapa e próxima integração

A implementação atual é recuperação local com respostas baseadas em conteúdo conhecido. **Ainda não há modelo gerador, embeddings ou interpretação semântica por IA; portanto, não se apresenta como RAG completo com LLM.** Perguntas de seguimento não recebem memória semântica da conversa. A cobertura do corpus está limitada aos tópicos e modelos enumerados, sem prometer ler todo arquivo ou documento arbitrário.

A separação entre corpus, recuperação de dados e contrato de fontes prepara a etapa posterior. Para integrar um modelo, deve-se primeiro definir provedor/localização, credenciais e política de envio dos dados. Depois, pode-se adicionar indexação por trechos e embeddings, combinar recuperação semântica com a lexical, passar somente trechos autorizados ao gerador e exigir citações de IDs efetivamente recuperados. O filtro de autorização precisa ocorrer antes de enviar qualquer contexto, inclusive no índice vetorial e no histórico da conversa. Rotinas de atualização deverão invalidar trechos removidos ou modificados.

Os testes atuais verificam fonte real, ausência de invenção em pergunta desconhecida, busca e estatísticas por recorte, proteção de links, texto literal e descarte de respostas antigas. O corpus pode evoluir com o sistema, mantendo IDs estáveis, versão e links válidos. Cada novo recurso deve acrescentar ou revisar seu tópico e seu teste de recuperação.

## Limpeza de auditoria — acesso exclusivo

O tópico clear-audit descreve a exclusão do histórico sem cópia, download ou ocorrência da própria limpeza e mantém primary_only=true. retrieve_topics aplica can_clear_audit antes da recuperação, inclusive para outros administradores globais. Somente pcicilini recebe o link da confirmação; o chat continua somente leitura e nunca faz a limpeza. Aferições, pareceres e cadastros são preservados.
