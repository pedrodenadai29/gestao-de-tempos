from django.urls import path

from . import views

urlpatterns = [
    path('api/indicadores-menu/', views.navigation_counters, name='navigation_counters'),
    path('api/assistente/', views.system_assistant, name='system_assistant'),
    path('api/ambiente/', views.environment_info, name='environment_info'),
    path('preferencias/fabrica/', views.select_global_factory, name='select_global_factory'),
    path('revisoes/', views.measurement_reviews, name='measurement_reviews'),
    path('administracao/acessos/', views.access_list, name='access_list'),
    path('administracao/acessos/novo/', views.access_edit, name='access_create'),
    path('administracao/acessos/<int:pk>/', views.access_edit, name='access_edit'),
    path('', views.dashboard, name='dashboard'),
    path('buscar/', views.global_search, name='global_search'),
    path('api/pesquisa-global/', views.global_search_api, name='global_search_api'),
    path('api/visao-geral/<str:feed>/', views.dashboard_feed_api, name='dashboard_feed_api'),
    path('api/sessao/heartbeat/', views.session_heartbeat, name='session_heartbeat'),

    path('roteiros/', views.route_list, name='route_list'),
    path('roteiros/<int:pk>/', views.route_detail, name='route_detail'),
    path('roteiros/importacoes/', views.import_list, name='import_list'),
    path('roteiros/importacoes/nova/', views.import_create, name='import_create'),
    path('roteiros/importacoes/<int:pk>/', views.import_preview, name='import_preview'),

    path('itens/', views.item_list, name='item_list'),
    path('itens/novo/', views.item_create, name='item_create'),
    path('itens/<int:pk>/', views.item_detail, name='item_detail'),
    path('itens/<int:pk>/editar/', views.item_edit, name='item_edit'),
    path('itens/<int:pk>/apagar/', views.item_delete, name='item_delete'),
    path('itens/<int:pk>/vincular-roteiro/', views.item_route_add, name='item_route_add'),
    path('itens/<int:pk>/roteiros-associados/', views.item_routes_edit, name='item_routes_edit'),

    path('fabricas/', views.factory_list, name='factory_list'),
    path('fabricas/nova/', views.factory_form, name='factory_create'),
    path('fabricas/<int:pk>/editar/', views.factory_form, name='factory_edit'),

    path('afericoes/', views.measurement_list, name='measurement_list'),
    path('afericoes/nova/', views.measurement_create, name='measurement_create'),
    path('afericoes/<int:pk>/', views.measurement_detail, name='measurement_detail'),
    path('afericoes/<int:pk>/excluir/', views.measurement_delete, name='measurement_delete'),
    path('afericoes/<int:pk>/editar/', views.measurement_edit, name='measurement_edit'),
    path('afericoes/<int:pk>/concluir/', views.measurement_conclude, name='measurement_conclude'),
    path('afericoes/<int:pk>/validar/', views.measurement_validate, name='measurement_validate'),

    path('comparacao/', views.comparison_view, name='comparison'),
    path('analytics/', views.analytics_dashboard, name='analytics'),
    path('auditoria/limpar/', views.audit_clear, name='audit_clear'),
    path('auditoria/', views.audit_list, name='audit_list'),
    path('administracao/', views.administration_dashboard, name='administration'),

    path('api/roteiros/', views.route_autocomplete, name='route_autocomplete'),
    path('api/itens/', views.item_autocomplete, name='item_autocomplete'),
    path('api/itens/<int:pk>/roteiro-padrao/', views.item_route_blueprint, name='item_route_blueprint'),
]
