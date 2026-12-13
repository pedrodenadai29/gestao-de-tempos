# Gestão de Tempos

**Demonstração:** Aplicação Django local; dados operacionais não incluídos e massa de demonstração opcional.

**Validações:** [GitHub Actions](https://github.com/pedrodenadai29/industrial-time-study-management/actions)

## Visão geral

Aplicação Django para gestão de estudos de tempos industriais, roteiros, operações, aferições, análise de desvios e ciclos de revisão. Esta publicação é uma versão de portfólio, com código-fonte e documentação técnica genérica.

## Funcionalidades

- Cadastro de fábricas de demonstração, materiais, roteiros e operações.
- Aferições de tempos, etapas, microetapas, evidências e validação técnica.
- Cobertura e revisões periódicas configuráveis.
- Comparação de tempos e análise de desvios.
- Perfis de acesso geral e restrito à unidade.
- Assistente local de consulta e auditoria de alterações.

## Tecnologias

Python 3.12+, Django, SQLite, HTML, CSS e JavaScript. A autorização por unidade é aplicada no servidor.

## Execução local

1. Crie e ative um ambiente virtual Python.
2. Instale as dependências:

```bash
pip install -r requirements.txt
```

3. Copie `.env.example` para `.env` e configure uma `DJANGO_SECRET_KEY` exclusiva.
4. Execute:

```bash
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Acesse `http://127.0.0.1:8000`. Para criar uma massa de demonstração no ambiente de teste, use o comando `seed_demo_data` somente após configurar um usuário local de demonstração.

## Testes

```bash
python manage.py check
python manage.py test
```

## Segurança e privacidade

O repositório público não contém bancos operacionais, planilhas de produção, arquivos de mídia, logs, backups, credenciais ou dados pessoais. Utilize somente dados sintéticos. Nunca publique `.env`, bancos SQLite ou arquivos de acesso inicial. A autorização do servidor deve ser mantida; não exponha o servidor de desenvolvimento à rede.

## Estrutura

- `core/`: modelos, regras de negócio, views, serviços, permissões e testes.
- `gestao_tempos/`: configuração Django.
- `templates/` e `static/`: interface.
- `docs/ARQUIVOS.md`: inventário técnico.
- `PROJECT_CONTEXT.md`, `ARCHITECTURE.md` e `CHANGELOG.md`: documentação pública resumida.
