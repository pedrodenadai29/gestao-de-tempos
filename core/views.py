import logging
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from datetime import timedelta
from functools import wraps
from urllib.parse import parse_qsl, urlencode, urlsplit

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Max, Q, Sum, Prefetch
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse
from django.http import FileResponse, Http404
from django.conf import settings
from django.db import DatabaseError, transaction
from django.utils._os import safe_join
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import Resolver404, resolve, reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .analytics import (
    classify_deviation,
    item_factory_comparison,
    measurement_metrics,
    route_totals,
)
from .forms import (
    CatalogItemForm,
    FactoryForm,
    FieldMeasurementForm,
    MeasurementValidationForm,
    RouteImportForm,
    UserAccessForm,
)
from .importer import create_import_preview, execute_import
from .models import (
    AuditLog,
    CatalogItem,
    Factory,
    FieldMeasurement,
    ImportBatch,
    ItemRouteLink,
    Organization,
    Route,
    RouteOperation,
    UserFactoryAccess,
)
from .access import (
    policy, policy_for, view_factories, edit_factories, visible_items, visible_routes,
    visible_measurements, visible_operations, visible_links, visible_imports,
    visible_audits, require_global_editor, require_item_editor,
    require_factory_editor, require_measurement_editor, can_edit_item,
    route_available_for_factory, factory_selection, set_factory_scope,
    can_clear_audit, require_audit_cleaner,
)
from .reviews import review_queryset, decorate_review, review_summary
from .services import (
    client_ip,
    conclude_measurement,
    register_audit,
    save_measurement,
    validate_measurement,
    delete_measurement,
)

logger = logging.getLogger(__name__)


class DirectLoginView(LoginView):
    """Entra diretamente no destino autenticado, sem tela intermediária."""

    template_name = 'registration/login.html'
    redirect_authenticated_user = True



@never_cache
@login_required
def login_transition(request):
    target_url = request.session.pop('post_login_target', reverse('dashboard'))
    if not url_has_allowed_host_and_scheme(
        url=target_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        target_url = reverse('dashboard')
    return redirect(target_url)



def staff_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        require_global_editor(request.user)
        return view_func(request, *args, **kwargs)

    return wrapped


def _paginate(request, queryset, per_page=30):
    return Paginator(queryset, per_page).get_page(request.GET.get('page'))


def _step_to_form_row(step):
    return {
        'token': f'step-{step.pk}',
        'sequence': step.sequence,
        'operation_code': step.operation_code,
        'process_stage': step.process_stage,
        'standard_description': step.standard_description,
        'factory_description': step.factory_description,
        'quantity': step.quantity,
        'people_count': step.people_count,
        'time_value': format((step.elapsed_seconds / Decimal('60')).quantize(Decimal('0.000000001')).normalize(), 'f'),
        'time_unit': 'MM',
        'machine_value': (
            format((step.machine_seconds / Decimal('60')).quantize(Decimal('0.000000001')).normalize(), 'f')
            if step.machine_seconds is not None
            else ''
        ),
        'machine_unit': 'MM',
        'notes': step.notes,
        'substeps': [
            {
                'sequence': substep.sequence,
                'description': substep.description,
                'time_value': format((substep.elapsed_seconds / Decimal('60')).quantize(Decimal('0.000000001')).normalize(), 'f'),
                'time_unit': 'MM',
                'notes': substep.notes,
            }
            for substep in step.substeps.all()
        ],
    }


def _posted_steps(post):
    standards = post.getlist('step_standard_description[]')
    if not standards:
        return [{'token': 'step-1', 'substeps': []}]
    keys = {
        'token': post.getlist('step_token[]'),
        'sequence': post.getlist('step_sequence[]'),
        'operation_code': post.getlist('step_operation_code[]'),
        'process_stage': post.getlist('step_process_stage[]'),
        'standard_description': standards,
        'factory_description': post.getlist('step_factory_description[]'),
        'quantity': post.getlist('step_quantity[]'),
        'people_count': post.getlist('step_people[]'),
        'time_value': post.getlist('step_time_value[]'),
        'time_unit': post.getlist('step_time_unit[]'),
        'machine_value': post.getlist('step_machine_value[]'),
        'machine_unit': post.getlist('step_machine_unit[]'),
        'notes': post.getlist('step_notes[]'),
    }
    rows = []
    for index in range(len(standards)):
        row = {
            key: values[index] if index < len(values) else ''
            for key, values in keys.items()
        }
        token = row['token'] or f'step-{index + 1}'
        row['token'] = token
        descriptions = post.getlist(f'substep_{token}_description[]')
        sequences = post.getlist(f'substep_{token}_sequence[]')
        times = post.getlist(f'substep_{token}_time_value[]')
        units = post.getlist(f'substep_{token}_time_unit[]')
        notes = post.getlist(f'substep_{token}_notes[]')
        row['substeps'] = [
            {
                'sequence': sequences[sub_index] if sub_index < len(sequences) else '',
                'description': description,
                'time_value': times[sub_index] if sub_index < len(times) else '',
                'time_unit': units[sub_index] if sub_index < len(units) else 'MM',
                'notes': notes[sub_index] if sub_index < len(notes) else '',
            }
            for sub_index, description in enumerate(descriptions)
        ]
        rows.append(row)
    return rows or [{'token': 'step-1', 'substeps': []}]


def _routes_for_item(item, selected_id=None, default_to_primary=True, request=None):
    links = list(
        item.route_links
        .filter(route__active=True, route__in=visible_routes(request))
        .select_related('route')
        .order_by('-is_primary', 'route__description', 'id')
    )
    selected = None
    if selected_id:
        selected = next((link.route for link in links if str(link.route_id) == str(selected_id)), None)
    if selected is None and links and default_to_primary:
        selected = links[0].route
    return links, selected


@login_required
def dashboard(request):
    route_count = visible_routes(request).filter(active=True).count()
    operation_count = visible_operations(request).filter(active=True).count()
    measurement_counts = visible_measurements(request).aggregate(
        total=Count('pk'),
        pending=Count('pk', filter=Q(status__in=['CONCLUDED', 'UNDER_REVIEW'])),
        validated=Count('pk', filter=Q(status='VALIDATED')),
        draft=Count('pk', filter=Q(status='DRAFT')),
    )
    measurement_count = measurement_counts['total']
    pending_count = measurement_counts['pending']
    validated_count = measurement_counts['validated']
    draft_count = measurement_counts['draft']

    recent_measurements = list(
        visible_measurements(request)
        .exclude(status='DRAFT')
        .select_related('item', 'factory', 'comparison_route')
        .prefetch_related('steps')
        .order_by('-measurement_date', '-id')
    )
    item_ids = {measurement.item_id for measurement in recent_measurements}
    route_by_item = {}
    for link in (
        visible_links(request)
        .filter(item_id__in=item_ids, route__active=True)
        .select_related('route')
        .order_by('item_id', '-is_primary', 'route__description', 'id')
    ):
        route_by_item.setdefault(link.item_id, link.route)
    dashboard_routes = {route.pk: route for route in route_by_item.values()}
    dashboard_routes.update({
        measurement.comparison_route_id: measurement.comparison_route
        for measurement in recent_measurements
        if measurement.comparison_route_id and measurement.comparison_route
    })
    # Fetch all visible reference totals together instead of one query per route.
    route_references = {
        route_id: {
            'preparation_seconds': Decimal('0'),
            'labor_seconds': Decimal('0'),
            'machine_seconds': Decimal('0'),
        }
        for route_id in dashboard_routes
    }
    for totals in RouteOperation.objects.filter(
        route_id__in=dashboard_routes, active=True,
    ).order_by().values('route_id').annotate(
        prep=Sum('preparation_seconds'),
        labor=Sum('labor_seconds'),
        machine=Sum('machine_seconds'),
    ):
        route_references[totals['route_id']] = {
            'preparation_seconds': Decimal(totals['prep'] or 0),
            'labor_seconds': Decimal(totals['labor'] or 0),
            'machine_seconds': Decimal(totals['machine'] or 0),
        }

    divergent = []
    factory_stats = defaultdict(lambda: {'name': '', 'values': []})
    for measurement in recent_measurements:
        route = measurement.comparison_route or route_by_item.get(measurement.item_id)
        metrics = measurement_metrics(
            measurement,
            route,
            route_references.get(route.pk) if route else None,
        )
        if metrics['deviation_percent'] is None:
            continue
        divergent.append({'measurement': measurement, 'metrics': metrics})
        bucket = factory_stats[measurement.factory_id]
        bucket['name'] = measurement.factory.name
        bucket['values'].append(abs(metrics['deviation_percent']))
    divergent.sort(key=lambda row: abs(row['metrics']['deviation_percent']), reverse=True)

    largest_routes = list(visible_routes(request).filter(active=True).annotate(
        labor_total=Sum('operations__labor_seconds', filter=Q(operations__active=True))
    ).order_by('-labor_total', 'description')[:40])

    factory_adherence = []
    for data in factory_stats.values():
        avg_deviation = sum(data['values'], Decimal('0')) / len(data['values'])
        adherence = max(Decimal('0'), Decimal('100') - avg_deviation)
        factory_adherence.append({
            'name': data['name'],
            'adherence': adherence,
            'adherence_css': f'{float(adherence):.2f}',
            'deviation': avg_deviation,
        })
    factory_adherence.sort(key=lambda item: item['adherence'])

    deviation_distribution = []
    for classification, label, css_class in [
        ('ADEQUATE', 'Adequadas', 'success'),
        ('ATTENTION', 'Em atenção', 'warning'),
        ('DIVERGENT', 'Divergentes', 'danger'),
        ('CRITICAL', 'Críticas', 'critical'),
    ]:
        value = sum(
            1 for row in divergent
            if row['metrics']['classification'] == classification
        )
        percent = Decimal(value * 100) / len(divergent) if divergent else Decimal('0')
        deviation_distribution.append({
            'label': label,
            'value': value,
            'percent': percent,
            'percent_css': f'{float(percent):.2f}',
            'css_class': css_class,
        })

    average_abs_deviation = (
        sum(
            (abs(row['metrics']['deviation_percent']) for row in divergent),
            Decimal('0'),
        ) / len(divergent)
        if divergent else Decimal('0')
    )

    status_distribution = []
    for label, value, css_class in [
        ('Validadas', validated_count, 'success'),
        ('Aguardando análise', pending_count, 'warning'),
        ('Rascunhos', draft_count, 'neutral'),
    ]:
        percent = Decimal(value * 100) / measurement_count if measurement_count else Decimal('0')
        status_distribution.append({
            'label': label,
            'value': value,
            'percent': percent,
            'percent_css': f'{float(percent):.2f}',
            'css_class': css_class,
        })
    validated_angle = (
        Decimal(validated_count * 360) / measurement_count
        if measurement_count
        else Decimal('0')
    )

    return render(request, 'index.html', {
        'route_count': route_count,
        'operation_count': operation_count,
        'measurement_count': measurement_count,
        'pending_count': pending_count,
        'validated_count': validated_count,
        'divergent': divergent,
        'largest_routes': largest_routes,
        'largest_route_max': (largest_routes[0].labor_total or Decimal('1')) if largest_routes else Decimal('1'),
        'factory_adherence': factory_adherence,
        'recent_measurements': recent_measurements[:40],
        'recent_measurements_has_more': len(recent_measurements) > 40,
        'routes_have_more': route_count > 40,
        'status_distribution': status_distribution,
        'deviation_distribution': deviation_distribution,
        'average_abs_deviation': average_abs_deviation,
        'comparable_count': len(divergent),
        'validated_angle_css': f'{float(validated_angle):.2f}',
    })


@login_required
def global_search(request):
    q = request.GET.get('q', '').strip()
    routes = visible_routes(request).none()
    items = visible_items(request).none()
    measurements = visible_measurements(request).none()
    if q:
        routes = visible_routes(request).filter(active=True).filter(
            Q(description__icontains=q)
            | Q(sap_group__icontains=q)
            | Q(sap_counter__icontains=q)
            | Q(totvs_route__icontains=q)
        )[:20]
        items = visible_items(request).filter(active=True).filter(
            Q(code__icontains=q) | Q(description__icontains=q)
        )[:20]
        measurements = visible_measurements(request).filter(
            Q(number__icontains=q)
            | Q(item__code__icontains=q)
            | Q(item__description__icontains=q)
        ).select_related('item', 'factory')[:15]
    return render(request, 'core/search.html', {
        'q': q,
        'routes': routes,
        'items': items,
        'measurements': measurements,
    })


@login_required
def global_search_api(request):
    q = request.GET.get('q', '').strip()
    if len(q) < 2:
        return JsonResponse({'query': q, 'groups': [], 'count': 0})

    routes = list(
        visible_routes(request).filter(active=True).filter(
            Q(description__icontains=q)
            | Q(sap_group__icontains=q)
            | Q(sap_counter__icontains=q)
            | Q(totvs_route__icontains=q)
        ).order_by('description')[:8]
    )
    items = list(
        visible_items(request).filter(active=True).filter(
            Q(code__icontains=q) | Q(description__icontains=q)
        ).order_by('code')[:8]
    )
    measurements = list(
        visible_measurements(request).filter(
            Q(number__icontains=q)
            | Q(item__code__icontains=q)
            | Q(item__description__icontains=q)
            | Q(factory__code__icontains=q)
            | Q(factory__name__icontains=q)
        ).select_related('item', 'factory').order_by('-measurement_date')[:8]
    )
    groups = [
        {
            'label': 'Roteiros',
            'results': [
                {
                    'title': route.description,
                    'meta': f'SAP {route.sap_identifier} · TOTVS {route.totvs_route}',
                    'url': reverse('route_detail', kwargs={'pk': route.pk}),
                }
                for route in routes
            ],
        },
        {
            'label': 'Produtos, conjuntos e peças',
            'results': [
                {
                    'title': f'{item.code} · {item.description}',
                    'meta': item.get_item_type_display(),
                    'url': reverse('item_detail', kwargs={'pk': item.pk}),
                }
                for item in items
            ],
        },
        {
            'label': 'Aferições',
            'results': [
                {
                    'title': f'{measurement.number} · {measurement.item.code}',
                    'meta': f'{measurement.factory.code} · {measurement.get_status_display()}',
                    'url': reverse('measurement_detail', kwargs={'pk': measurement.pk}),
                }
                for measurement in measurements
            ],
        },
    ]
    groups = [group for group in groups if group['results']]
    return JsonResponse({
        'query': q,
        'groups': groups,
        'count': sum(len(group['results']) for group in groups),
    })


@login_required
def dashboard_feed_api(request, feed):
    try:
        page = max(1, int(request.GET.get('page', '1')))
    except (TypeError, ValueError):
        page = 1
    page_size = 40
    start = (page - 1) * page_size
    end = start + page_size

    if feed == 'routes':
        queryset = visible_routes(request).filter(active=True).annotate(
            labor_total=Sum('operations__labor_seconds', filter=Q(operations__active=True))
        ).order_by('-labor_total', 'description')
        total = queryset.count()
        routes = list(queryset[start:end])
        maximum = queryset.first().labor_total if total else Decimal('1')
        maximum = maximum or Decimal('1')
        results = [
            {
                'title': route.description,
                'minutes': float(Decimal(route.labor_total or 0) / Decimal('60')),
                'width': float(Decimal(route.labor_total or 0) / maximum * Decimal('100')),
                'url': reverse('route_detail', kwargs={'pk': route.pk}),
            }
            for route in routes
        ]
    elif feed == 'measurements':
        queryset = (
            visible_measurements(request)
            .exclude(status='DRAFT')
            .select_related('item', 'factory')
            .order_by('-measurement_date', '-id')
        )
        total = queryset.count()
        measurements = list(queryset[start:end])
        results = [
            {
                'item': measurement.item.code,
                'factory': measurement.factory.name,
                'number': measurement.number,
                'date': timezone.localtime(measurement.measurement_date).strftime('%d/%m/%Y %H:%M'),
                'status': measurement.get_status_display(),
                'status_code': measurement.status,
                'url': reverse('measurement_detail', kwargs={'pk': measurement.pk}),
            }
            for measurement in measurements
        ]
    else:
        return JsonResponse({'error': 'Painel não reconhecido.'}, status=404)

    return JsonResponse({
        'results': results,
        'page': page,
        'next_page': page + 1 if end < total else None,
        'total': total,
    })


@login_required
def route_list(request):
    q = request.GET.get('q', '').strip()
    source = request.GET.get('source', '').strip()
    queryset = visible_routes(request).filter(active=True).annotate(
        operation_count=Count('operations', filter=Q(operations__active=True), distinct=True)
    )
    if q:
        queryset = queryset.filter(
            Q(description__icontains=q)
            | Q(sap_group__icontains=q)
            | Q(sap_counter__icontains=q)
            | Q(totvs_route__icontains=q)
            | Q(operations__description__icontains=q)
            | Q(operations__machine_group__icontains=q)
        ).distinct()
    if source == 'sap':
        queryset = queryset.exclude(sap_group__iexact='N/A')
    elif source == 'legacy':
        queryset = queryset.filter(sap_group__iexact='N/A')
    queryset = queryset.order_by('description', 'sap_group', 'sap_counter', 'id')
    page = _paginate(request, queryset, 35)
    return render(request, 'core/routes/list.html', {
        'page_obj': page,
        'q': q,
        'source': source,
    })


@login_required
def route_detail(request, pk):
    route = get_object_or_404(visible_routes(request), pk=pk)
    operations = list(route.operations.filter(active=True).order_by('id'))
    operations.sort(
        key=lambda operation: (
            (0, int(operation.operation_code))
            if operation.operation_code.isdigit()
            else (1, operation.operation_code)
        )
    )
    totals = route_totals(route)
    max_labor = max([operation.labor_seconds for operation in operations] + [Decimal('1')])
    for operation in operations:
        operation.labor_share = (
            float(operation.labor_seconds / totals['labor_seconds'] * Decimal('100'))
            if totals['labor_seconds']
            else 0
        )
        operation.bar_width_css = f'{float(operation.labor_seconds / max_labor * Decimal("100")):.2f}'
    measurements = (
        visible_measurements(request)
        .filter(item__route_links__route=route)
        .select_related('item', 'factory', 'created_by')
        .distinct()
        .order_by('-measurement_date', '-id')[:12]
    )
    item_links = route.item_links.filter(item__in=visible_items(request)).select_related('item')
    return render(request, 'core/routes/detail.html', {
        'route': route,
        'operations': operations,
        'totals': totals,
        'measurements': measurements,
        'item_links': item_links,
    })


@login_required
def import_list(request):
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    queryset = visible_imports(request).select_related('created_by')
    if q:
        queryset = queryset.filter(Q(original_name__icontains=q) | Q(created_by__username__icontains=q))
    if status:
        queryset = queryset.filter(status=status)
    page = _paginate(request, queryset, 25)
    return render(request, 'core/imports/list.html', {
        'page_obj': page,
        'q': q,
        'status': status,
        'status_choices': ImportBatch.STATUS_CHOICES,
    })


@login_required
@staff_required
def import_create(request):
    form = RouteImportForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        batch = None
        try:
            batch = create_import_preview(form.cleaned_data['source_file'], request.user)
            if batch.status == 'PREVIEW' and not batch.error_rows:
                execute_import(batch)
        except Exception:
            logger.exception('Falha ao validar/importar arquivo de roteiros')
            if batch and batch.pk:
                batch.status = 'FAILED'
                summary = dict(batch.summary or {})
                summary['processing_error'] = (
                    'A carga foi interrompida com segurança. Nenhuma alteração parcial foi mantida.'
                )
                batch.summary = summary
                batch.save(update_fields=['status', 'summary', 'updated_at'])
            messages.error(
                request,
                'Não foi possível concluir a importação. Verifique o formato e tente novamente.',
            )
            if batch and batch.pk:
                return redirect('import_preview', pk=batch.pk)
        else:
            register_audit(
                request.user,
                'IMPORT' if batch.status == 'COMPLETED' else 'IMPORT_PREVIEW',
                'ImportBatch',
                batch.pk,
                detail=batch.display_name,
                after={
                    'rows': batch.total_rows,
                    'valid': batch.valid_rows,
                    'errors': batch.error_rows,
                    'routes_created': batch.routes_created,
                    'routes_updated': batch.routes_updated,
                    'routes_ignored': batch.routes_ignored,
                    'operations_created': batch.operations_created,
                    'operations_updated': batch.operations_updated,
                    'operations_ignored': batch.operations_ignored,
                },
                ip_address=client_ip(request),
            )
            if batch.status == 'COMPLETED':
                if batch.summary.get('duplicate'):
                    messages.info(request, 'Este arquivo já havia sido importado e foi ignorado sem reprocessamento.')
                else:
                    messages.success(request, 'Roteiros validados e importados com sucesso.')
            else:
                messages.warning(request, 'O arquivo contém pendências. Nenhum dado foi importado.')
            return redirect('import_preview', pk=batch.pk)
    return render(request, 'core/imports/form.html', {'form': form})


@login_required
def import_preview(request, pk):
    batch = get_object_or_404(visible_imports(request).select_related('created_by'), pk=pk)
    return render(request, 'core/imports/preview.html', {
        'batch': batch,
        'summary': batch.summary or {},
    })


@login_required
def item_list(request):
    q = request.GET.get('q', '').strip()
    item_type = request.GET.get('type', '').strip()
    queryset = visible_items(request).select_related('parent').annotate(
        children_count=Count('children', filter=Q(children__in=visible_items(request)), distinct=True),
        measurement_count=Count('measurements', filter=Q(measurements__in=visible_measurements(request)), distinct=True),
    )
    if q:
        queryset = queryset.filter(Q(code__icontains=q) | Q(description__icontains=q))
    if item_type:
        queryset = queryset.filter(item_type=item_type)
    queryset = queryset.order_by('code', 'id')
    page = _paginate(request, queryset, 30)
    parent_ids = [item.parent_id for item in page.object_list if item.parent_id]
    allowed_parents = set(visible_items(request).filter(pk__in=parent_ids).values_list('pk', flat=True))
    for item in page.object_list:
        item.visible_parent = item.parent if item.parent_id in allowed_parents else None
    return render(request, 'core/items/list.html', {
        'page_obj': page,
        'q': q,
        'item_type': item_type,
        'type_choices': CatalogItem.TYPE_CHOICES,
    })


@login_required
def item_create(request):
    form = CatalogItemForm(request.POST or None, request=request)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.created_by = request.user
        item.save()
        form.save_m2m()
        register_audit(
            request.user,
            'CREATE',
            'CatalogItem',
            item.pk,
            detail=str(item),
            ip_address=client_ip(request),
        )
        messages.success(request, 'Item incluído no catálogo.')
        return redirect('item_detail', pk=item.pk)
    return render(request, 'core/items/form.html', {
        'form': form,
        'title': 'Novo item do catálogo',
    })


@login_required
def item_edit(request, pk):
    item = get_object_or_404(visible_items(request), pk=pk)
    require_item_editor(request.user, item)
    form = CatalogItemForm(request.POST or None, instance=item, request=request)
    if request.method == 'POST' and form.is_valid():
        form.save()
        register_audit(
            request.user,
            'UPDATE',
            'CatalogItem',
            item.pk,
            detail=str(item),
            ip_address=client_ip(request),
        )
        messages.success(request, 'Item atualizado.')
        return redirect('item_detail', pk=item.pk)
    return render(request, 'core/items/form.html', {
        'form': form,
        'title': 'Editar item',
        'item': item,
    })


@login_required
@require_POST
def item_delete(request, pk):
    item = get_object_or_404(visible_items(request), pk=pk)
    require_item_editor(request.user, item)
    if item.children.exists():
        messages.error(
            request,
            'O item possui componentes vinculados. Remova ou realoque os itens filhos antes de apagar.',
        )
        return redirect('item_detail', pk=item.pk)
    if FieldMeasurement.all_objects.filter(item=item).exists():
        messages.error(
            request,
            'O item possui aferições e não pode ser apagado sem destruir o histórico. Use Editar item para inativá-lo.',
        )
        return redirect('item_detail', pk=item.pk)

    item_id = item.pk
    detail = str(item)
    register_audit(
        request.user,
        'DELETE',
        'CatalogItem',
        item_id,
        detail=detail,
        before={'code': item.code, 'description': item.description},
        ip_address=client_ip(request),
    )
    try:
        item.delete()
    except ProtectedError:
        messages.error(
            request,
            'O item possui referências históricas protegidas e não pode ser apagado. Inative-o na edição.',
        )
        return redirect('item_detail', pk=item_id)
    messages.success(request, f'Item {detail} apagado com segurança.')
    return redirect('item_list')


def _tree_children(item, request, depth=0, max_depth=8):
    if depth >= max_depth:
        return []
    return [
        {
            'item': child,
            'depth': depth,
            'children': _tree_children(child, request, depth + 1, max_depth),
        }
        for child in item.children.filter(active=True, pk__in=visible_items(request)).order_by('code')
    ]


@login_required
def item_detail(request, pk):
    item = get_object_or_404(visible_items(request).select_related('parent', 'created_by'), pk=pk)
    links, primary_route = _routes_for_item(item, request=request)
    primary_operations = []
    primary_totals = None
    if primary_route:
        primary_operations = list(primary_route.operations.filter(active=True).order_by('id'))
        primary_operations.sort(
            key=lambda operation: (
                (0, int(operation.operation_code))
                if operation.operation_code.isdigit()
                else (1, operation.operation_code)
            )
        )
        primary_totals = route_totals(primary_route)
    measurements = (
        item.measurements.filter(factory__in=view_factories(request))
        .select_related('factory', 'created_by')
        .order_by('-measurement_date', '-id')[:20]
    )
    comparison = item_factory_comparison(item, primary_route, factories=view_factories(request))
    return render(request, 'core/items/detail.html', {
        'item': item,
        'links': links,
        'primary_route': primary_route,
        'primary_operations': primary_operations,
        'primary_totals': primary_totals,
        'measurements': measurements,
        'tree': _tree_children(item, request),
        'comparison': comparison,
        'can_edit_item': can_edit_item(request.user, item),
        'item_measurement_count': item.measurements.filter(factory__in=view_factories(request)).count(),
        'can_register_item': item.factories.filter(pk__in=edit_factories(request.user)).filter(pk__in=view_factories(request)).exists(),
        'visible_parent': item.parent if item.parent_id and visible_items(request).filter(pk=item.parent_id).exists() else None,
    })


@login_required
@require_POST
def item_route_add(request, pk):
    item = get_object_or_404(visible_items(request), pk=pk)
    require_item_editor(request.user, item)
    try:
        route_id = int(request.POST.get('route_id', ''))
        route = visible_routes(request).get(pk=route_id, active=True)
    except (ValueError, Route.DoesNotExist):
        messages.error(request, 'Selecione um roteiro válido.')
        return redirect('item_detail', pk=item.pk)
    if route.factories.exists() and not item.factories.filter(pk__in=route.factories.all()).exists():
        messages.error(request, 'O roteiro não está disponível para as fábricas deste item.')
        return redirect('item_detail', pk=item.pk)
    link, created = visible_links(request).get_or_create(
        item=item,
        route=route,
        defaults={'is_primary': False},
    )
    register_audit(
        request.user,
        'CREATE' if created else 'UPDATE',
        'ItemRouteLink',
        link.pk,
        detail=f'{item.code} -> {route.sap_identifier}',
        after={'item': item.pk},
        ip_address=client_ip(request),
    )
    messages.success(
        request,
        'Roteiro associado. Use “Editar roteiros associados” para definir o principal da lista.',
    )
    return redirect('item_detail', pk=item.pk)


@login_required
def item_routes_edit(request, pk):
    item = get_object_or_404(visible_items(request), pk=pk)
    require_item_editor(request.user, item)
    links = list(
        item.route_links.filter(route__in=visible_routes(request)).select_related('route').order_by('-is_primary', 'route__description')
    )
    if request.method == 'POST':
        current_ids = {link.pk for link in links}
        remove_ids = {
            int(value) for value in request.POST.getlist('remove_link_ids')
            if value.isdigit() and int(value) in current_ids
        }
        primary_link_id = request.POST.get('primary_link_id', '').strip()
        primary_id = int(primary_link_id) if primary_link_id.isdigit() else None
        remaining_ids = current_ids - remove_ids
        if primary_id is not None and primary_id not in remaining_ids:
            messages.error(request, 'O roteiro principal precisa permanecer associado ao item.')
        else:
            blocked_link_ids = set(
                item.route_links.filter(
                    pk__in=remove_ids,
                    route__measurements_selected_for_comparison__item=item,
                ).values_list('pk', flat=True)
            )
            if blocked_link_ids:
                messages.error(
                    request,
                    'Um ou mais roteiros selecionados estão preservados em aferições e não podem ser desvinculados.',
                )
                return render(request, 'core/items/routes_edit.html', {
                    'item': item,
                    'links': links,
                })
            item.route_links.filter(pk__in=remove_ids).delete()
            item.route_links.update(is_primary=False)
            if primary_id is not None:
                item.route_links.filter(pk=primary_id).update(is_primary=True)
            register_audit(
                request.user,
                'UPDATE',
                'CatalogItem',
                item.pk,
                detail=f'Roteiros associados de {item.code}',
                after={
                    'primary_link': primary_id,
                    'removed_links': sorted(remove_ids),
                },
                ip_address=client_ip(request),
            )
            messages.success(request, 'Roteiros associados e referência principal atualizados.')
            return redirect('item_detail', pk=item.pk)
    return render(request, 'core/items/routes_edit.html', {
        'item': item,
        'links': links,
    })


@login_required
def factory_list(request):
    q = request.GET.get('q', '').strip()
    queryset = view_factories(request).select_related('organization').annotate(
        measurement_count=Count('measurements', filter=Q(measurements__deleted_at__isnull=True))
    )
    if q:
        queryset = queryset.filter(
            Q(code__icontains=q)
            | Q(name__icontains=q)
            | Q(organization__name__icontains=q)
        )
    queryset = queryset.order_by('code', 'name', 'id')
    page = _paginate(request, queryset, 30)
    return render(request, 'core/factories/list.html', {
        'page_obj': page,
        'q': q,
    })


@login_required
def factory_form(request, pk=None):
    factory = get_object_or_404(view_factories(request), pk=pk) if pk else None
    if factory:
        require_factory_editor(request.user, factory.pk)
    else:
        require_global_editor(request.user)
    form = FactoryForm(request.POST or None, instance=factory)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        register_audit(
            request.user,
            'UPDATE' if factory else 'CREATE',
            'Factory',
            obj.pk,
            detail=str(obj),
            ip_address=client_ip(request),
        )
        messages.success(request, 'Fábrica salva com sucesso.')
        return redirect('factory_list')
    return render(request, 'core/factories/form.html', {
        'form': form,
        'factory': factory,
    })


@login_required
def measurement_list(request):
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    factory = request.GET.get('factory', '').strip()
    item_id = request.GET.get('item', '').strip()
    route_id = request.GET.get('route', '').strip()
    factory = factory if factory.isdigit() else ''
    item_id = item_id if item_id.isdigit() else ''
    route_id = route_id if route_id.isdigit() else ''
    queryset = visible_measurements(request).select_related('item', 'factory', 'created_by')
    if q:
        queryset = queryset.filter(
            Q(number__icontains=q)
            | Q(item__code__icontains=q)
            | Q(item__description__icontains=q)
        )
    if status:
        queryset = queryset.filter(status=status)
    if factory:
        queryset = queryset.filter(factory_id=factory)
    if item_id:
        queryset = queryset.filter(item_id=item_id)
    if route_id:
        queryset = queryset.filter(comparison_route_id=route_id)
    page = _paginate(request, queryset, 30)
    heatmap_item = visible_items(request).filter(pk=item_id).first() if item_id else None
    heatmap_route = visible_routes(request).filter(pk=route_id).first() if route_id else None
    heatmap_factory = view_factories(request).filter(pk=factory).first() if factory else None
    return render(request, 'core/measurements/list.html', {
        'page_obj': page,
        'q': q,
        'status': status,
        'factory_id': factory,
        'item_id': item_id,
        'route_id': route_id,
        'heatmap_item': heatmap_item,
        'heatmap_route': heatmap_route,
        'heatmap_factory': heatmap_factory,
        'heatmap_filter_active': bool(item_id or route_id),
        'status_choices': FieldMeasurement.STATUS_CHOICES,
        'factories': view_factories(request).filter(active=True),
    })


@login_required
def measurement_create(request):
    initial = {
        'measurer_name': request.user.get_full_name().strip() or request.user.username,
        'factory': getattr(request, 'active_factory_id', None) or policy(request).factory_id,
    }
    if request.GET.get('factory', '').isdigit():
        selected = int(request.GET['factory'])
        if edit_factories(request.user).filter(pk=selected, pk__in=view_factories(request)).exists():
            initial['factory'] = selected
    if request.GET.get('item', '').isdigit():
        initial['item'] = request.GET.get('item')
    form = FieldMeasurementForm(request.POST or None, initial=initial, request=request)
    steps = (
        _posted_steps(request.POST)
        if request.method == 'POST'
        else [{'token': 'step-1', 'substeps': []}]
    )
    if request.method == 'POST' and form.is_valid():
        try:
            measurement = save_measurement(
                form,
                request.POST,
                request.user,
                ip_address=client_ip(request),
            )
        except ValueError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                'Aferição salva com o roteiro de comparação selecionado e histórico preservado.',
            )
            return redirect('measurement_detail', pk=measurement.pk)
    return render(request, 'core/measurements/form.html', {
        'form': form,
        'steps': steps,
        'title': 'Nova aferição',
        'measurement': None,
        'draft_enabled': True,
        'server_posted': request.method == 'POST',
    })


@login_required
def measurement_edit(request, pk):
    measurement = get_object_or_404(visible_measurements(request), pk=pk)
    require_measurement_editor(request.user, measurement)
    if measurement.status == 'VALIDATED':
        messages.warning(
            request,
            'Aferições validadas permanecem bloqueadas. Registre uma nova aferição para preservar o histórico.',
        )
        return redirect('measurement_detail', pk=measurement.pk)
    form = FieldMeasurementForm(request.POST or None, instance=measurement, request=request)
    steps = (
        _posted_steps(request.POST)
        if request.method == 'POST'
        else [_step_to_form_row(step) for step in measurement.steps.prefetch_related('substeps')]
    )
    if request.method == 'POST' and form.is_valid():
        try:
            measurement = save_measurement(
                form,
                request.POST,
                request.user,
                instance=measurement,
                ip_address=client_ip(request),
            )
        except ValueError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, 'Aferição atualizada.')
            return redirect('measurement_detail', pk=measurement.pk)
    return render(request, 'core/measurements/form.html', {
        'form': form,
        'steps': steps or [None],
        'title': f'Editar {measurement.number}',
        'measurement': measurement,
        'draft_enabled': False,
        'server_posted': request.method == 'POST',
    })


@login_required
def measurement_detail(request, pk):
    measurement = get_object_or_404(
        visible_measurements(request)
        .select_related(
            'item', 'factory', 'created_by', 'validated_by', 'comparison_route',
        )
        .prefetch_related('steps__substeps'),
        pk=pk,
    )
    validation = measurement.validations.select_related('validated_by', 'analyzed_route').first()
    requested_route_id = request.GET.get('route', '').strip()
    if not requested_route_id and validation and validation.analyzed_route_id:
        requested_route_id = str(validation.analyzed_route_id)
    if not requested_route_id and measurement.comparison_route_id:
        requested_route_id = str(measurement.comparison_route_id)
    route_links, analysis_route = _routes_for_item(
        measurement.item,
        requested_route_id,
        default_to_primary=True,
        request=request,
    )
    metrics = measurement_metrics(measurement, analysis_route)
    route_operations = []
    if analysis_route:
        route_operations = list(analysis_route.operations.filter(active=True).order_by('id'))
        route_operations.sort(
            key=lambda operation: (
                (0, int(operation.operation_code))
                if operation.operation_code.isdigit()
                else (1, operation.operation_code)
            )
        )

    item_comparison = item_factory_comparison(measurement.item, analysis_route, factories=view_factories(request))
    if len(item_comparison['rows']) >= 2:
        suggested_reference = item_comparison['recommended_seconds']
    elif metrics['route']:
        suggested_reference = metrics['route']['labor_seconds']
    else:
        suggested_reference = metrics['labor_per_unit_seconds']

    validation_form = MeasurementValidationForm(initial={
        'result': metrics['classification'],
        'analyzed_route_id': analysis_route.pk if analysis_route else None,
        'reference_minutes': (
            (suggested_reference / Decimal('60')).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
            if suggested_reference is not None
            else None
        ),
    })
    siblings = (
        visible_measurements(request)
        .filter(item=measurement.item)
        .exclude(pk=measurement.pk)
        .select_related('factory')
        .order_by('-measurement_date', '-id')[:10]
    )
    route_revision_count = analysis_route.versions.count() if analysis_route else 0
    return render(request, 'core/measurements/detail.html', {
        'measurement': measurement,
        'metrics': metrics,
        'analysis_route': analysis_route,
        'route_links': route_links,
        'route_operations': route_operations,
        'validation': validation,
        'validation_form': validation_form,
        'suggested_reference': suggested_reference,
        'item_comparison': item_comparison,
        'siblings': siblings,
        'route_revision_count': route_revision_count,
        'can_edit_measurement': policy(request).can_edit_factory(measurement.factory_id),
        'can_validate_measurement': policy(request).can_edit_factory(measurement.factory_id) and policy(request).can_validate,
        'next_review_date': timezone.localtime(measurement.measurement_date).date() + timedelta(days=settings.MEASUREMENT_REVIEW_DAYS),
    })


@login_required
def measurement_delete(request, pk):
    measurement = get_object_or_404(visible_measurements(request), pk=pk)
    require_measurement_editor(request.user, measurement)
    from .forms import MeasurementDeletionForm
    form = MeasurementDeletionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        delete_measurement(measurement, request.user, form.cleaned_data['reason'], ip_address=client_ip(request))
        messages.success(request, f'Aferição {measurement.number} excluída. O histórico permanece na auditoria.')
        return redirect('measurement_list')
    return render(request, 'core/measurements/delete.html', {'measurement': measurement, 'form': form})


@login_required
@require_POST
def measurement_conclude(request, pk):
    measurement = get_object_or_404(visible_measurements(request), pk=pk)
    require_measurement_editor(request.user, measurement)
    try:
        conclude_measurement(measurement, request.user, ip_address=client_ip(request))
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, 'Aferição concluída e disponível para análise/validação.')
    return redirect('measurement_detail', pk=measurement.pk)


@login_required
@require_POST
def measurement_validate(request, pk):
    measurement = get_object_or_404(visible_measurements(request), pk=pk)
    require_measurement_editor(request.user, measurement, validate=True)
    form = MeasurementValidationForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Revise os campos do parecer técnico.')
        return redirect('measurement_detail', pk=measurement.pk)
    try:
        validation = validate_measurement(
            measurement,
            form,
            request.user,
            ip_address=client_ip(request),
        )
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, 'Aferição validada. O histórico e o roteiro analisado foram preservados.')
        if validation.analyzed_route_id:
            detail_url = reverse('measurement_detail', kwargs={'pk': measurement.pk})
            return redirect(f'{detail_url}?route={validation.analyzed_route_id}')
    return redirect('measurement_detail', pk=measurement.pk)


@login_required
def comparison_view(request):
    item_id = request.GET.get('item', '').strip()
    if item_id and not item_id.isdigit():
        raise Http404
    route_id = request.GET.get('route', '').strip()
    item = None
    route = None
    route_links = []
    comparison = None
    if item_id:
        item = get_object_or_404(visible_items(request), pk=item_id)
        route_links, route = _routes_for_item(item, route_id, request=request)
        comparison = item_factory_comparison(item, route, factories=view_factories(request))
    return render(request, 'core/comparison/index.html', {
        'item': item,
        'route': route,
        'route_links': route_links,
        'comparison': comparison,
    })


@login_required
def analytics_dashboard(request):
    available_factories = list(
        view_factories(request)
        .filter(measurements__status__in=['CONCLUDED', 'UNDER_REVIEW', 'VALIDATED'], measurements__deleted_at__isnull=True)
        .distinct()
        .order_by('code', 'name')
    )
    # The global selection is the only factory filter for this screen.
    selected_factories = list(view_factories(request).order_by('code')) if factory_selection(request) is not None else []
    selected_factory_ids = [factory.pk for factory in selected_factories]
    # Compatibilidade de contexto para integrações que ainda leem a seleção unitária.
    selected_factory = selected_factories[0] if len(selected_factories) == 1 else None

    measurement_queryset = (
        visible_measurements(request)
        .exclude(status='DRAFT')
        .select_related('item', 'factory', 'comparison_route')
        .prefetch_related('steps')
        .order_by('-measurement_date', '-id')
    )
    measurements = list(
        measurement_queryset
    )
    item_ids = {measurement.item_id for measurement in measurements}
    primary_routes = {}
    for link in (
        visible_links(request)
        .filter(item_id__in=item_ids, route__active=True)
        .select_related('route')
        .order_by('item_id', '-is_primary', 'route__description', 'id')
    ):
        primary_routes.setdefault(link.item_id, link.route)

    all_analysis_routes = {
        route.pk: route
        for route in primary_routes.values()
    }
    all_analysis_routes.update({
        measurement.comparison_route_id: measurement.comparison_route
        for measurement in measurements
        if measurement.comparison_route_id and measurement.comparison_route
    })
    route_references = {
        route.pk: route_totals(route)
        for route in all_analysis_routes.values()
    }
    records = []
    item_route_stats = defaultdict(
        lambda: {'item': None, 'route': None, 'values': [], 'by_factory': defaultdict(list)}
    )
    factory_counts = defaultdict(int)
    for measurement in measurements:
        route = measurement.comparison_route or primary_routes.get(measurement.item_id)
        if route is None:
            continue
        metrics = measurement_metrics(measurement, route, route_references[route.pk])
        deviation = metrics['deviation_percent']
        reference_seconds = metrics['route']['labor_seconds'] if metrics['route'] else None
        if deviation is None or not reference_seconds:
            continue
        record = {
            'measurement': measurement,
            'route': route,
            'observed_seconds': metrics['labor_per_unit_seconds'],
            'reference_seconds': reference_seconds,
            'deviation': deviation,
            'classification': metrics['classification'],
        }
        records.append(record)
        item_bucket = item_route_stats[(measurement.item_id, route.pk)]
        item_bucket['item'] = measurement.item
        item_bucket['route'] = route
        item_bucket['values'].append(deviation)
        item_bucket['by_factory'][measurement.factory_id].append(deviation)
        factory_counts[measurement.factory_id] += 1

    factories_by_id = {
        factory.pk: factory
        for factory in view_factories(request).filter(pk__in=factory_counts).order_by('code')
    }
    factory_ids = sorted(
        factory_counts,
        key=lambda current_factory_id: factories_by_id[current_factory_id].code,
    )
    factories = [factories_by_id[factory_id] for factory_id in factory_ids]

    ranked_items = []
    for bucket in item_route_stats.values():
        values = bucket['values']
        bucket['average_abs'] = sum((abs(value) for value in values), Decimal('0')) / len(values)
        bucket['average_signed'] = sum(values, Decimal('0')) / len(values)
        ranked_items.append(bucket)
    ranked_items.sort(key=lambda bucket: bucket['average_abs'], reverse=True)

    heatmap_rows = []
    for bucket in ranked_items:
        cells = []
        for factory_id in factory_ids:
            values = bucket['by_factory'].get(factory_id, [])
            if not values:
                cells.append({
                    'empty': True,
                    'factory': factories_by_id[factory_id],
                })
                continue
            average = sum(values, Decimal('0')) / len(values)
            cells.append({
                'empty': False,
                'value': average,
                'classification': classify_deviation(average),
                'count': len(values),
                'factory': factories_by_id[factory_id],
            })
        heatmap_rows.append({
            'item': bucket['item'],
            'route': bucket['route'],
            'average_abs': bucket['average_abs'],
            'cells': cells,
        })

    scatter_source = sorted(records, key=lambda row: abs(row['deviation']), reverse=True)[:120]
    max_seconds = max(
        [Decimal('1')]
        + [row['observed_seconds'] for row in scatter_source]
        + [row['reference_seconds'] for row in scatter_source]
    )
    scatter_points = []
    for record in scatter_source:
        scatter_points.append({
            **record,
            'x': f'{float(60 + record["reference_seconds"] / max_seconds * Decimal("880")):.2f}',
            'y': f'{float(370 - record["observed_seconds"] / max_seconds * Decimal("320")):.2f}',
            'reference_minutes': record['reference_seconds'] / Decimal('60'),
            'observed_minutes': record['observed_seconds'] / Decimal('60'),
        })

    scatter_ticks = []
    for index in range(5):
        ratio = Decimal(index) / Decimal('4')
        value_seconds = max_seconds * ratio
        scatter_ticks.append({
            'x': f'{float(60 + ratio * Decimal("880")):.2f}',
            'y': f'{float(370 - ratio * Decimal("320")):.2f}',
            'value': str(
                (value_seconds / Decimal('60')).quantize(
                    Decimal('1'),
                    rounding=ROUND_HALF_UP,
                )
            ),
        })

    bottlenecks = sorted(records, key=lambda row: abs(row['deviation']), reverse=True)[:100]
    absolute_values = [abs(row['deviation']) for row in records]
    average_deviation = (
        sum(absolute_values, Decimal('0')) / len(absolute_values)
        if absolute_values
        else Decimal('0')
    )
    critical_count = sum(1 for row in records if row['classification'] == 'CRITICAL')
    review_items = len({
        bucket['item'].pk
        for bucket in ranked_items
        if bucket['average_abs'] > Decimal('20')
    })

    decision_buckets = {}
    for record in records:
        measurement = record['measurement']
        key = (measurement.item_id, measurement.factory_id, record['route'].pk)
        bucket = decision_buckets.setdefault(key, {
            'item': measurement.item,
            'factory': measurement.factory,
            'route': record['route'],
            'values': [],
            'latest_measurement': measurement,
        })
        bucket['values'].append(record['deviation'])
        if measurement.measurement_date > bucket['latest_measurement'].measurement_date:
            bucket['latest_measurement'] = measurement
    decision_rows = []
    for bucket in decision_buckets.values():
        values = bucket.pop('values')
        bucket['average_signed'] = sum(values, Decimal('0')) / len(values)
        bucket['average_abs'] = sum((abs(value) for value in values), Decimal('0')) / len(values)
        bucket['count'] = len(values)
        bucket['classification'] = classify_deviation(bucket['average_abs'])
        decision_rows.append(bucket)
    decision_rows.sort(key=lambda row: row['average_abs'], reverse=True)

    return render(request, 'core/analytics/index.html', {
        'records_count': len(records),
        'available_factories': available_factories,
        'selected_factory': selected_factory,
        'selected_factories': selected_factories,
        'selected_factory_ids': selected_factory_ids,
        'average_deviation': average_deviation,
        'critical_count': critical_count,
        'review_items': review_items,
        'factories': factories,
        'heatmap_rows': heatmap_rows,
        'scatter_points': scatter_points,
        'scatter_ticks': scatter_ticks,
        'scatter_max_minutes': max_seconds / Decimal('60'),
        'bottlenecks': bottlenecks,
        'ranked_items': ranked_items[:100],
        'decision_rows': decision_rows[:100],
    })


@login_required
def audit_list(request):
    q = request.GET.get('q', '').strip()
    action = request.GET.get('action', '').strip()
    queryset = visible_audits(request).select_related('user')
    if q:
        queryset = queryset.filter(
            Q(entity__icontains=q)
            | Q(entity_id__icontains=q)
            | Q(detail__icontains=q)
            | Q(user__username__icontains=q)
        )
    if action:
        queryset = queryset.filter(action=action)
    page = _paginate(request, queryset, 40)
    return render(request, 'core/audit/list.html', {
        'page_obj': page,
        'q': q,
        'action': action,
        'action_choices': AuditLog.ACTION_CHOICES,
        'can_clear_audit': can_clear_audit(request.user),
    })


@require_GET
def session_heartbeat(request):
    """Renova somente sessões autenticadas e informa expiração sem redirecionamento HTML."""
    if not request.user.is_authenticated:
        return JsonResponse({'authenticated': False}, status=401)
    request.session.set_expiry(1800)
    request.session.modified = True
    return JsonResponse({'authenticated': True, 'expires_in': 1800})


@login_required
@staff_required
def administration_dashboard(request):
    month_start = timezone.localtime(timezone.now()).replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    latest_audit = visible_audits(request).select_related('user').order_by('-created_at').first()
    return render(request, 'core/administration/index.html', {
        'organization_count': Organization.objects.filter(active=True).count(),
        'factory_count': view_factories(request).filter(active=True).count(),
        'item_count': visible_items(request).filter(active=True).count(),
        'route_count': visible_routes(request).filter(active=True).count(),
        'user_count': get_user_model().objects.filter(is_active=True).count(),
        'pending_imports': visible_imports(request).filter(status='PREVIEW').count(),
        'pending_validations': visible_measurements(request).filter(
            status__in=['CONCLUDED', 'UNDER_REVIEW']
        ).count(),
        'measurements_this_month': visible_measurements(request).filter(
            created_at__gte=month_start,
        ).count(),
        'validations_this_month': visible_measurements(request).filter(
            status='VALIDATED',
            updated_at__gte=month_start,
        ).count(),
        'route_association_count': visible_links(request).count(),
        'audit_log_count': visible_audits(request).count(),
        'latest_audit': latest_audit,
        'default_password_active': (
            request.user.username == 'pcicilini' and request.user.check_password('admin')
        ),
    })


@login_required
def route_autocomplete(request):
    q = request.GET.get('q', '').strip()
    routes = visible_routes(request).filter(active=True)
    if q:
        routes = routes.filter(
            Q(description__icontains=q)
            | Q(sap_group__icontains=q)
            | Q(sap_counter__icontains=q)
            | Q(totvs_route__icontains=q)
        )
    routes = routes.order_by('description', 'sap_group', 'sap_counter')[:30]
    return JsonResponse({'results': [
        {
            'id': route.pk,
            'label': f'{route.description} | SAP {route.sap_identifier} | TOTVS {route.totvs_route}',
            'description': route.description,
            'sap': route.sap_identifier,
            'totvs': route.totvs_route,
        }
        for route in routes
    ]})


@login_required
def item_autocomplete(request):
    q = request.GET.get('q', '').strip()
    items = visible_items(request).filter(active=True)
    if q:
        items = items.filter(Q(code__icontains=q) | Q(description__icontains=q))
    items = list(items.prefetch_related(Prefetch('route_links', queryset=visible_links(request).select_related('route'))).order_by('code')[:500])
    return JsonResponse({'results': [
        {
            'id': item.pk,
            'label': f'{item.code} · {item.description} ({item.get_item_type_display()})',
            'code': item.code,
            'description': item.description,
            'type': item.get_item_type_display(),
            'primary_route': next((
                {
                    'id': link.route_id,
                    'sap': link.route.sap_identifier,
                    'description': link.route.description,
                }
                for link in sorted(item.route_links.all(), key=lambda link: (not link.is_primary, link.pk))
                if link.route.active
            ), None),
        }
        for item in items
    ]})


@login_required
def item_route_blueprint(request, pk):
    item = get_object_or_404(visible_items(request), pk=pk, active=True)
    links = list(
        item.route_links
        .filter(route__active=True, route__in=visible_routes(request))
        .select_related('route')
        .order_by('-is_primary', 'route__description', 'id')
    )
    requested_factory = request.GET.get('factory', '').strip()
    if requested_factory:
        if not requested_factory.isdigit() or not view_factories(request).filter(pk=int(requested_factory)).exists():
            raise Http404
        links = [candidate for candidate in links if route_available_for_factory(candidate.route, int(requested_factory))]
    requested_route_id = request.GET.get('route', '').strip()
    link = next(
        (candidate for candidate in links if str(candidate.route_id) == requested_route_id),
        links[0] if links else None,
    )
    if link is None:
        return JsonResponse({'item': item.code, 'route': None, 'routes': [], 'operations': []})
    operations = link.route.operations.filter(active=True).order_by('operation_code', 'id')[:80]
    return JsonResponse({
        'item': item.code,
        'route': {
            'id': link.route_id,
            'sap': link.route.sap_identifier,
            'totvs': link.route.totvs_route,
            'description': link.route.description,
            'is_primary': link.is_primary,
        },
        'routes': [
            {
                'id': candidate.route_id,
                'sap': candidate.route.sap_identifier,
                'totvs': candidate.route.totvs_route,
                'description': candidate.route.description,
                'is_primary': candidate.is_primary,
            }
            for candidate in links
        ],
        'operations': [
            {
                'code': operation.operation_code,
                'description': operation.description,
                'machine_group': operation.machine_group,
                'labor_seconds': float(operation.labor_seconds),
                'machine_seconds': float(operation.machine_seconds),
            }
            for operation in operations
        ],
    })


@require_GET
@never_cache
def environment_info(request):
    return JsonResponse({'application': 'gestao-tempos', 'profile': settings.APP_PROFILE,
                         'signature': settings.APP_SIGNATURE, 'release': settings.APP_RELEASE})


@login_required
@require_POST
def select_global_factory(request):
    values = [value.strip() for value in request.POST.getlist('factory')]
    access = policy(request)
    if values == ['ALL'] and access.can_view_all:
        selected = 'ALL'
    else:
        if not values or not all(value.isdigit() for value in values):
            raise PermissionDenied('Selecione ao menos uma fábrica autorizada.')
        ids = sorted({int(value) for value in values})
        authorized = set(view_factories(request, apply_selection=False).filter(pk__in=ids, active=True).values_list('pk', flat=True))
        if authorized != set(ids):
            raise PermissionDenied('Uma das fábricas selecionadas não está autorizada no seu perfil.')
        selected = ids
    request.session[f'factory_scope:{request.user.pk}'] = selected
    set_factory_scope(request, None if selected == 'ALL' else selected)
    destination = _factory_destination(request, request.POST.get('next', reverse('dashboard')))
    if 'application/json' in request.headers.get('Accept', ''):
        return JsonResponse({
            'factory_scope': request.factory_scope_key,
            'url': destination,
        })
    return redirect(destination)


def _factory_destination(request, destination):
    """Keep the current screen and compatible filters inside the new factory scope."""
    if not url_has_allowed_host_and_scheme(destination, {request.get_host()}, require_https=request.is_secure()):
        return reverse('dashboard')
    parts = urlsplit(destination)
    try:
        match = resolve(parts.path)
    except Resolver404:
        return reverse('dashboard')
    name = match.url_name
    screen_names = {
        'dashboard', 'global_search', 'route_list', 'route_detail',
        'import_list', 'import_create', 'import_preview',
        'item_list', 'item_create', 'item_detail', 'item_edit', 'item_routes_edit',
        'factory_list', 'factory_create', 'factory_edit',
        'measurement_list', 'measurement_create', 'measurement_detail',
        'measurement_edit', 'measurement_delete', 'measurement_validate', 'comparison', 'analytics',
        'audit_list', 'audit_clear', 'measurement_reviews', 'administration',
        'access_list', 'access_create', 'access_edit',
    }
    if name not in screen_names:
        return reverse('dashboard')
    path = parts.path
    pk = match.kwargs.get('pk')
    if name == 'route_detail' and not visible_routes(request).filter(pk=pk).exists():
        path = reverse('route_list')
    elif name in {'item_detail', 'item_edit', 'item_routes_edit'}:
        item = visible_items(request).filter(pk=pk).first()
        if item is None:
            path = reverse('item_list')
        elif name != 'item_detail' and not can_edit_item(request.user, item):
            path = reverse('item_detail', args=[pk])
    elif name in {'measurement_detail', 'measurement_edit', 'measurement_delete', 'measurement_validate'}:
        measurement = visible_measurements(request).filter(pk=pk).first()
        if measurement is None:
            path = reverse('measurement_list')
        elif name != 'measurement_detail' and (
            not policy(request).can_edit_factory(measurement.factory_id)
            or (name == 'measurement_validate' and not policy(request).can_validate)
        ):
            path = reverse('measurement_detail', args=[pk])
    elif name == 'audit_clear' and not can_clear_audit(request.user):
        path = reverse('audit_list')
    elif name == 'factory_edit' and (
        not view_factories(request).filter(pk=pk).exists()
        or not policy(request).can_edit_factory(pk)
    ):
        path = reverse('factory_list')
    elif name in {'item_create', 'measurement_create'} and not (
        policy(request).can_edit_all
        or view_factories(request).filter(pk=policy(request).factory_id).exists()
    ):
        path = reverse('item_list' if name == 'item_create' else 'measurement_list')
    elif name in {'administration', 'access_list', 'access_create', 'access_edit', 'import_create', 'factory_create'} and not policy(request).can_edit_all:
        path = reverse('import_list' if name == 'import_create' else 'factory_list')
    elif name == 'import_preview' and not visible_imports(request).filter(pk=pk).exists():
        path = reverse('import_list')

    # Old factory and pagination filters must not mask the newly selected data.
    params = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if key in {'factory', 'page'}:
            continue
        if key in {'item', 'route'} and value:
            queryset = visible_items(request) if key == 'item' else visible_routes(request)
            if not value.isdigit() or not queryset.filter(pk=value).exists():
                continue
        params.append((key, value))
    query = urlencode(params)
    return f'{path}?{query}' if query else path


@login_required
def measurement_reviews(request):
    status = request.GET.get('status', 'pending')
    q = request.GET.get('q', '').strip()
    queryset = review_queryset(request)
    if status == 'never':
        queryset = queryset.filter(priority=0)
    elif status == 'overdue':
        queryset = queryset.filter(priority=1)
    elif status == 'soon':
        queryset = queryset.filter(priority=2)
    elif status == 'current':
        queryset = queryset.filter(priority=3)
    elif status != 'all':
        status = 'pending'
        queryset = queryset.filter(priority__lte=2)
    if q:
        queryset = queryset.filter(Q(catalogitem__code__icontains=q) | Q(catalogitem__description__icontains=q) | Q(factory__name__icontains=q))
    page = _paginate(request, queryset, 40)
    for row in page.object_list:
        decorate_review(row, request)
    return render(request, 'core/reviews/list.html', {'page_obj': page, 'status': status, 'q': q, 'review_summary': review_summary(request)})


@login_required
@staff_required
def access_list(request):
    accounts = get_user_model().objects.select_related('factory_access__factory').order_by('username')
    return render(request, 'core/access/list.html', {'accounts': accounts})


@login_required
@staff_required
def access_edit(request, pk=None):
    account = get_object_or_404(get_user_model(), pk=pk) if pk else None
    profile = UserFactoryAccess.objects.filter(user=account).first() if account else None
    form = UserAccessForm(request.POST or None, instance=profile, account=account, actor=request.user)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            account = account or get_user_model()()
            account.username = form.cleaned_data['username']
            account.first_name = form.cleaned_data.get('full_name', '')
            account.last_name = ''
            account.is_active = form.cleaned_data['active']
            account.is_staff = form.cleaned_data['access_scope'] == 'ALL'
            account.is_superuser = account.is_staff
            if form.cleaned_data.get('new_password'):
                account.set_password(form.cleaned_data['new_password'])
            account.save()
            profile = form.save(commit=False)
            profile.user = account
            profile.save()
            register_audit(request.user, 'UPDATE' if pk else 'CREATE', 'UserFactoryAccess', profile.pk,
                           detail=f'Perfil de {account.username}', after={
                               'factory': profile.factory_id, 'can_view_all': profile.can_view_all,
                               'can_edit_all': profile.can_edit_all, 'can_validate': profile.can_validate,
                           }, ip_address=client_ip(request))
        if account.pk == request.user.pk and form.cleaned_data.get('new_password'):
            from django.contrib.auth import update_session_auth_hash
            update_session_auth_hash(request, account)
        messages.success(request, 'Acesso atualizado. A consulta e a edição respeitam o perfil em todas as telas.')
        return redirect('access_list')
    return render(request, 'core/access/form.html', {'form': form, 'account': account})


@login_required
def protected_import_file(request, path):
    if not policy(request).can_view_all:
        raise PermissionDenied('O arquivo pode conter dados de várias fábricas. Consulte os roteiros autorizados na interface.')
    try:
        target = safe_join(str(settings.MEDIA_ROOT), path)
    except Exception as exc:
        raise Http404 from exc
    if not visible_imports(request).filter(source_file=path).exists():
        raise Http404
    try:
        return FileResponse(open(target, 'rb'), as_attachment=True)
    except OSError as exc:
        raise Http404 from exc


@login_required
@require_GET
def system_assistant(request):
    from .assistant import answer
    query = request.GET.get('q', '').strip()
    if not 2 <= len(query) <= 300:
        return JsonResponse({'error': 'Digite uma pesquisa de 2 a 300 caracteres.'}, status=400)
    return JsonResponse(answer(request, query))


@login_required
@require_GET
def navigation_counters(request):
    from .reviews import pending_review_count
    return JsonResponse({'factory_scope':request.factory_scope_key, 'counts': {
        'measurements':visible_measurements(request).count(), 'reviews':pending_review_count(request)}})


@login_required
@require_http_methods(['GET', 'POST'])
def audit_clear(request):
    require_audit_cleaner(request.user)
    from django.core import signing
    from .forms import AuditClearForm
    from .audit_maintenance import clear_audit_logs
    snapshot = AuditLog.objects.aggregate(count=Count('pk'), last=Max('pk'))
    token = signing.dumps({'user':request.user.pk, 'profile':settings.APP_PROFILE,
                           'through_id':snapshot['last'] or 0, 'signature':settings.APP_SIGNATURE}, salt='gestao-tempos:audit-clear')
    form = AuditClearForm(request.POST if request.method == 'POST' else None,
        actor=request.user, initial={'scope_token':token})
    if request.method == 'POST' and form.is_valid():
        try:
            result = clear_audit_logs(request.user, through_id=form.cleaned_data['scope_token'])
        except DatabaseError:
            form.add_error(None, 'Não foi possível limpar a auditoria. Nenhum registro foi removido. Tente novamente.')
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            if result['removed_count']:
                messages.success(request, f"Auditoria limpa: {result['removed_count']} registro(s) excluído(s).")
            else:
                messages.info(request, 'Não há registros pendentes dessa confirmação.')
            return redirect('audit_list')
    return render(request, 'core/audit/clear.html', {'form':form, 'records_count':snapshot['count']})
