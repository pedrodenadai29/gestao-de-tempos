# Project Context — Gestão de Tempos

## Objetivo

Aplicação para gestão de estudos de tempos industriais, roteiros, operações, aferições, análise de desvios e revisões periódicas.

## Arquitetura

- Backend: Python e Django.
- Frontend: templates HTML, CSS e JavaScript.
- Persistência: banco relacional configurado por ambiente.
- Segurança: autenticação e autorização aplicadas no servidor.
- Testes: suíte Django em `core/tests/`.

## Domínio

A aplicação relaciona unidades, materiais, roteiros, operações e aferições. Os registros de medição possuem etapas, microetapas, evidências e validação técnica. Indicadores de cobertura e revisões apoiam a priorização das próximas aferições.

## Publicação pública

Esta cópia é destinada a portfólio e demonstração técnica. Não contém bancos, planilhas, arquivos de mídia, logs, backups, credenciais, nomes de colaboradores ou códigos internos de unidades. Os dados de demonstração devem ser sintéticos.

## Execução e validação

Consulte `README.md`, `INICIAR_AQUI.txt` e `ARCHITECTURE.md`. Execute `python manage.py check` e `python manage.py test` em ambiente local isolado.

## Inicialização Windows

Há somente dois inicializadores: `iniciar-gestao-tempos-real.bat` e
`iniciar-gestao-tempos-teste.bat`. Cada um contém o fluxo completo e fixa seu
próprio perfil, independentemente de variáveis herdadas. O terceiro BAT genérico
foi removido. A versão aparece no cabeçalho e no log: `20261212.2`.
Um `.venv` válido é reutilizado. Se estiver incompleto, incompatível ou apontando
para um Python ausente, o fluxo procura Python 3.12+ via `py` ou `python` antes
de renomeá-lo para `.venv-backup-<identificador>` e criar um ambiente local.
Sem Python compatível, o ambiente existente é mantido e a inicialização para.
Essa recuperação não modifica `.env`, bancos, acessos ou arquivos da aplicação.

O diagnóstico passa o caminho ao PowerShell por variável de ambiente, com
contingência em `type` se o PowerShell estiver ausente ou falhar. A suíte
`tests/test_windows_launcher.py` executa os BATs reais no Windows com aplicação
sintética, sem acessar dados operacionais. Ela é independente da suíte Django.
O guia `LEIA_ATUALIZACAO_DOS_INICIALIZADORES.txt` orienta a substituição dos dois
BATs em uma instalação existente e a remoção somente do inicializador genérico
antigo. Nenhum banco ou arquivo de configuração é distribuído nessa atualização.
