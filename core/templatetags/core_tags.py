from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django import template

register = template.Library()


def _rounded_minutes(value):
    """Converte segundos persistidos para minutos inteiros, com arredondamento comercial."""
    return (Decimal(value) / Decimal('60')).quantize(Decimal('1'), rounding=ROUND_HALF_UP)


@register.filter
def duration(value):
    if value in (None, ''):
        return '—'
    try:
        seconds = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return '—'
    return f'{_rounded_minutes(seconds)} min'


@register.filter
def minutes_per_piece(value, decimals=0):
    """Exibe valores armazenados em segundos no padrão corporativo min/pç."""
    if value in (None, ''):
        return '—'
    try:
        return f'{_rounded_minutes(value)} min/pç'
    except (InvalidOperation, TypeError, ValueError):
        return '—'


@register.filter
def minutes_value(value, decimals=0):
    if value in (None, ''):
        return '—'
    try:
        return str(_rounded_minutes(value))
    except (InvalidOperation, TypeError, ValueError):
        return '—'


@register.filter
def number_pt(value, decimals=2):
    if value in (None, ''):
        return '—'
    try:
        number = float(value)
        text = f'{number:,.{int(decimals)}f}'
        return text.replace(',', 'X').replace('.', ',').replace('X', '.')
    except (OverflowError, TypeError, ValueError):
        return str(value)


@register.filter
def percent(value):
    if value in (None, ''):
        return '—'
    try:
        number = float(value)
        prefix = '+' if number > 0 else ''
        return f'{prefix}{number:.1f}%'.replace('.', ',')
    except (OverflowError, TypeError, ValueError):
        return '—'


@register.filter
def status_class(value):
    mapping = {
        'ADEQUATE': 'success', 'VALIDATED': 'success', 'COMPLETED': 'success',
        'ATTENTION': 'warning', 'CONCLUDED': 'warning', 'UNDER_REVIEW': 'warning', 'PREVIEW': 'warning',
        'DIVERGENT': 'danger', 'CRITICAL': 'danger', 'FAILED': 'danger', 'ROUTE_REVIEW': 'danger',
        'DRAFT': 'neutral', 'PROCESSING': 'info',
    }
    return mapping.get(str(value), 'neutral')


@register.simple_tag
def querystring(request, **kwargs):
    query = request.GET.copy()
    for key, value in kwargs.items():
        if value in (None, ''):
            query.pop(key, None)
        else:
            query[key] = value
    return query.urlencode()


@register.filter
def classification_label(value):
    return {
        'ADEQUATE': 'Adequado',
        'ATTENTION': 'Atenção',
        'DIVERGENT': 'Divergente',
        'CRITICAL': 'Crítico',
        'ROUTE_REVIEW': 'Revisão do roteiro sugerida',
    }.get(str(value), str(value))


@register.filter
def entity_label(value):
    """Traduz nomes técnicos persistidos no log sem alterar o histórico."""
    labels = {
        'AuditLog': 'Registro de auditoria',
        'CatalogItem': 'Produto / conjunto / peça',
        'Factory': 'Fábrica',
        'FieldMeasurement': 'Aferição',
        'ImportBatch': 'Importação',
        'ItemRouteLink': 'Associação item / roteiro',
        'MeasurementStep': 'Etapa da aferição',
        'MeasurementSubstep': 'Microetapa da aferição',
        'MeasurementValidation': 'Validação da Engenharia',
        'Organization': 'Organização',
        'Route': 'Roteiro',
        'RouteOperation': 'Operação do roteiro',
        'RouteOperationVersion': 'Histórico da operação',
        'User': 'Usuário',
    }
    raw = str(value or '')
    return labels.get(raw, raw)
