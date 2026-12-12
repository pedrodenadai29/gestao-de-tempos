# Gestão de Tempos

**Versão de referência:** 20261027.3 · 27/10/2026  
**Tecnologia:** Python · Django · SQLite · HTML/CSS/JavaScript  
**Uso:** aplicação interna de Engenharia de Processos.

## Visão geral

Sistema para gestão de aferições de tempos industriais, roteiros e operações, com controle por fábrica, análise de desvios, cobertura e revisões periódicas. A aplicação mantém ambientes REAL e TESTE independentes.

## Módulos principais

- Cadastro de fábricas, materiais, roteiros e operações.
- Aferições de tempos, etapas, microetapas, evidências e validação técnica.
- Cobertura e revisões com ciclo configurável (referência atual: 90 dias).
- Comparação e análise de desvios.
- Administração de acessos com perfil geral ou restrito à unidade.
- Assistente de consulta local, com respostas fundamentadas no conhecimento e nos dados autorizados.
- Auditoria e trilha de alterações.

## Ambientes

| Ambiente | Endereço local | Banco esperado |
| --- | --- | --- |
| REAL | http://127.0.0.1:8000 | `gestao_tempos_real.sqlite3` |
| TESTE | http://127.0.0.1:8001 | `gestao_tempos_teste.sqlite3` |

Os ambientes usam perfis, sessões, filtros e bancos separados. O ambiente TESTE pode receber dados demonstrativos; o REAL não deve ser inicializado com dados de demonstração.

## Estrutura do projeto

- `core/`: regras de negócio, modelos, views, serviços, permissões, análises e testes.
- `gestao_tempos/`: configuração e inicialização Django.
- `templates/`: telas e componentes HTML.
- `static/`: CSS, JavaScript e favicon.
- `docs/`: documentação técnica, decisões e evidências de validação.
- `PROJECT_CONTEXT.md`: mapa mestre do estado funcional e técnico.
- `ARCHITECTURE.md`: arquitetura e contratos entre componentes.
- `CHANGELOG.md`: histórico de versões e melhorias.

## Execução no Windows

1. Instale Python compatível com as dependências de `requirements.txt`.
2. Crie o ambiente virtual e instale as dependências.
3. Copie `.env.example` para `.env` e defina uma chave `DJANGO_SECRET_KEY` exclusiva.
4. Execute `iniciar-gestao-tempos-real.bat` para REAL ou `iniciar-gestao-tempos-teste.bat` para TESTE.

Os inicializadores verificam o ambiente, preparam o banco correspondente e iniciam o servidor local. Não substitua bancos operacionais existentes por cópias de demonstração.

## Verificações

A documentação da versão 20261027.3 registra 91 testes Django aprovados, `manage.py check), compilação de 32 templates e verificações HTTP em bases isoladas. A homologação visual em navegador corporativo/Windows e a homologação PostgreSQL não constam como concluídas nessa entrega. Esses resultados são registros da entrega original; não representam uma nova execução de testes durante a publicação deste repositório.

Para executar as verificações localmente:

```bash
python manage.py check
python manage.py test
```

## Dados e segurança

Este repositório contém código e documentação, não os dados operacionais. Bancos SQLite, planilhas SAP, arquivos de mídia, logs, backups, credenciais e arquivos de acesso inicial devem permanecer fora do Git. O arquivo `.env.example` contém apenas parâmetros de referência; nunca publique o `.env` real.

O banco REAL deve ser preservado no ambiente operacional correspondente. O banco TESTE deve permanecer isolado.

## Estado da documentação

Consulte `PROJECT_CONTEXT.md` para o estado consolidado, `ARCHITECTURE.md` para a arquitetura e `CHANGELOG.md` para o histórico detalhado. Limitações e validações devem ser lidas conforme a versão indicada, sem presumir homologações não registradas.

---

**Repositório interno.** Não redistribuir fora dos ambientes autorizados pela organização.
