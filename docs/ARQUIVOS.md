# Inventário do código — 20261027.3 — sem refatoração visual

O manifesto da entrega inclui todos os arquivos distribuídos e os hashes. Esta tabela orienta a leitura do código próprio; o inventário histórico permanece em baseline-20261021.

| Arquivo | Linhas | Papel |
| --- | ---: | --- |
| `core/__init__.py` | 0 | Marcador de pacote Python. |
| `core/access.py` | 171 | Política de consulta/escrita por fábrica e proteção de cadastros compartilhados. |
| `core/admin.py` | 233 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/analytics.py` | 243 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/apps.py` | 7 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/context_processors.py` | 47 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/forms.py` | 343 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/importer.py` | 737 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/management/__init__.py` | 0 | Marcador de pacote Python. |
| `core/management/commands/__init__.py` | 0 | Marcador de pacote Python. |
| `core/management/commands/backup_before_upgrade.py` | 28 | Backup consistente SQLite quando há migração pendente. |
| `core/management/commands/bootstrap_system.py` | 87 | Renomeação do administrador, contas/perfis e seed permitido por ambiente. |
| `core/management/commands/environment_signature.py` | 9 | Assinatura de versão/perfil/instância para o inicializador. |
| `core/management/commands/import_roteiros.py` | 44 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/management/commands/seed_demo_data.py` | 279 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/middleware.py` | 36 | Revalidação do perfil e filtro global em cada requisição. |
| `core/migrations/0001_initial.py` | 354 | Evolução do esquema e preservação de dados legados. |
| `core/migrations/0002_fieldmeasurement_measurer_name_and_more.py` | 51 | Evolução do esquema e preservação de dados legados. |
| `core/migrations/0003_alter_importbatch_options_remove_factory_city_and_more.py` | 99 | Evolução do esquema e preservação de dados legados. |
| `core/migrations/0004_factory_access_and_reviews.py` | 77 | Evolução do esquema e preservação de dados legados. |
| `core/migrations/__init__.py` | 0 | Evolução do esquema e preservação de dados legados. |
| `core/models.py` | 482 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/reviews.py` | 82 | Última aferição por material/fábrica, prazo e prioridade de cobertura. |
| `core/services.py` | 437 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/templatetags/__init__.py` | 0 | Marcador de pacote Python. |
| `core/templatetags/core_tags.py` | 122 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/tests/__init__.py` | 0 | Marcador de pacote Python. |
| `core/tests/test_factory_access_and_reviews.py` | 629 | 55 testes de regressão para acesso, revisão, login, precisão, carga e troca de fábrica. |
| `core/urls.py` | 55 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `core/views.py` | 1876 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `gestao_tempos/__init__.py` | 0 | Marcador de pacote Python. |
| `gestao_tempos/asgi.py` | 6 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `gestao_tempos/settings.py` | 168 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `gestao_tempos/urls.py` | 16 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `gestao_tempos/wsgi.py` | 6 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `index.html` | 130 | Template de .. |
| `iniciar-gestao-tempos-real.bat` | 392 | Inicialização Windows completa do ambiente REAL. |
| `iniciar-gestao-tempos-teste.bat` | 392 | Inicialização Windows completa do ambiente TESTE. |
| `LEIA_ATUALIZACAO_DOS_INICIALIZADORES.txt` | 46 | Guia para substituir os dois inicializadores em uma instalação existente. |
| `manage.py` | 8 | Módulo existente, descrito no Mapa Mestre e no inventário histórico. |
| `static/css/style.css` | 7434 | Temas, componentes e responsividade. |
| `static/js/script.js` | 2124 | Navegação, editor, filtros, sessão e armazenamento isolado. |
| `templates/base.html` | 160 | Template de templates. |
| `templates/core/access/form.html` | 17 | Template de templates/core/access. |
| `templates/core/access/list.html` | 10 | Template de templates/core/access. |
| `templates/core/administration/index.html` | 76 | Template de templates/core/administration. |
| `templates/core/analytics/index.html` | 123 | Template de templates/core/analytics. |
| `templates/core/audit/list.html` | 21 | Template de templates/core/audit. |
| `templates/core/comparison/index.html` | 98 | Template de templates/core/comparison. |
| `templates/core/factories/form.html` | 12 | Template de templates/core/factories. |
| `templates/core/factories/list.html` | 20 | Template de templates/core/factories. |
| `templates/core/imports/form.html` | 44 | Template de templates/core/imports. |
| `templates/core/imports/list.html` | 24 | Template de templates/core/imports. |
| `templates/core/imports/preview.html` | 49 | Template de templates/core/imports. |
| `templates/core/includes/pagination.html` | 8 | Template de templates/core/includes. |
| `templates/core/items/detail.html` | 110 | Template de templates/core/items. |
| `templates/core/items/form.html` | 40 | Template de templates/core/items. |
| `templates/core/items/list.html` | 36 | Template de templates/core/items. |
| `templates/core/items/routes_edit.html` | 23 | Template de templates/core/items. |
| `templates/core/items/tree_node.html` | 1 | Template de templates/core/items. |
| `templates/core/measurements/detail.html` | 168 | Template de templates/core/measurements. |
| `templates/core/measurements/form.html` | 163 | Template de templates/core/measurements. |
| `templates/core/measurements/list.html` | 58 | Template de templates/core/measurements. |
| `templates/core/reviews/list.html` | 33 | Template de templates/core/reviews. |
| `templates/core/routes/detail.html` | 73 | Template de templates/core/routes. |
| `templates/core/routes/list.html` | 47 | Template de templates/core/routes. |
| `templates/core/search.html` | 14 | Template de templates/core. |
| `templates/registration/login.html` | 74 | Template de templates/registration. |
| `templates/registration/login_transition.html` | 61 | Template de templates/registration. |

## Componentes acrescentados na melhoria 05

| Arquivo | Papel |
| --- | --- |
| `core/assistant.py` | Recuperação lexical, dados autorizados e respostas com fontes |
| `core/knowledge/system.json` | 31 tópicos versionados de conhecimento sobre o sistema |
| `core/migrations/0005_operational_admins_and_measurement_deletion.py` | Exclusão lógica e adaptação de perfis |
| `core/tests/test_operational_improvements.py` | 20 testes adicionais; total 75 |
| `templates/core/assistant/panel.html` | Pesquisa assistida no shell |
| `templates/core/measurements/delete.html` | Confirmação e motivo da exclusão |
| `templates/core/includes/access_field.html` | Campos da configuração organizada de usuário |

RELEASE_INFO.json e RELEASE_MANIFEST.csv identificam o ZIP 20261027.2,
com a melhoria 06 e sem refatoração visual.

## Componentes acrescentados na melhoria 06

| Arquivo | Papel |
| --- | --- |
| `core/audit_maintenance.py` | Exclusão física transacional restrita, sem cópia ou ocorrência automática |
| `core/tests/test_audit_maintenance.py` | 16 testes de manutenção; total atual 91 |
| `templates/core/audit/clear.html` | Prévia e confirmação da limpeza |
| `docs/MELHORIA_06_BOTOES_AUDITORIA.md` | Comportamentos e validação da etapa |

## Melhoria 07

core/audit_maintenance.py exclui o histórico confirmado sem gerar cópia ou ocorrência. A rota antiga de download foi retirada. Confirmação sem campo de motivo; templates de auditoria e revisões simplificados. Corpus e documentação atualizados em docs/MELHORIA_07_HISTORICO_AUDITORIA.md e docs/VALIDACAO_MELHORIA_07.json.

## Melhoria 08

Atualizados templates/base.html, templates/core/administration/index.html e templates/core/imports/{list,preview,form}.html para nomes e padrão de largura. CSS, JavaScript e modelos/serviços sem alterações. Versão e documentação evoluídas para 20261027.3; evidências em VALIDACAO_MELHORIA_08.json.
