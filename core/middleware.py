from .access import policy_for, view_factories, set_factory_scope
from django.core.exceptions import PermissionDenied


class FactoryScopeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.factory_policy = policy_for(request.user)
        set_factory_scope(request, ())
        if request.user.is_authenticated:
            access = request.factory_policy
            if request.path.startswith('/admin/') and not access.can_edit_all:
                raise PermissionDenied('A administração técnica exige acesso global de edição.')
            key = f'factory_scope:{request.user.pk}'
            saved = request.session.get(key)
            if not access.can_view_all:
                set_factory_scope(request, (access.factory_id,) if access.factory_id else ())
            elif saved == 'ALL':
                set_factory_scope(request, None)
            elif isinstance(saved, (list, tuple)) or (saved is not None and str(saved).isdigit()):
                values = saved if isinstance(saved, (list, tuple)) else [saved]
                ids = {int(value) for value in values if str(value).isdigit()}
                valid = list(view_factories(request, apply_selection=False).filter(pk__in=ids, active=True).values_list('pk', flat=True))
                # Removing an inactive/revoked selection must never broaden it to ALL.
                set_factory_scope(request, valid)
                if set(valid) != ids:
                    request.session[key] = valid
            else:
                set_factory_scope(request, (access.factory_id,) if access.factory_id else None)
        response = self.get_response(request)
        if request.user.is_authenticated:
            # Prevent reuse of authenticated pages after changing user/profile/factory.
            response['Cache-Control'] = 'no-store, private'
        return response
