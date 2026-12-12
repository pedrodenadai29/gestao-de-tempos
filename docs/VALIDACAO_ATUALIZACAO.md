# Validação da atualização 20261021.1

Data: 21/10/2026. Verificações em Python 3.12.14, Django 6.0.8 e SQLite. Código e bancos de validação foram isolados dos bancos da entrega.

## Resultados

| Verificação | Resultado |
| --- | --- |
| Testes automatizados Django | 35 testes aprovados |
| Migrações versus modelos | Nenhuma alteração pendente de gerar |
| Atualização da base REAL recebida | Contagens de negócio preservadas; 17.833 roteiros e 51.736 operações; nenhum item/aferição demonstrativo |
| Atualização da base TESTE recebida | 501 aferições, 1.503 etapas e 3.001 microetapas preservadas |
| Renomeação admin → pcicilini | ID e hash de senha preservados nos dois perfis |
| Perfil victorio | C003, consulta global e escrita/validação somente na origem |
| Inicialização repetida | Sem duplicar dados ou reemitir senhas existentes |
| Seed no REAL | Bloqueado por CommandError |
| Backup anterior à migração | Criado nas cópias dos dois bancos |
| Instalação em banco vazio TESTE | 10 fábricas, 50 roteiros, 150 operações, 50 itens, 500 aferições e 3.000 microetapas |
| Importação CSV e repetição | Tempos normalizados; upload em caminho do perfil; repetição identificada pelo hash |
| Dois servidores simultâneos | REAL e TESTE responderam com assinaturas distintas |
| Mesmo conjunto de cookies HTTP | TESTE → REAL → TESTE manteve dados e sessões separados |
| Logout do REAL | Sessão TESTE continuou autenticada |
| Login HTTP | Destino direto, sem tela intermediária |
| JavaScript de armazenamento | Preferências e rascunhos REAL/TESTE separados |
| JavaScript do F5 | Reload solicita topo; navegação comum/voltar não recebe reset indevido |
| Sintaxe JavaScript | node --check aprovado |
| Inicializador Windows | 44 labels/rotas de controle conferidos; portas/perfil/assinatura/backup verificados estruturalmente |

## Cobertura dos testes de acesso e revisão

- Fábrica de origem aplicada ao login; parâmetro de URL não amplia o escopo.
- Consulta de outra fábrica quando permitida, preservando bloqueio da edição.
- Cadastro, alteração, conclusão e validação por fábrica, incluindo POSTs forjados.
- Importações globais, administração de usuários e admin técnico protegidos.
- Cadastros compartilhados protegidos de alteração por editor local.
- Campos ocultos, blueprint e roteiros compatíveis com a fábrica selecionada.
- Pesquisas, listas, comparações, Analytics, contadores e detalhes com recorte autorizado.
- Pai de item e pré-preenchimento de aferição não expõem material de outra fábrica.
- Eventos antigos de auditoria com identificador ambíguo não expõem outra fábrica.
- Revisão independente por material/fábrica; prioridade para sem aferição; limites em 90 dias e aviso de 14 dias.
- Rascunho não reinicia prazo; aferição concluída mais recente renova o ciclo.
- Configuração de usuários e prevenção de bloqueio do próprio administrador.
- Login direto e proteção contra redirecionamento externo na seleção de fábrica.
- Precisão ao preparar a edição: 90 segundos continuam 1,5 minuto, e 30 segundos de máquina continuam 0,5 minuto.

## Ensaios sobre as bases recebidas

Foram executadas 13 leituras HTTP de páginas autenticadas em cada base atualizada, além dos testes de domínio e da migração/bootstraps. A senha aleatória da nova conta foi gerada somente nas pastas privadas de validação; essas senhas, usuários extras e arquivos de testes não estão no pacote.

No ensaio HTTP concorrente foram usadas portas locais de validação 18000/18001 para não interferir em serviços existentes. O código dos wrappers de distribuição seleciona REAL em 8000 e TESTE em 8001. Com victorio no recorte C003, o feed TESTE retornou 50 aferições concluídas/validadas e REAL retornou zero, mesmo alternando no mesmo conjunto de cookies. O total geral de TESTE continua 501, incluindo um rascunho e as demais fábricas.

## Limites explícitos

Não foi executado navegador visual: a biblioteca Playwright está disponível, mas não há Chrome/Chromium/Firefox executável neste ambiente. Os testes do F5 executaram o código JavaScript isolado e a lógica de navegação, sem afirmar homologação manual no navegador do usuário.

Os arquivos BAT foram revisados e testados estruturalmente, mas não foram executados nativamente no Windows. A lógica de servidor/assinatura e a independência de sessões foram verificadas por HTTP em processos reais Django.

Não foram executados PostgreSQL, voz, tela cheia, sessão por 30 minutos, teste de carga/extremo volume ou concorrência de gravação. A aparência das telas novas precisa de homologação no ambiente do usuário.

## Preservação e pacote

Os arquivos SQLite entregues são os bytes dos bancos originais da pasta principal. O primeiro BAT aplica a migração com backup e prepara os perfis solicitados. Não houve limpeza destrutiva da base operacional, nem transferência de dados demonstrativos para REAL. A pasta interna duplicada não acompanha a nova distribuição.

Os hashes da origem estão em BASELINE_INFO.json/BASELINE_MANIFEST.csv. RELEASE_INFO.json/RELEASE_MANIFEST.csv descrevem o pacote atual. Os detalhes históricos anteriores à correção estão em baseline-20261021.
