from django.conf import settings
from django.db.models import Count, Q
from .reviews import pending_review_count
from .access import policy, view_factories, edit_factories, visible_measurements, visible_imports, factory_selection


def app_context(request):
    base = {
        'app_profile': settings.APP_PROFILE,
        'app_profile_label': 'TESTE' if settings.APP_PROFILE == 'TEST' else 'REAL',
        'app_storage_namespace': settings.APP_STORAGE_NAMESPACE,
        'review_days': settings.MEASUREMENT_REVIEW_DAYS,
        'review_notice_days': settings.MEASUREMENT_REVIEW_NOTICE_DAYS,
    }
    if not getattr(request, 'user', None) or not request.user.is_authenticated:
        return base
    factories = list(view_factories(request, apply_selection=False).filter(active=True).order_by('code'))
    ids = factory_selection(request)
    selected = [factory for factory in factories if ids is not None and factory.pk in ids]
    summary = ('Todas as fábricas' if ids is None else
               f'{selected[0].code} · {selected[0].name}' if len(selected) == 1 else
               f'{len(selected)} fábricas selecionadas' if selected else 'Selecione as fábricas')
    counts = visible_measurements(request).aggregate(total=Count('pk'), pending=Count('pk', filter=Q(status__in=['CONCLUDED', 'UNDER_REVIEW'])))
    return {
        **base,
        'nav_measurement_count': counts['total'],
        'nav_pending_measurements': counts['pending'],
        'nav_review_count': pending_review_count(request),
        'nav_pending_imports': visible_imports(request).filter(status='PREVIEW').count(),
        'access_policy': policy(request),
        'global_factories': factories,
        'active_factory': selected[0] if len(selected) == 1 else None,
        'factory_scope_key': request.factory_scope_key,
        'scope_is_all': ids is None,
        'scope_factory_ids': ids or (),
        'scope_factory_count': len(factories) if ids is None else len(selected),
        'scope_factory_summary': summary,
        'scope_factories': selected,
        'home_factory': view_factories(request, apply_selection=False).filter(pk=policy(request).factory_id).first(),
        'can_write_active_scope': policy(request).can_edit_all or edit_factories(request.user).filter(pk__in=view_factories(request)).exists(),
        'editable_factory_ids': list(edit_factories(request.user).values_list('pk', flat=True)),
        'app_profile': settings.APP_PROFILE,
        'app_profile_label': 'TESTE' if settings.APP_PROFILE == 'TEST' else 'REAL',
        'app_storage_namespace': settings.APP_STORAGE_NAMESPACE,
        'review_days': settings.MEASUREMENT_REVIEW_DAYS,
        'review_notice_days': settings.MEASUREMENT_REVIEW_NOTICE_DAYS,
    }
