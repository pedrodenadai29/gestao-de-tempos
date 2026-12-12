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
