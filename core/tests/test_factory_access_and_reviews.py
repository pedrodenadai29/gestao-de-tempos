from datetime import timedelta
from decimal import Decimal
import secrets

from django.contrib.auth import get_user_model
from django.conf import settings
from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from core.access import policy_for, require_measurement_editor
from core.forms import CatalogItemForm
from core.models import (
    CatalogItem, Factory, FieldMeasurement, ItemRouteLink, MeasurementStep,
    Organization, Route, RouteOperation, UserFactoryAccess,
)
from core.reviews import review_queryset
from core.views import _step_to_form_row


class FactoryAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(code='EMPRESA', name='Organização')
        cls.a = Factory.objects.create(organization=cls.org, code='DEMO-01', name='Unidade de demonstração 01')
        cls.b = Factory.objects.create(organization=cls.org, code='C004', name='OUTRA UNIDADE')
        User = get_user_model()
        cls.owner = User.objects.create_user('demo-admin', is_staff=True, is_superuser=True)
        cls.reader = User.objects.create_user('demo-user')
        cls.local = User.objects.create_user('local')
        UserFactoryAccess.objects.create(user=cls.owner, can_view_all=True, can_edit_all=True, can_validate=True)
        UserFactoryAccess.objects.create(user=cls.reader, factory=cls.a, can_view_all=True, can_validate=True)
        UserFactoryAccess.objects.create(user=cls.local, factory=cls.a)
        cls.ra = Route.objects.create(source_key='A|1|1', totvs_route='A', sap_group='GROUP-A', sap_counter='1', description='REFERENCIA-LOCAL')
        cls.rb = Route.objects.create(source_key='B|2|1', totvs_route='B', sap_group='GROUP-B', sap_counter='1', description='REFERENCIA-EXTERNA')
        cls.ra.factories.add(cls.a)
        cls.rb.factories.add(cls.b)
        for route in [cls.ra, cls.rb]:
            RouteOperation.objects.create(route=route, operation_code='0010', description='Operação', labor_seconds=120)
        cls.ia = CatalogItem.objects.create(code='MATERIAL-LOCAL', description='Material local', item_type='PART', created_by=cls.owner)
        cls.ib = CatalogItem.objects.create(code='MATERIAL-EXTERNO', description='Material externo', item_type='PART', created_by=cls.owner)
        cls.shared = CatalogItem.objects.create(code='COMPARTILHADO', description='Material compartilhado', item_type='PART', created_by=cls.owner)
        cls.ia.factories.add(cls.a)
        cls.ib.factories.add(cls.b)
        cls.shared.factories.add(cls.a, cls.b)
        ItemRouteLink.objects.create(item=cls.ia, route=cls.ra, is_primary=True)
        ItemRouteLink.objects.create(item=cls.ib, route=cls.rb, is_primary=True)
        cls.ma = cls.measurement('LOCAL', cls.ia, cls.a, cls.ra, 100)
        cls.mb = cls.measurement('EXTERNA', cls.ib, cls.b, cls.rb, 1)

    @classmethod
    def measurement(cls, number, item, factory, route, age, status='CONCLUDED'):
        measurement = FieldMeasurement.objects.create(number=number, item=item, factory=factory,
            comparison_route=route, created_by=cls.owner, measurer_name='Verificação', status=status,
            measurement_date=timezone.now() - timedelta(days=age))
        MeasurementStep.objects.create(measurement=measurement, sequence=10, process_stage='Operação',
            standard_description='Executar', quantity=1, people_count=1, elapsed_seconds=90)
        return measurement

    def login(self, account=None, all_factories=False):
        self.client.force_login(account or self.reader)
        if all_factories:
            response = self.client.post(reverse('select_global_factory'), {'factory':'ALL'})
            self.assertEqual(response.status_code, 302)

    def payload(self, factory=None, item=None, route=None):
        return {'item_id': (item or self.ia).pk, 'item_label':'Selecionado',
            'comparison_route_id':(route or self.ra).pk, 'factory':(factory or self.a).pk,
            'measurement_date':timezone.localtime().strftime('%Y-%m-%dT%H:%M:%S'),
            'measurer_name':'Responsável', 'total_quantity':'2', 'notes':'',
            'step_token[]':['test'],'step_sequence[]':['10'],'step_operation_code[]':['0010'],
            'step_process_stage[]':['Etapa'],'step_standard_description[]':['Operação'],
            'step_factory_description[]':[''],'step_quantity[]':['2'],'step_people[]':['2'],
            'step_time_value[]':['3.5'],'step_time_unit[]':['MM'],
            'step_machine_value[]':[''],'step_machine_unit[]':['MM'],'step_notes[]':['']}

    def test_home_factory_is_applied_on_login(self):
        self.login()
        response = self.client.get(reverse('measurement_list'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual([m.pk for m in response.context['page_obj']], [self.ma.pk])
        self.assertEqual(response.context['active_factory'].pk, self.a.pk)

    def test_cross_factory_read_requires_deliberate_scope_selection(self):
        self.login()
        self.assertEqual(self.client.get(reverse('measurement_detail', args=[self.mb.pk])).status_code, 404)
        self.client.post(reverse('select_global_factory'), {'factory':'ALL'})
        self.assertEqual(self.client.get(reverse('measurement_detail', args=[self.mb.pk])).status_code, 200)

    def test_query_parameters_cannot_bypass_global_scope(self):
        self.login()
        response = self.client.get(reverse('measurement_list'), {'factory':self.b.pk})
        self.assertEqual(response.context['page_obj'].paginator.count, 0)

    def test_own_only_profile_cannot_select_all_or_another_factory(self):
        self.login(self.local)
        for value in ['ALL', str(self.b.pk)]:
            self.assertEqual(self.client.post(reverse('select_global_factory'), {'factory':value}).status_code, 403)

    def test_read_scope_applies_to_search_and_autocompletes(self):
        self.login(self.local)
        for name in ['item_autocomplete','route_autocomplete','global_search_api']:
            response = self.client.get(reverse(name), {'q':'EXTERN'})
            self.assertEqual(response.status_code, 200)
            self.assertNotIn('MATERIAL-EXTERNO', response.content.decode())
            self.assertNotIn('REFERENCIA-EXTERNA', response.content.decode())

    def test_detail_and_blueprint_do_not_expose_other_factory_item(self):
        self.login(self.local)
        for name in ['item_detail','item_route_blueprint']:
            self.assertEqual(self.client.get(reverse(name, args=[self.ib.pk])).status_code, 404)

    def test_dashboard_analytics_and_comparison_respect_scope(self):
        self.login(self.local)
        dashboard = self.client.get(reverse('dashboard'))
        self.assertEqual(dashboard.context['measurement_count'], 1)
        analytics = self.client.get(reverse('analytics'))
        self.assertEqual([f.pk for f in analytics.context['available_factories']], [self.a.pk])
        response = self.client.get(reverse('comparison'), {'item':self.ia.pk})
        self.assertTrue(all(row['factory'].pk == self.a.pk for row in response.context['comparison']['rows']))

    def test_dashboard_query_count_does_not_grow_with_reference_routes(self):
        self.login(self.owner)
        with CaptureQueriesContext(connection) as initial_queries:
            initial = self.client.get(reverse('dashboard'))
        for index in range(8):
            route = Route.objects.create(
                source_key=f'PERF|{index}|1', totvs_route=f'PERF-{index}',
                sap_group=f'PERF-{index}', sap_counter='1', description=f'Referência {index}',
            )
            route.factories.add(self.a)
            RouteOperation.objects.create(route=route, operation_code='0010', labor_seconds=120)
            self.measurement(f'PERF-{index}', self.ia, self.a, route, 1)
        with CaptureQueriesContext(connection) as expanded_queries:
            expanded = self.client.get(reverse('dashboard'))
        self.assertEqual(expanded.status_code, 200)
        self.assertEqual(expanded.context['comparable_count'], initial.context['comparable_count'] + 8)
        self.assertLessEqual(len(expanded_queries), len(initial_queries))

    def test_dashboard_reference_totals_and_statuses_are_preserved(self):
        RouteOperation.objects.create(
            route=self.ra, operation_code='0020', preparation_seconds=15,
            labor_seconds=60, machine_seconds=30,
        )
        RouteOperation.objects.create(
            route=self.ra, operation_code='0030', labor_seconds=9000, active=False,
        )
        # Also exercise the primary-item reference when no route was chosen explicitly.
        self.measurement('PADRAO', self.ia, self.a, None, 2, status='VALIDATED')
        self.measurement('RASCUNHO', self.ia, self.a, self.ra, 0, status='DRAFT')
        self.measurement('EM-ANALISE', self.ia, self.a, self.ra, 0, status='UNDER_REVIEW')
        self.login(self.local)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['measurement_count'], 4)
        self.assertEqual(response.context['pending_count'], 2)
        self.assertEqual(response.context['validated_count'], 1)
        self.assertEqual(response.context['comparable_count'], 3)
        self.assertEqual([row['value'] for row in response.context['status_distribution']], [1, 2, 1])
        for row in response.context['divergent']:
            self.assertEqual(row['metrics']['route'], {
                'preparation_seconds': Decimal('15'),
                'labor_seconds': Decimal('180'),
                'machine_seconds': Decimal('30'),
            })
            self.assertEqual(row['metrics']['deviation_percent'], Decimal('-50.00'))
        RouteOperation.objects.filter(route=self.ra).update(active=False)
        empty_reference = self.client.get(reverse('dashboard'))
        self.assertEqual(empty_reference.context['comparable_count'], 0)

    def test_consultation_of_other_factory_never_grants_write(self):
        self.login(all_factories=True)
        targets = [
            ('measurement_edit',self.mb.pk,self.payload(self.b,self.ib,self.rb)),
            ('measurement_conclude',self.mb.pk,{}),
            ('measurement_validate',self.mb.pk,{'analyzed_route_id':self.rb.pk,'result':'ADEQUATE'}),
            ('factory_edit',self.b.pk,{'code':'C004','name':'Alterado'}),
            ('item_edit',self.ib.pk,{'code':'ALTERADO'}),
            ('item_delete',self.ib.pk,{}),
            ('item_route_add',self.ib.pk,{'route_id':self.ra.pk}),
            ('item_routes_edit',self.ib.pk,{}),
        ]
        for name, pk, data in targets:
            with self.subTest(route=name):
                self.assertEqual(self.client.post(reverse(name,args=[pk]),data).status_code,403)
        self.b.refresh_from_db()
        self.assertEqual(self.b.name, 'OUTRA UNIDADE')
        self.assertTrue(CatalogItem.objects.filter(pk=self.ib.pk).exists())

    def test_global_administration_and_import_blocked_for_restricted_editor(self):
        self.login(all_factories=True)
        for name in ['import_create','administration','access_list','access_create']:
            self.assertEqual(self.client.get(reverse(name)).status_code,403)
        self.assertEqual(self.client.get('/admin/core/factory/').status_code,403)

    def test_shared_master_record_cannot_be_changed_by_local_editor(self):
        self.login(all_factories=True)
        self.assertEqual(self.client.get(reverse('item_edit',args=[self.shared.pk])).status_code,403)

    def test_local_editor_can_save_and_conclude_own_measurement(self):
        self.login()
        response = self.client.post(reverse('measurement_create'), self.payload())
        self.assertEqual(response.status_code,302)
        created = FieldMeasurement.objects.exclude(pk__in=[self.ma.pk,self.mb.pk]).get()
        self.assertEqual(created.total_labor_per_unit_seconds,Decimal('210'))
        self.assertEqual(self.client.post(reverse('measurement_conclude',args=[created.pk])).status_code,302)
        created.refresh_from_db()
        self.assertEqual(created.status,'CONCLUDED')

    def test_forged_factory_in_new_measurement_is_rejected(self):
        self.login(all_factories=True)
        before = FieldMeasurement.objects.count()
        response = self.client.post(reverse('measurement_create'),self.payload(self.b,self.ib,self.rb))
        self.assertEqual(response.status_code,200)
        self.assertEqual(FieldMeasurement.objects.count(),before)

    def test_local_validator_can_validate_own_factory(self):
        self.login()
        response = self.client.post(reverse('measurement_validate',args=[self.ma.pk]),
            {'analyzed_route_id':self.ra.pk,'result':'ADEQUATE','reference_minutes':'2','technical_notes':'Parecer'})
        self.assertEqual(response.status_code,302)
        self.ma.refresh_from_db()
        self.assertEqual(self.ma.status,'VALIDATED')

    def test_domain_service_enforces_factory_write_scope(self):
        from django.core.exceptions import PermissionDenied
        with self.assertRaises(PermissionDenied):
            require_measurement_editor(self.reader,self.mb)

    def test_local_new_item_is_automatically_owned_by_home_factory(self):
        self.login()
        response = self.client.post(reverse('item_create'),{'code':'NOVO','description':'Novo item','item_type':'PART','parent':'','notes':'', 'factories':[self.b.pk]})
        self.assertEqual(response.status_code,302)
        self.assertEqual(set(CatalogItem.objects.get(code='NOVO').factories.values_list('pk',flat=True)),{self.a.pk})

    def test_admin_can_create_and_configure_another_user(self):
        self.login(self.owner)
        response = self.client.post(reverse('access_create'),{'username':'novo_usuario','full_name':'Novo usuário','active':'on',
            'new_password':secrets.token_urlsafe(18),'factory':self.b.pk,'access_scope':'UNIT'})
        self.assertEqual(response.status_code,302)
        user = get_user_model().objects.get(username='novo_usuario')
        access=policy_for(user)
        self.assertEqual(access.factory_id,self.b.pk)
        self.assertFalse(access.can_view_all)
        self.assertFalse(access.can_edit_all)
        self.assertTrue(access.can_validate)

    def test_admin_cannot_lock_out_own_account(self):
        self.login(self.owner)
        response=self.client.post(reverse('access_edit',args=[self.owner.pk]),{'username':'demo-admin','factory':self.a.pk})
        self.assertEqual(response.status_code,200)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.is_active)

    def test_login_redirects_directly_and_legacy_transition_is_only_redirect(self):
        self.owner.set_password(secrets.token_urlsafe(18))
        password=secrets.token_urlsafe(18)
        self.owner.set_password(password);self.owner.save()
        response=self.client.post(reverse('login'),{'username':'demo-admin','password':password,'next':'/itens/'})
        self.assertEqual(response.status_code,302)
        self.assertEqual(response.url,'/itens/')
        legacy=self.client.get(reverse('login_transition'))
        self.assertEqual(legacy.status_code,302)
        self.assertEqual(legacy.url,'/')

    def test_external_redirect_rejected_on_factory_switch(self):
        self.login()
        response=self.client.post(reverse('select_global_factory'),{'factory':'ALL','next':'https://example.invalid/'})
        self.assertEqual(response.url,'/')

    def test_factory_switch_keeps_current_screen_and_compatible_filters(self):
        self.login(self.owner)
        for name, query in [
            ('route_list', '?q=REFERENCIA&source=sap'),
            ('measurement_list', '?status=CONCLUDED'),
            ('measurement_reviews', '?status=all'),
            ('analytics', ''), ('comparison', ''), ('item_list', '?type=PART'),
            ('import_list', '?status=COMPLETED'), ('audit_list', '?action=UPDATE'),
            ('administration', ''), ('access_list', ''), ('access_create', ''),
        ]:
            with self.subTest(screen=name):
                destination = reverse(name) + query
                response = self.client.post(reverse('select_global_factory'),
                    {'factory': self.a.pk, 'next': destination}, HTTP_ACCEPT='application/json')
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {'factory_scope':str(self.a.pk), 'url':destination})
                self.assertEqual(self.client.get(destination).status_code, 200)

    def test_factory_switch_drops_old_factory_page_and_unavailable_item_filters(self):
        self.login(self.owner)
        response = self.client.post(reverse('select_global_factory'), {
            'factory':self.a.pk,
            'next':f'/afericoes/?status=CONCLUDED&factory={self.b.pk}&page=7&item={self.ib.pk}&route={self.rb.pk}',
        }, HTTP_ACCEPT='application/json')
        self.assertEqual(response.json()['url'], '/afericoes/?status=CONCLUDED')
        response = self.client.post(reverse('select_global_factory'), {
            'factory':self.b.pk, 'next':f'/comparacao/?item={self.ia.pk}',
        }, HTTP_ACCEPT='application/json')
        self.assertEqual(response.json()['url'], '/comparacao/')
        self.assertEqual(self.client.get(response.json()['url']).status_code, 200)

    def test_factory_switch_keeps_available_detail_and_otherwise_stays_in_module(self):
        self.login(self.owner)
        for detail, obj, listing in [
            ('route_detail',self.ra,'route_list'),
            ('item_detail',self.ia,'item_list'),
            ('measurement_detail',self.ma,'measurement_list'),
        ]:
            with self.subTest(screen=detail):
                destination = reverse(detail,args=[obj.pk])
                same = self.client.post(reverse('select_global_factory'),
                    {'factory':self.a.pk,'next':destination},HTTP_ACCEPT='application/json')
                self.assertEqual(same.json()['url'], destination)
                other = self.client.post(reverse('select_global_factory'),
                    {'factory':self.b.pk,'next':destination},HTTP_ACCEPT='application/json')
                self.assertEqual(other.json()['url'], reverse(listing))
                self.assertEqual(self.client.get(other.json()['url']).status_code, 200)

    def test_factory_switch_native_fallback_keeps_import_screen(self):
        self.login(self.owner)
        response = self.client.post(reverse('select_global_factory'),
            {'factory':self.a.pk,'next':'/roteiros/importacoes/?status=COMPLETED'})
        self.assertRedirects(response, '/roteiros/importacoes/?status=COMPLETED')

    def test_factory_switch_from_creation_to_read_only_factory_stays_in_module(self):
        self.login(self.reader)
        for form, listing in [('item_create','item_list'),('measurement_create','measurement_list')]:
            response = self.client.post(reverse('select_global_factory'),
                {'factory':self.b.pk,'next':reverse(form)},HTTP_ACCEPT='application/json')
            self.assertEqual(response.json()['url'],reverse(listing))
            self.assertEqual(self.client.get(response.json()['url']).status_code,200)

    def test_factory_switch_json_cannot_bypass_profile_or_open_redirect(self):
        self.login(self.local)
        for selection in ['ALL', str(self.b.pk)]:
            response = self.client.post(reverse('select_global_factory'),
                {'factory':selection,'next':'/roteiros/'},HTTP_ACCEPT='application/json')
            self.assertEqual(response.status_code, 403)
        response = self.client.post(reverse('select_global_factory'),
            {'factory':self.a.pk,'next':'https://example.invalid/afericoes/'},HTTP_ACCEPT='application/json')
        self.assertEqual(response.json()['url'], '/')

    def test_factory_switch_json_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        client.get(reverse('dashboard'))
        token = client.cookies[settings.CSRF_COOKIE_NAME].value
        payload = {'factory':self.a.pk, 'next':'/roteiros/'}
        self.assertEqual(client.post(reverse('select_global_factory'),payload,HTTP_ACCEPT='application/json').status_code,403)
        response = client.post(reverse('select_global_factory'),payload,
            HTTP_ACCEPT='application/json',HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['factory_scope'],str(self.a.pk))

    def test_selected_factory_excludes_unassigned_and_other_factory_routes_and_operations(self):
        unassigned = Route.objects.create(source_key='UNASSIGNED|1',totvs_route='UNASSIGNED',
            sap_group='UNASSIGNED',sap_counter='1',description='REFERENCIA-SEM-FABRICA')
        RouteOperation.objects.create(route=unassigned,operation_code='0010',labor_seconds=5000)
        self.login(self.owner)
        global_dashboard = self.client.get(reverse('dashboard'))
        self.assertEqual(global_dashboard.context['route_count'],3)
        self.assertEqual(global_dashboard.context['operation_count'],3)
        self.client.post(reverse('select_global_factory'), {'factory':self.a.pk})
        selected = self.client.get(reverse('dashboard'))
        self.assertEqual(selected.context['route_count'],1)
        self.assertEqual(selected.context['operation_count'],1)
        self.assertEqual(selected.context['measurement_count'],1)
        self.assertEqual([route.pk for route in selected.context['largest_routes']],[self.ra.pk])
        self.assertEqual(selected.context['active_factory'].pk,self.a.pk)
        self.assertEqual([route.pk for route in self.client.get(reverse('route_list')).context['page_obj']],[self.ra.pk])
        self.assertEqual(self.client.get(reverse('route_detail',args=[unassigned.pk])).status_code,404)
        for name in ['route_autocomplete','global_search_api']:
            payload = self.client.get(reverse(name),{'q':'REFERENCIA'}).content.decode()
            self.assertNotIn('REFERENCIA-SEM-FABRICA',payload)
            self.assertNotIn('REFERENCIA-EXTERNA',payload)
        self.client.post(reverse('select_global_factory'), {'factory':'ALL'})
        self.assertEqual(self.client.get(reverse('dashboard')).context['route_count'],3)

    def test_shared_route_is_counted_once_and_only_in_its_factories(self):
        self.ra.factories.add(self.b)
        third = Factory.objects.create(organization=self.org,code='C005',name='TERCEIRA UNIDADE')
        self.login(self.owner)
        for selection, expected in [('ALL',2),(self.a.pk,1),(self.b.pk,2),(third.pk,0)]:
            self.client.post(reverse('select_global_factory'),{'factory':selection})
            dashboard = self.client.get(reverse('dashboard'))
            self.assertEqual(dashboard.context['route_count'],expected)
            self.assertEqual(dashboard.context['operation_count'],expected)

    def test_factory_switch_updates_pending_badges_and_review_summary(self):
        self.mb.status='VALIDATED'; self.mb.save(update_fields=['status'])
        self.login(self.owner)
        self.client.post(reverse('select_global_factory'), {'factory':self.a.pk})
        local = self.client.get(reverse('dashboard'))
        self.assertEqual(local.context['nav_pending_measurements'],1)
        self.assertEqual(self.client.get(reverse('measurement_reviews')).context['review_summary']['overdue'],1)
        self.client.post(reverse('select_global_factory'), {'factory':self.b.pk})
        other = self.client.get(reverse('dashboard'))
        self.assertEqual(other.context['nav_pending_measurements'],0)
        self.assertEqual(self.client.get(reverse('measurement_reviews')).context['review_summary']['overdue'],0)
        self.assertEqual(other.context['validated_count'],1)

    def test_multiple_factories_filter_dashboard_lists_analytics_and_reviews(self):
        third = Factory.objects.create(organization=self.org,code='C005',name='TERCEIRA UNIDADE')
        route = Route.objects.create(source_key='C|3|1',totvs_route='C',sap_group='C',sap_counter='1',description='EXCLUSIVA-TERCEIRA')
        route.factories.add(third)
        RouteOperation.objects.create(route=route,operation_code='0010',labor_seconds=1000)
        item = CatalogItem.objects.create(code='TERCEIRO',description='Material terceiro',item_type='PART',created_by=self.owner)
        item.factories.add(third)
        ItemRouteLink.objects.create(item=item,route=route,is_primary=True)
        self.measurement('TERCEIRA',item,third,route,1)
        # Shared references must count once in the selected union, not once per factory.
        self.ra.factories.add(self.b)
        self.login(self.owner)
        response = self.client.post(reverse('select_global_factory'),
            {'factory':[self.b.pk,self.a.pk,self.a.pk],'next':'/'},HTTP_ACCEPT='application/json')
        key = ','.join(map(str,sorted([self.a.pk,self.b.pk])))
        self.assertEqual(response.json()['factory_scope'],key)
        self.assertEqual(self.client.session[f'factory_scope:{self.owner.pk}'],sorted([self.a.pk,self.b.pk]))
        dashboard = self.client.get(reverse('dashboard'))
        self.assertEqual(dashboard.context['measurement_count'],2)
        self.assertEqual(dashboard.context['route_count'],2)
        self.assertEqual(dashboard.context['operation_count'],2)
        self.assertEqual({m.pk for m in dashboard.context['recent_measurements']},{self.ma.pk,self.mb.pk})
        self.assertEqual({r.pk for r in dashboard.context['largest_routes']},{self.ra.pk,self.rb.pk})
        self.assertEqual({r.pk for r in self.client.get(reverse('route_list')).context['page_obj']},{self.ra.pk,self.rb.pk})
        self.assertNotIn(item.pk,{i.pk for i in self.client.get(reverse('item_list')).context['page_obj']})
        self.assertEqual({m.pk for m in self.client.get(reverse('measurement_list')).context['page_obj']},{self.ma.pk,self.mb.pk})
        analytics = self.client.get(reverse('analytics'))
        self.assertEqual(analytics.context['records_count'],2)
        self.assertEqual({f.pk for f in analytics.context['factories']},{self.a.pk,self.b.pk})
        reviews = self.client.get(reverse('measurement_reviews'),{'status':'all'})
        self.assertEqual({row.factory_id for row in reviews.context['page_obj']},{self.a.pk,self.b.pk})
        for name in ['route_autocomplete','global_search_api']:
            self.assertNotIn('EXCLUSIVA-TERCEIRA',self.client.get(reverse(name),{'q':'EXCLUSIVA'}).content.decode())
        self.client.post(reverse('select_global_factory'),{'factory':'ALL'})
        self.assertEqual(self.client.get(reverse('dashboard')).context['measurement_count'],3)

    def test_analytics_uses_global_selection_and_ignores_obsolete_local_factory_query(self):
        self.login(self.owner)
        self.client.post(reverse('select_global_factory'),{'factory':[self.a.pk,self.b.pk]})
        response = self.client.get(reverse('analytics'),{'factory':self.a.pk})
        self.assertEqual(response.context['records_count'],2)
        self.assertEqual({f.pk for f in response.context['factories']},{self.a.pk,self.b.pk})
        self.assertNotContains(response,'Recorte da análise')
        self.assertNotContains(response,'data-multi-auto-submit')

    def test_multiple_factory_selection_cannot_expand_local_permissions(self):
        self.login(self.local)
        response = self.client.post(reverse('select_global_factory'),{'factory':[self.a.pk,self.b.pk]},HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code,403)
        self.assertEqual(self.client.get(reverse('dashboard')).context['measurement_count'],1)
        self.login(self.reader)
        response = self.client.post(reverse('select_global_factory'),{'factory':[self.a.pk,self.b.pk]},HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code,200)
        self.assertEqual(self.client.get(reverse('dashboard')).context['measurement_count'],2)
        self.assertEqual(self.client.post(reverse('measurement_edit',args=[self.mb.pk]),self.payload(self.b,self.ib,self.rb)).status_code,403)
        form = self.client.get(reverse('measurement_create')).context['form']
        self.assertEqual(list(form.fields['factory'].queryset.values_list('pk',flat=True)),[self.a.pk])

    def test_multi_scope_does_not_include_unassigned_catalog_or_routes(self):
        unassigned = Route.objects.create(source_key='UNKNOWN',totvs_route='U',sap_group='U',sap_counter='1',description='Sem fábrica')
        item = CatalogItem.objects.create(code='SEM-FABRICA',description='Sem fábrica',item_type='PART',created_by=self.owner)
        self.login(self.owner)
        self.client.post(reverse('select_global_factory'),{'factory':[self.a.pk,self.b.pk]})
        self.assertEqual(self.client.get(reverse('route_detail',args=[unassigned.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('item_detail',args=[item.pk])).status_code,404)
        self.client.post(reverse('select_global_factory'),{'factory':'ALL'})
        self.assertEqual(self.client.get(reverse('route_detail',args=[unassigned.pk])).status_code,200)
        self.assertEqual(self.client.get(reverse('item_detail',args=[item.pk])).status_code,200)

    def test_invalid_multi_selection_does_not_modify_previous_scope(self):
        self.login(self.owner)
        self.client.post(reverse('select_global_factory'),{'factory':self.a.pk})
        for values in [[],['ALL',str(self.a.pk)],['999999',str(self.a.pk)],['invalid']]:
            response = self.client.post(reverse('select_global_factory'),{'factory':values},HTTP_ACCEPT='application/json')
            self.assertEqual(response.status_code,403)
            self.assertEqual(self.client.get(reverse('dashboard')).context['measurement_count'],1)

    def test_inactive_selected_factories_do_not_turn_into_global_scope(self):
        self.login(self.owner)
        self.client.post(reverse('select_global_factory'),{'factory':[self.a.pk,self.b.pk]})
        self.b.active=False;self.b.save(update_fields=['active'])
        reduced = self.client.get(reverse('dashboard'))
        self.assertEqual(reduced.context['measurement_count'],1)
        self.assertEqual(reduced.context['scope_factory_ids'],(self.a.pk,))
        self.a.active=False;self.a.save(update_fields=['active'])
        empty = self.client.get(reverse('dashboard'))
        self.assertEqual(empty.context['measurement_count'],0)
        self.assertEqual(empty.context['route_count'],0)
        self.assertEqual(empty.context['factory_scope_key'],'none')

    def test_legacy_single_factory_session_and_multi_draft_namespaces(self):
        self.login(self.owner)
        session=self.client.session;session[f'factory_scope:{self.owner.pk}']=self.a.pk;session.save()
        self.assertEqual(self.client.get(reverse('dashboard')).context['active_factory'].pk,self.a.pk)
        self.client.post(reverse('select_global_factory'),{'factory':[self.a.pk,self.b.pk]})
        response = self.client.get(reverse('measurement_create'))
        key = ','.join(map(str,sorted([self.a.pk,self.b.pk])))
        self.assertContains(response,f'data-draft-key="gestao_tempos:measurement:draft:user-{self.owner.pk}:factory-{key}"')

    def test_coverage_is_only_calculated_in_its_screen_and_not_announced_everywhere(self):
        self.login(self.owner)
        for name in ['dashboard','analytics','measurement_list','administration']:
            response = self.client.get(reverse(name))
            self.assertNotContains(response,'review-notice')
            self.assertNotContains(response,'factory-scope-status')
            self.assertNotContains(response,'Edição em todas as fábricas')
            self.assertNotContains(response,'Atualizando dados da fábrica')
            self.assertNotIn('review_summary',response.context)
        self.assertIn('review_summary',self.client.get(reverse('measurement_reviews')).context)

    def test_historical_factory_assignment_cannot_be_removed(self):
        form=CatalogItemForm({'code':self.ia.code,'description':self.ia.description,'item_type':'PART','factories':[self.b.pk],'active':'on'},instance=self.ia,user=self.owner)
        self.assertFalse(form.is_valid())
        self.assertIn('factories',form.errors)

    def test_edit_does_not_round_fractional_minutes(self):
        step=self.ma.steps.get()
        step.machine_seconds=Decimal('30')
        row=_step_to_form_row(step)
        self.assertEqual(row['time_value'],'1.5')
        self.assertEqual(row['machine_value'],'0.5')

    def test_all_new_templates_render(self):
        self.login(self.owner)
        for name in ['measurement_reviews','access_list','access_create']:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code,200)

    def test_periodic_review_is_per_material_and_factory(self):
        shared_old=self.measurement('SHARED-A',self.shared,self.a,self.ra,100)
        self.measurement('SHARED-B',self.shared,self.b,self.rb,1)
        self.login(self.local)
        response=self.client.get(reverse('measurement_reviews'),{'status':'all'})
        rows={row.catalogitem_id:row for row in response.context['page_obj']}
        self.assertEqual(rows[self.shared.pk].priority,1)
        self.assertEqual(rows[self.shared.pk].last_measurement_id,shared_old.pk)

    def test_unmeasured_items_come_before_overdue_reviews(self):
        self.login(self.local)
        response=self.client.get(reverse('measurement_reviews'))
        rows=list(response.context['page_obj'])
        self.assertEqual(rows[0].catalogitem_id,self.shared.pk)
        self.assertEqual(rows[0].priority,0)
        self.assertEqual(rows[-1].priority,1)

    def test_draft_does_not_reset_review_deadline(self):
        self.measurement('LOCAL-DRAFT',self.ia,self.a,self.ra,1,status='DRAFT')
        self.login(self.local)
        response=self.client.get(reverse('measurement_reviews'))
        row=next(r for r in response.context['page_obj'] if r.catalogitem_id==self.ia.pk)
        self.assertEqual(row.last_measurement_id,self.ma.pk)
        self.assertEqual(row.priority,1)

    def test_completed_new_measurement_renews_review_cycle(self):
        self.measurement('LOCAL-NEW',self.ia,self.a,self.ra,1)
        self.login(self.local)
        response=self.client.get(reverse('measurement_reviews'),{'status':'all'})
        row=next(r for r in response.context['page_obj'] if r.catalogitem_id==self.ia.pk)
        self.assertEqual(row.priority,3)
        self.assertEqual(row.next_review,timezone.localdate()+timedelta(days=89))

    def test_review_notice_and_expiry_boundaries(self):
        self.login(self.local)
        for age,expected in [(90,1),(89,2),(76,2),(75,3)]:
            self.ma.measurement_date=timezone.now()-timedelta(days=age)
            self.ma.save(update_fields=['measurement_date'])
            response=self.client.get(reverse('measurement_reviews'),{'status':'all'})
            row=next(r for r in response.context['page_obj'] if r.catalogitem_id==self.ia.pk)
            self.assertEqual(row.priority,expected,(age,row.priority))

    def test_review_count_and_actions_respect_user_factory_rights(self):
        self.login(all_factories=True)
        response=self.client.get(reverse('measurement_reviews'),{'status':'all'})
        other=[row for row in response.context['page_obj'] if row.factory_id==self.b.pk]
        self.assertTrue(other)
        self.assertTrue(all(not row.can_register for row in other))

    def test_factory_scope_is_rechecked_after_profile_change(self):
        self.login(all_factories=True)
        UserFactoryAccess.objects.filter(user=self.reader).update(can_view_all=False)
        response=self.client.get(reverse('measurement_list'))
        self.assertEqual(response.context['active_factory'].pk,self.a.pk)
        self.assertEqual(response.context['page_obj'].paginator.count,1)

    def test_environment_identity_endpoint_does_not_expose_database_path(self):
        response=self.client.get(reverse('environment_info'))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['application'],'gestao-tempos')
        self.assertNotIn('sqlite',response.content.decode())
        self.assertNotIn('password',response.content.decode())

    def test_route_of_another_factory_cannot_be_linked_to_local_item(self):
        self.login(all_factories=True)
        response=self.client.post(reverse('item_route_add',args=[self.ia.pk]),{'route_id':self.rb.pk})
        self.assertEqual(response.status_code,302)
        self.assertFalse(ItemRouteLink.objects.filter(item=self.ia,route=self.rb).exists())

    def test_blueprint_limits_references_to_the_form_factory(self):
        ItemRouteLink.objects.create(item=self.shared,route=self.ra)
        ItemRouteLink.objects.create(item=self.shared,route=self.rb,is_primary=True)
        self.login(self.owner)
        response=self.client.get(reverse('item_route_blueprint',args=[self.shared.pk]),{'factory':self.a.pk,'route':self.rb.pk})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['route']['id'],self.ra.pk)
        self.assertEqual([r['id'] for r in response.json()['routes']],[self.ra.pk])

    def test_hidden_parent_is_not_exposed_in_item_list(self):
        self.ia.parent=self.ib
        self.ia.save(update_fields=['parent'])
        self.login(self.local)
        response=self.client.get(reverse('item_list'))
        self.assertNotIn('MATERIAL-EXTERNO',response.content.decode())

    def test_initial_measurement_item_cannot_bypass_read_scope(self):
        self.login(self.local)
        response=self.client.get(reverse('measurement_create'),{'item':self.ib.pk})
        self.assertEqual(response.status_code,200)
        self.assertNotIn('MATERIAL-EXTERNO',response.content.decode())

    def test_ambiguous_legacy_audit_id_does_not_leak_another_factory(self):
        from core.models import AuditLog
        link=ItemRouteLink.objects.get(item=self.ia,route=self.ra)
        AuditLog.objects.create(user=self.owner,action='UPDATE',entity='ItemRouteLink',entity_id=str(link.pk),detail='MATERIAL-EXTERNO')
        self.login(self.local)
        response=self.client.get(reverse('audit_list'))
        self.assertNotIn('MATERIAL-EXTERNO',response.content.decode())
