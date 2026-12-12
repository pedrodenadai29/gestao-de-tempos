"""Account-restricted removal of audit records, without backups or new receipts."""
from django.contrib.auth import get_user_model
from django.db import transaction

from .access import require_audit_cleaner
from .models import AuditLog


@transaction.atomic
def clear_audit_logs(user, *, through_id):
    require_audit_cleaner(user)
    # Recheck current credentials; serialize requests where row locks are supported.
    actor = get_user_model().objects.select_for_update().get(pk=user.pk)
    require_audit_cleaner(actor)
    if type(through_id) is not int or through_id < 0:
        raise ValueError('Limite de auditoria inválido.')

    # Only the confirmed snapshot is removed. A replay cannot remove later activity.
    # Deleting AuditLog does not delete the users or business records it describes.
    removed, _ = AuditLog.objects.filter(pk__lte=through_id).delete()
    return {'removed_count': removed}
