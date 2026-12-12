# Correção 01 — abertura do painel após o login

Data: 22/10/2026. Código: `20261022.1`. Último pacote entregue: `20261021.1`.
Estado: implementada e validada em código; incorporada à entrega `20261026.1`.

## Solicitação e diagnóstico

O usuário relatou espera de 1–2 segundos após clicar em **Acessar Gestão de Tempos**. O formulário já enviava o POST diretamente, mas o painel iniciava três animações: shell de 680 ms, menu de 620 ms e conteúdo de 720 ms com atraso de 80 ms. Esses efeitos prolongavam a apresentação completa depois da resposta HTTP. O servidor também consultava separadamente os totais de cada roteiro de referência do painel.

## Mudanças

- Shell, menu e conteúdo são exibidos sem animação de entrada.
- O botão muda para **Entrando…** imediatamente no envio nativo. Reenvios duplicados são bloqueados e o retorno pelo histórico restaura o botão. Não há temporizador nem tela intermediária nesse envio.
- As quatro contagens de aferições são calculadas por uma agregação e os totais dos roteiros são consultados em lote. O cálculo preserva operações ativas e o resultado zero quando não há operação ativa.
- O escopo por fábrica, CSRF, redirecionamento seguro, verificação de senha e sessões continuam com as regras existentes. Não foi reduzido o custo do hash da senha nem introduzido cache de dados do painel.
- CSS/JavaScript e assinatura do ambiente recebem a versão interna `20261022.1`.

Arquivos funcionais: `core/views.py`, `static/css/style.css`, `static/js/script.js`, `templates/registration/login.html`, `templates/base.html` e `gestao_tempos/settings.py`. Regressões adicionais em `core/tests/test_factory_access_and_reviews.py`.

## Verificação

37 testes Django aprovados. Os dois novos testes verificam que aumentar a quantidade de roteiros não acrescenta consultas e que totais, estados de aferição, referência primária, referência explícita e exclusão de operações inativas preservam o resultado. A suíte existente cobre o filtro por fábrica e as permissões.

Os testes isolados JavaScript verificam o primeiro POST sem cancelamento, feedback imediato, bloqueio do segundo envio, retorno pelo histórico, respeito a envio previamente cancelado e nova tentativa. Sintaxe JavaScript, compilação dos templates envolvidos e GET HTTP da tela de login aprovados.

As medições usaram cópias descartáveis dos bancos de validação, Django Client, SQLite e uma credencial aleatória preparada apenas nas cópias. Nenhuma senha foi alterada nos bancos originais. São cinco repetições por ambiente/versão; os tempos abaixo são a mediana das quatro últimas, após aquecimento. O tempo do painel inclui as consultas e a renderização HTML; autenticação, rede e apresentação visual são etapas distintas.

| Ambiente | Consultas antes/depois | Painel antes | Painel depois | POST autenticação depois |
| --- | --- | --- | --- | --- |
| REAL | 18 → 15 | 113,14 ms | 78,36 ms | 167,04 ms |
| TESTE | 70 → 18 | 189,61 ms | 135,50 ms | 180,63 ms |

Os dois ambientes preservaram os mesmos contadores, resumo de revisões, IDs de aferições recentes, ordem das divergências, ranking de roteiros e aderência por fábrica. Não houve alteração de modelo ou migração.

Esses tempos são uma referência deste ambiente, não uma garantia para o computador Windows do usuário. As animações removidas somavam até 800 ms de apresentação após a resposta, mas não houve cronometragem visual de ponta a ponta: não havia navegador executável disponível. A confirmação da percepção na máquina do usuário ocorrerá quando ele solicitar e executar o pacote atualizado.

## Inclusão na entrega

O usuário pediu correções individuais e envio do ZIP somente quando solicitado. Esta etapa foi acumulada em 22/10 e incorporada ao pacote `20261026.1`, autorizado em 26/10, com os metadados de entrega recalculados.
