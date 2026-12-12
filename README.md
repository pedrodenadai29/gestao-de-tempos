# Gestão de Tempos

**Classificação:** sistema interno · **Visibilidade recomendada:** privada · **Versão de referência:** 20261027.3 · **Branch principal:** `main`

## Visão geral

Sistema Django para gestão de aferições de tempos industriais, roteiros e operações, com controle por fábrica, análise de desvios, cobertura e revisões periódicas. Mantém ambientes REAL e TESTE independentes.

## Funcionalidades

- Cadastro de fábricas, materiais, roteiros e operações.
- Aferições de tempos, etapas, microetapas, evidências e validação técnica.
- Cobertura e revisões com ciclo configurável (referência atual: 90 dias).
- Comparação e análise de desvios.
- Administração de acessos com perfil geral ou restrito à unidade.
- Assistente local de consulta e auditoria das alterações.

## Tecnologias e arquitetura

Python 3.12+, Django, SQLite, HTML, CSS e JavaScript. A autorização por fábrica é aplicada no servidor. Os ambientes REAL e TESTE usam bancos, sessões, cookies e portas separados.

## Requisitos e execução

Instale Python compatível com `requirements.txt`. Copie `.env.example` para `.env` e defina uma `DJANGO_SECRET_KEY` exclusiva.

- REAL: execute `iniciar-gestao-tempos-real.bat`; endereço local `http://127.0.0.1:8000`.
- TESTE: execute `iniciar-gestao-tempos-teste.bat`; endereço local `http://127.0.0.1:8001`.

Os inicializadores preparam o banco correspondente. Preserve bancos operacionais existentes e não substitua dados REAL por dados demonstrativos.

## Testes e validação

A documentação da versão 20261027.3 registra 91 testes Django aprovados, `manage.py check`, compilação de 32 templates e verificações HTTP em bases isoladas. A homologação visual em navegador corporativo/Windows e a homologação PostgreSQL não constam como concluídas nessa entrega. Esses resultados são registros da entrega original, não uma nova execução nesta publicação.

Para executar localmente:

```bash
python manage.py check
python manage.py test
```

## Dados, segurança e privacidade

Bancos SQLite, planilhas SAP, arquivos de mídia, logs, backups, credenciais e arquivos de acesso inicial permanecem fora do Git. O `.env.example` contém somente parâmetros de referência; nunca publique `.env`. O banco REAL deve ser preservado no ambiente operacional correspondente; o TESTE deve permanecer isolado.

## Estrutura principal

- `core/`: modelos, regras, views, serviços, permissões, análises e testes.
- `gestao_tempos/`: configuração Django.
- `templates/` e `static/`: interface.
- `docs/`: evidências e decisões técnicas.
- `PROJECT_CONTEXT.md`, `ARCHITECTURE.md` e `CHANGELOG.md`: documentação canônica.

Consulte também `INICIAR_AQUI.txt` para o procedimento operacional no Windows.
