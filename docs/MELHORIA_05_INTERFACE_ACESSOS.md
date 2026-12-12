# Melhoria 05 — interface, exclusão, contadores, assistente e acessos

26/10/2026 — entrega 20261026.3. O ZIP solicitado incorpora a melhoria 05 e todas as correções anteriores, com base na entrega 20261026.2.

## Comportamentos aplicados

1. O seletor global e os campos com lista pesquisável, incluindo Unidade do funcionário (antiga Fábrica de origem), fecham quando o mouse sai do componente. Há tolerância de 180 ms para atravessar o espaço entre campo e menu, e reentrada cancela o fechamento. Toque, teclado e clique fora continuam disponíveis; nenhuma escolha é removida ao fechar.
2. O detalhe da aferição exibe Excluir aferição, inclusive para registros validados. O usuário precisa informar motivo e confirmar na tela seguinte. A exclusão é lógica e auditada, com autorização da fábrica em GET/POST/serviço, CSRF e transação. O registro sai dos indicadores e da evidência vigente, preservando etapas e pareceres; a revisão usa a aferição restante mais recente. Não é uma exclusão física de histórico.
3. O número 350 correspondia somente a aferições concluídas/em análise, pendentes de validação. O contador Aferições agora soma todos os status ativos. Cobertura e revisões mostra as combinações material/fábrica sem aferição concluída ou com revisão vencida. Contadores respeitam o filtro global e atualizam em navegação, retorno à janela e a cada 45 s com a janela visível. Não foi recriado o alerta global de cobertura.
4. Tema e Tela cheia trocaram de posição. O novo ícone de conversa abre a pesquisa assistida: 31 tópicos de uso, cálculos e regras, mais pesquisa de registros e estatísticas atuais, com fontes e links internos. Essa etapa é recuperação local, sem modelo externo/embeddings, documentada como base para evoluir o RAG. Não realiza ações de escrita e não envia informações para fora.
5. Os dois botões do bloco Acessos usam fundo branco e texto preto. Controle de acessos, Logs do sistema e Configurações globais são quadros informativos, sem links. Configurar perfis de acesso e Criar login de usuário ficam destacados. O formulário separa identificação/senha, perfil e unidade.

## Perfis de uso

| Perfil | Consulta | Cadastro, edição, exclusão e validação de aferições | Administração técnica / usuários |
| --- | --- | --- | --- |
| Administrador geral | Todas as fábricas, conforme seleção do topo | Todas as fábricas | Permitida |
| Administrador da unidade | Somente a unidade do funcionário | Somente a unidade do funcionário | Restrita ao geral |

pcicilini recebe o perfil geral. victorio fica em C003 — RIO PRETO I, tanto na consulta como nas alterações. Isso substitui a antiga configuração em que victorio podia consultar outras unidades. A unidade é obrigatória no perfil local. Itens/referências compartilhados entre fábricas continuam protegidos para não alterar outras unidades por meio de um cadastro comum.

Não há caixas independentes de consulta global, edição global e validação na tela simplificada. A configuração grava os flags internos a partir do perfil escolhido. Não é possível retirar o próprio acesso global/ativo por essa tela.

## Atualização e preservação

A migração 0005 acrescenta campos nulos de exclusão e normaliza os perfis legados, sem alterar tempos ou apagar aferições existentes. O BAT mantém seu backup anterior à migração e executa o bootstrap em seguida. Novas instalações e bases anteriores recebem os perfis corretos, com as senhas/IDs existentes preservados. O bootstrap não passa a redefinir as configurações de usuários a cada abertura.

O gerenciador padrão de FieldMeasurement retorna somente registros não excluídos. all_objects atende histórico, proteção de referências e seed. O seed do TESTE reconhece registros excluídos, preserva-os e não os recria. Nenhum dado de validação é incluído nos bancos originais distribuídos.

## Validação

- 75 testes Django aprovados (55 regressões e 20 casos novos), incluindo limites de fábrica, exclusão de validadas, motivo/confirmação/CSRF, auditoria após exclusão, contadores, recuo da revisão, perfis simplificados, consultas do assistente e URLs de origem.
- Check Django e ausência de migrações de modelo não geradas.
- Sintaxe JS aprovada. Funções reais com DOM/HTTP controlados verificaram seleção múltipla, cache/rolagem, mouse/toque/reentrada, combobox da unidade, chat, texto literal, rejeição de links externos/script, contadores e respostas atrasadas.
- Cópias isoladas REAL e TESTE migradas; contagens de negócio e identidade/senha do administrador preservadas. TESTE manteve 501 aferições e 50 materiais antes da exclusão de QA; REAL manteve 17.833 roteiros e 51.736 operações. O painel usou 17 consultas no TESTE e 14 no REAL na massa original.
- 30 templates compilados e telas principais renderizadas por cliente HTTP; o menu TESTE mostrou 501 aferições no global e 51 em C003, refletindo todos os status da massa recebida. Uma exclusão apenas na cópia de QA reduziu o total e não foi recriada pelo seed.
- Bancos de origem conferidos por SHA-256, sem alteração. Não houve teste visual em navegador, execução de BAT no Windows ou homologação PostgreSQL.

Evidências estruturadas em VALIDACAO_MELHORIA_05.json. Scripts e alterações completas também estão preservados no checkpoint de desenvolvimento. RELEASE_INFO/MANIFEST foram atualizados para identificar este ZIP 20261026.3.
