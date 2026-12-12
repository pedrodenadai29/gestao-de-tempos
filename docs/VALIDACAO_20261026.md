# Validação da entrega 20261026.1

Data: 26/10/2026. Pacote consolidado das correções 01, 02 e 03. A entrega anterior foi `20261021.1`; as etapas de 22/10 foram recuperadas do registro íntegro de alterações e incorporadas antes da última correção.

| Verificação | Resultado |
| --- | --- |
| Testes Django de acesso, revisão, login, precisão, carga e troca de fábrica | 47 aprovados |
| Coerência de migrações | Nenhuma mudança nova de modelo detectada |
| Sintaxe JavaScript | Aprovada |
| Quatro cards de revisões por HTTP | Links conectados e situações corretas em REAL/TESTE |
| Rolagem dos quatro cards no JavaScript real, com DOM/HTTP controlados | Posição vertical mantida nas quatro situações |
| Resultado curto/vazio | Altura mínima impede redução involuntária do deslocamento |
| Navegação normal entre módulos | Continua iniciando no topo |
| Troca de fábrica, cache, respostas atrasadas, filtros e erro/repetição | Verificações JavaScript aprovadas |
| Atualização de cópias REAL/TESTE | Migração e bootstrap aprovados; contagens e administrador preservados |
| Banco incluído no pacote | Mesmos bytes dos bancos da entrega anterior |

As cópias REAL preservaram 55 fábricas, 17.833 roteiros, 51.736 operações e nenhum item/aferição. As cópias TESTE preservaram 10 fábricas, 50 roteiros, 150 operações, 50 itens, 501 aferições, 1.503 etapas e 3.001 microetapas. O login legado é adaptado pelo bootstrap sem trocar o ID ou o hash da senha do administrador. As credenciais geradas nos testes não acompanham o pacote.

Nos testes HTTP, a mudança de fábrica permaneceu em `/revisoes/`, preservando filtros compatíveis; todas as linhas apresentadas corresponderam à fábrica selecionada. A base REAL continua sem vínculo explícito dos roteiros com fábricas; essas referências são apresentadas em Todas as fábricas até o cadastro do vínculo. Nenhum vínculo foi inferido ou alterado na base distribuída.

O JavaScript foi executado com DOM e respostas HTTP controlados, incluindo simulação da restrição de rolagem em documento curto. Isso verifica o fluxo sem constituir homologação visual em navegador. Windows, execução nativa dos BAT, responsividade visual, voz, tela cheia, PostgreSQL e concorrência real permanecem sem homologação neste ambiente. Evidências históricas das etapas anteriores permanecem nos respectivos documentos.

Os testes usam bancos isolados e não alteram os dois bancos distribuídos. O inventário da entrega é `RELEASE_MANIFEST.csv`; a identificação é `RELEASE_INFO.json`. O arquivo de manifesto não inclui seu próprio hash.
