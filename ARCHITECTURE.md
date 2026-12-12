# Arquitetura — Gestão de Tempos

## Visão geral

A aplicação utiliza Django no backend, templates HTML, CSS e JavaScript no frontend e persistência relacional configurável. As regras de acesso são verificadas no servidor, e não apenas pela interface.

```mermaid
flowchart TD
  B[Navegador] --> A[Autenticação e escopo de acesso]
  A --> V[Views e endpoints]
  V --> S[Serviços transacionais]
  V --> R[Análises e revisões]
  S --> D[(Banco de dados)]
  R --> D
```

## Componentes

| Componente | Responsabilidade |
| --- | --- |
| `core/models.py` | Organizações, unidades, materiais, roteiros e aferições |
| `core/access.py` | Política de consulta e autorização de escrita |
| `core/services.py` | Regras transacionais de domínio |
| `core/analytics.py` | Indicadores, comparações e análise de desvios |
| `core/reviews.py` | Cobertura e priorização de revisões |
| `core/views.py` | Fluxos HTTP e composição das páginas |
| `templates/` | Interface HTML |
| `static/` | Estilos e scripts do frontend |

## Segurança

A autorização é revalidada no servidor para cada operação. Escopo de consulta não amplia permissão de escrita. Credenciais são configuradas localmente e não devem ser versionadas. Bancos e dados de produção permanecem fora do repositório.

## Persistência e ambientes

Cada ambiente deve utilizar banco, chave de sessão, credenciais e backups próprios. A massa de demonstração deve ser criada somente em banco local descartável.

## Limites

A execução local de desenvolvimento não equivale a homologação de produção. Antes de uma implantação real, revisar autenticação, permissões, backup, banco, TLS, monitoramento e configuração de infraestrutura.
