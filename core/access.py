"""One policy for query scoping and server-side write authorization."""
from dataclasses import dataclass

from django.core.exceptions import PermissionDenied
from django.db.models import CharField, Q
from django.db.models.functions import Cast

from .models import (
    AuditLog, CatalogItem, Factory, FieldMeasurement, ImportBatch,
    ItemRouteLink, Route, RouteOperation, UserFactoryAccess,
)


@dataclass(frozen=True)
class AccessPolicy:
    user_id: int | None
    factory_id: int | None = None
    can_view_all: bool = False
    can_edit_all: bool = False
    can_validate: bool = False

    def can_edit_factory(self, factory_id):
        return bool(self.user_id and (self.can_edit_all or (self.factory_id and self.factory_id == factory_id)))


def policy_for(user):
    if not user or not user.is_authenticated or not user.is_active:
        return AccessPolicy(None)
    try:
        profile = user.factory_access
    except UserFactoryAccess.DoesNotExist:
        # Existing superusers remain recoverable before the bootstrap command runs.
        return AccessPolicy(user.pk, can_view_all=user.is_superuser,
                            can_edit_all=user.is_superuser, can_validate=user.is_superuser)
    return AccessPolicy(user.pk, profile.factory_id, profile.can_view_all,
                        profile.can_edit_all and profile.can_view_all, profile.can_validate)


def policy(request):
    return getattr(request, 'factory_policy', None) or policy_for(request.user)


def factory_selection(request):
    """None means global consultation; a tuple is an explicit, bounded selection."""
    if hasattr(request, 'active_factory_ids'):
        return request.active_factory_ids
    single = getattr(request, 'active_factory_id', None)
    return (single,) if single else None


def set_factory_scope(request, factory_ids):
    selected = None if factory_ids is None else tuple(sorted(set(factory_ids)))
    request.active_factory_ids = selected
    request.active_factory_id = selected[0] if selected and len(selected) == 1 else None
    request.factory_scope_key = 'all' if selected is None else ','.join(map(str, selected)) or 'none'


def view_factories(request, *, apply_selection=True):
    access = policy(request)
    queryset = Factory.objects.all()
    if not access.can_view_all:
        queryset = queryset.filter(pk=access.factory_id) if access.factory_id else queryset.none()
    selected = factory_selection(request)
    if apply_selection and selected is not None:
        queryset = queryset.filter(pk__in=selected)
    return queryset


def edit_factories(user):
    access = policy_for(user)
    queryset = Factory.objects.filter(active=True)
    return queryset if access.can_edit_all else queryset.filter(pk=access.factory_id)


def visible_measurements(request):
    return FieldMeasurement.objects.filter(factory__in=view_factories(request))


def visible_items(request):
    factories = view_factories(request)
    # Old unassigned items are only visible in unrestricted global consultation.
    query = Q(factories__in=factories)
    if policy(request).can_view_all and factory_selection(request) is None:
        query |= Q(factories__isnull=True)
    return CatalogItem.objects.filter(query).distinct()


def visible_routes(request):
    access = policy(request)
    if access.can_view_all and factory_selection(request) is None:
        return Route.objects.all()
    # An unassigned reference has no known factory: include it only in the global view.
    return Route.objects.filter(factories__in=view_factories(request)).distinct()


def visible_operations(request):
    return RouteOperation.objects.filter(route__in=visible_routes(request))


def visible_links(request):
    return ItemRouteLink.objects.filter(item__in=visible_items(request), route__in=visible_routes(request))


def visible_imports(request):
    if policy(request).can_view_all:
        return ImportBatch.objects.all()
    # A batch can contain several factories; its source and totals cannot be safely exposed partially.
    return ImportBatch.objects.none()


def _string_ids(queryset):
    return queryset.annotate(access_string_id=Cast('pk', CharField())).values('access_string_id')


def visible_audits(request):
    if policy(request).can_view_all and factory_selection(request) is None:
        return AuditLog.objects.all()
    return AuditLog.objects.filter(
        Q(entity='FieldMeasurement', entity_id__in=_string_ids(FieldMeasurement.all_objects.filter(factory__in=view_factories(request))))
        | Q(entity='Factory', entity_id__in=_string_ids(view_factories(request)))
        | Q(entity='CatalogItem', entity_id__in=_string_ids(visible_items(request)))
        # Older ItemRouteLink events mix item IDs and link IDs. Only new events
        # with an explicit item reference can be safely scoped for a local reader.
        | Q(entity='ItemRouteLink', after__item__in=visible_items(request).values('pk'))
    )


def can_edit_item(user, item):
    access = policy_for(user)
    if access.can_edit_all:
        return True
    ids = set(item.factories.values_list('pk', flat=True))
    return bool(access.factory_id and ids == {access.factory_id})


def require_global_editor(user):
    if not policy_for(user).can_edit_all:
        raise PermissionDenied('Esta alteração afeta a base compartilhada e exige acesso de edição a todas as fábricas.')


def require_factory_editor(user, factory_id):
    if not policy_for(user).can_edit_factory(factory_id):
        raise PermissionDenied('Você pode consultar este registro, mas só pode modificar dados da sua fábrica de origem.')


def require_item_editor(user, item):
    if not can_edit_item(user, item):
        raise PermissionDenied('Este cadastro é de outra fábrica ou é compartilhado. A edição exige o responsável pela base compartilhada.')


def require_measurement_editor(user, measurement, *, validate=False):
    require_factory_editor(user, measurement.factory_id)
    if getattr(measurement, 'deleted_at', None):
        raise PermissionDenied('Esta aferição foi excluída e não pode ser alterada.')
    if validate and not policy_for(user).can_validate:
        raise PermissionDenied('Seu perfil não permite validar aferições.')


def route_available_for_factory(route, factory_id):
    return not route.factories.exists() or route.factories.filter(pk=factory_id).exists()


# Identidade nominal já exigida pela política de limpeza; uma única fonte.
AUDIT_CLEANER_USERNAME = 'pcicilini'


def can_clear_audit(user):
    return bool(user and user.is_authenticated and user.is_active
        and user.username.casefold() == AUDIT_CLEANER_USERNAME
        and user.is_staff and user.is_superuser and policy_for(user).can_edit_all)


def require_audit_cleaner(user):
    if not can_clear_audit(user):
        raise PermissionDenied('Somente pcicilini com acesso administrativo completo pode limpar a auditoria.')
