# Changelog — Gestão de Tempos

Este histórico público resume capacidades técnicas sem expor usuários, unidades, volumes operacionais ou decisões internas da organização.

## 2026-12-12 — Correção da inicialização no Windows

- Recuperação de `.venv` copiado de outro computador, incompleto ou com Python
  inferior a 3.12, preservando o ambiente anterior antes de recriar.
- Busca de Python compatível antes de qualquer renomeação. Ausência do
  interpretador interrompe a inicialização com orientação de instalação.
- Leitura do log corrigida: caminho via variável de ambiente, sem `$args[0]`
  vazio, com contingência quando o PowerShell não estiver disponível ou falhar.
- Caminhos de diagnóstico protegidos para pastas com espaços e `&`.
- Testes de integração dos inicializadores no Windows com aplicação sintética.
- Correção de um nome de teste com hífen, que impedia carregar a suíte de
  auditoria na versão pública. As regras verificadas pelo teste permanecem iguais.

## Versão pública

- Aplicação Django para estudos de tempos, roteiros, operações e aferições.
- Controle de acesso geral e restrito por unidade aplicado no servidor.
- Cobertura e ciclos de revisão configuráveis.
- Comparação de tempos e análise de desvios.
- Auditoria de alterações e assistente local de consulta.
- Testes automatizados para regras de domínio e permissões.

## Política de publicação

Detalhes de implantação corporativa, nomes de usuários, códigos de unidades, bancos, métricas operacionais, arquivos de validação interna e evidências de produção foram removidos da distribuição pública. Consulte o código e os testes para os contratos técnicos mantidos.
