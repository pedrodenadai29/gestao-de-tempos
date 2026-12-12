from datetime import datetime, time, timedelta

from django.conf import settings
from django.db.models import Case, Count, Exists, IntegerField, OuterRef, Q, Subquery, Value, When
from django.utils import timezone

from .access import policy, view_factories, visible_items
from .models import CatalogItem, FieldMeasurement


def review_limits(today=None):
    today = today or timezone.localdate()
    interval = settings.MEASUREMENT_REVIEW_DAYS
    notice = settings.MEASUREMENT_REVIEW_NOTICE_DAYS
    zone = timezone.get_current_timezone()
    # Include the entire local date; no UTC/local off-by-one around midnight.
    overdue_before = timezone.make_aware(datetime.combine(today - timedelta(days=interval) + timedelta(days=1), time.min), zone)
    soon_before = timezone.make_aware(datetime.combine(today + timedelta(days=notice - interval + 1), time.min), zone)
    return today, overdue_before, soon_before


def review_queryset(request, today=None):
    _, overdue_before, soon_before = review_limits(today)
    latest = FieldMeasurement.objects.filter(
        item_id=OuterRef('catalogitem_id'), factory_id=OuterRef('factory_id'),
    ).exclude(status='DRAFT').order_by('-measurement_date', '-pk')
    queryset = CatalogItem.factories.through.objects.filter(
        catalogitem__in=visible_items(request).filter(active=True),
        factory__in=view_factories(request).filter(active=True),
    ).select_related('catalogitem', 'factory').annotate(
        last_measured_at=Subquery(latest.values('measurement_date')[:1]),
        last_measurement_id=Subquery(latest.values('pk')[:1]),
        last_measurement_status=Subquery(latest.values('status')[:1]),
    ).annotate(priority=Case(
        When(last_measured_at__isnull=True, then=Value(0)),
        When(last_measured_at__lt=overdue_before, then=Value(1)),
        When(last_measured_at__lt=soon_before, then=Value(2)),
        default=Value(3), output_field=IntegerField(),
    ))
    return queryset.order_by('priority', 'last_measured_at', 'catalogitem__code', 'factory__code')


def review_summary(request):
    if not request.user.is_authenticated:
        return {'never': 0, 'overdue': 0, 'soon': 0, 'current': 0, 'pending': 0}
    summary = review_queryset(request).aggregate(
        never=Count('pk', filter=Q(priority=0)),
        overdue=Count('pk', filter=Q(priority=1)),
        soon=Count('pk', filter=Q(priority=2)),
        current=Count('pk', filter=Q(priority=3)),
    )
    summary['pending'] = summary['never'] + summary['overdue']
    request._review_summary = summary
    return summary


def pending_review_count(request):
    """Count material/factory pairs with no current completed evidence, without sorting the queue."""
    if hasattr(request, '_review_summary'):
        return request._review_summary['pending']
    _, overdue_before, _ = review_limits()
    current = FieldMeasurement.objects.filter(
        item_id=OuterRef('catalogitem_id'), factory_id=OuterRef('factory_id'),
        measurement_date__gte=overdue_before,
    ).exclude(status='DRAFT')
    return CatalogItem.factories.through.objects.filter(
        catalogitem__in=visible_items(request).filter(active=True),
        factory__in=view_factories(request).filter(active=True),
    ).filter(~Exists(current)).count()


def decorate_review(row, request, today=None):
    today = today or timezone.localdate()
    row.review_label = ['Sem aferição concluída', 'Revisão vencida', 'Revisão próxima', 'Em dia'][row.priority]
    row.review_class = ['warning', 'danger', 'info', 'success'][row.priority]
    row.next_review = (
        timezone.localtime(row.last_measured_at).date() + timedelta(days=settings.MEASUREMENT_REVIEW_DAYS)
        if row.last_measured_at else None
    )
    row.days_overdue = max(0, (today - row.next_review).days) if row.next_review else None
    row.can_register = policy(request).can_edit_factory(row.factory_id)
    return row
