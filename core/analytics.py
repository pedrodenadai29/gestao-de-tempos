from decimal import Decimal
from statistics import median, pstdev

from django.db.models import Sum

from .models import FieldMeasurement, Route


def safe_percent(current, reference):
    current = Decimal(current or 0)
    reference = Decimal(reference or 0)
    if reference == 0:
        return None
    return ((current - reference) / reference * Decimal('100')).quantize(Decimal('0.01'))


def classify_deviation(percent):
    if percent is None:
        return 'ATTENTION'
    value = abs(Decimal(percent))
    if value <= Decimal('5'):
        return 'ADEQUATE'
    if value <= Decimal('10'):
        return 'ATTENTION'
    if value <= Decimal('20'):
        return 'DIVERGENT'
    return 'CRITICAL'


def route_totals(route: Route):
    values = route.operations.filter(active=True).aggregate(
        prep=Sum('preparation_seconds'),
        labor=Sum('labor_seconds'),
        machine=Sum('machine_seconds'),
    )
    return {
        'preparation_seconds': Decimal(values['prep'] or 0),
        'labor_seconds': Decimal(values['labor'] or 0),
        'machine_seconds': Decimal(values['machine'] or 0),
    }


def measurement_metrics(measurement: FieldMeasurement, route=None, route_reference=None):
    steps = list(measurement.steps.all())
    elapsed = sum((step.elapsed_per_unit_seconds for step in steps), Decimal('0'))
    labor = sum((step.labor_per_unit_seconds for step in steps), Decimal('0'))
    machine = sum(
        (
            (step.machine_seconds or Decimal('0')) / step.quantity
            for step in steps
            if step.quantity
        ),
        Decimal('0'),
    )
    reference = route_reference if route_reference is not None else (route_totals(route) if route else None)
    deviation = safe_percent(labor, reference['labor_seconds']) if reference else None
    return {
        'elapsed_per_unit_seconds': elapsed,
        'labor_per_unit_seconds': labor,
        'machine_per_unit_seconds': machine,
        'route_object': route,
        'route': reference,
        'deviation_percent': deviation,
        'classification': classify_deviation(deviation),
    }


def latest_measurements_by_factory(item, include_draft=False, factories=None):
    queryset = (
        FieldMeasurement.objects
        .filter(item=item)
        .select_related('factory')
        .prefetch_related('steps')
    )
    if not include_draft:
        queryset = queryset.exclude(status='DRAFT')
    if factories is not None:
        queryset = queryset.filter(factory__in=factories)
    queryset = queryset.order_by('factory_id', '-measurement_date', '-id')
    selected = {}
    for measurement in queryset:
        selected.setdefault(measurement.factory_id, measurement)
    return list(selected.values())


def item_factory_comparison(item, route=None, factories=None):
    measurements = latest_measurements_by_factory(item, factories=factories)
    selected_route_totals = route_totals(route) if route else None
    observed_values = []
    rows = []
    for measurement in measurements:
        metrics = measurement_metrics(measurement, route, selected_route_totals)
        observed = metrics['labor_per_unit_seconds']
        observed_values.append(observed)
        rows.append({
            'measurement': measurement,
            'factory': measurement.factory,
            'observed_seconds': observed,
            'route_seconds': metrics['route']['labor_seconds'] if metrics['route'] else None,
            'route_deviation': metrics['deviation_percent'],
            'route_classification': metrics['classification'],
        })

    recommended = Decimal(str(median(observed_values))) if observed_values else None
    standard_deviation = (
        Decimal(str(pstdev([float(value) for value in observed_values])))
        if len(observed_values) >= 2
        else Decimal('0')
    )
    variation_span_percent = None
    if recommended and len(observed_values) >= 2:
        variation_span_percent = (
            (max(observed_values) - min(observed_values))
            / recommended
            * Decimal('100')
        ).quantize(Decimal('0.01'))

    scale_values = [row['observed_seconds'] for row in rows]
    if selected_route_totals and selected_route_totals['labor_seconds']:
        scale_values.append(selected_route_totals['labor_seconds'])
    if recommended:
        scale_values.append(recommended)
    scale_values.append(Decimal('1'))
    max_value = max(scale_values)

    comparable_deviations = [
        abs(row['route_deviation'])
        for row in rows
        if row['route_deviation'] is not None
    ]
    deviation_scale = max(comparable_deviations + [Decimal('20')])

    for row in rows:
        row['median_deviation'] = safe_percent(row['observed_seconds'], recommended) if recommended else None
        row['median_classification'] = classify_deviation(row['median_deviation'])
        route_seconds = row['route_seconds'] or Decimal('0')
        if route_seconds and row['route_deviation'] is not None:
            row['route_position'] = 50.0
            centered_position = (
                Decimal('50')
                + row['route_deviation'] / deviation_scale * Decimal('45')
            )
            row['observed_position'] = float(
                min(Decimal('95'), max(Decimal('5'), centered_position))
            )
        else:
            row['observed_position'] = (
                float(row['observed_seconds'] / max_value * Decimal('100'))
                if max_value else 0
            )
            row['route_position'] = (
                float(route_seconds / max_value * Decimal('100'))
                if route_seconds else 0
            )
        row['line_left'] = min(row['observed_position'], row['route_position']) if route_seconds else row['observed_position']
        row['line_width'] = abs(row['observed_position'] - row['route_position']) if route_seconds else 0
        row['observed_position_css'] = f"{row['observed_position']:.2f}"
        row['route_position_css'] = f"{row['route_position']:.2f}"
        row['line_left_css'] = f"{row['line_left']:.2f}"
        row['line_width_css'] = f"{row['line_width']:.2f}"

    return {
        'route': route,
        'route_totals': selected_route_totals,
        'rows': rows,
        'factories': [row['factory'] for row in rows],
        'recommended_seconds': recommended,
        'standard_deviation_seconds': standard_deviation,
        'variation_span_percent': variation_span_percent,
        'max_seconds': max_value,
        'deviation_scale_percent': deviation_scale,
        'diagnosis': build_comparison_diagnosis(rows, recommended, route),
    }


def build_comparison_diagnosis(rows, recommended, route=None):
    if not rows:
        return {
            'level': 'neutral',
            'title': 'Sem base comparativa',
            'text': 'Cadastre aferições concluídas em pelo menos uma fábrica para iniciar a análise.',
        }

    if route is None:
        return {
            'level': 'neutral',
            'title': 'Selecione um roteiro',
            'text': (
                'As aferições permanecem vinculadas apenas ao item. Escolha um dos roteiros associados '
                'para verificar se o tempo cadastrado precisa de revisão.'
            ),
        }

    route_rows = [row for row in rows if row['route_deviation'] is not None]
    large_same_direction = [row for row in route_rows if row['route_deviation'] >= Decimal('10')]
    if len(route_rows) >= 3 and len(large_same_direction) / len(route_rows) >= 0.70:
        return {
            'level': 'warning',
            'title': 'Possível revisão do roteiro',
            'text': (
                'A maioria das fábricas aferidas está acima do tempo homem cadastrado em mais de 10%. '
                'Avalie base de cálculo, método, lote e parametrização antes de qualquer alteração.'
            ),
        }

    if recommended and len(rows) >= 3:
        outliers = [
            row for row in rows
            if row['median_deviation'] is not None and abs(row['median_deviation']) > Decimal('20')
        ]
        normal = [
            row for row in rows
            if row['median_deviation'] is not None and abs(row['median_deviation']) <= Decimal('10')
        ]
        if len(outliers) == 1 and len(normal) >= 2:
            factory = outliers[0]['factory']
            return {
                'level': 'danger',
                'title': 'Divergência localizada',
                'text': (
                    f'{factory.name} está mais de 20% distante da mediana enquanto outras unidades '
                    'permanecem próximas. Priorize a investigação do método e das condições locais.'
                ),
            }

    if any(row['route_classification'] == 'CRITICAL' for row in rows):
        return {
            'level': 'danger',
            'title': 'Divergências relevantes encontradas',
            'text': (
                'Há aferições com diferença superior a 20% em relação ao roteiro selecionado. '
                'A classificação é um alerta analítico e requer validação da Engenharia.'
            ),
        }

    return {
        'level': 'success',
        'title': 'Base sem desvio crítico',
        'text': (
            'As aferições disponíveis não apresentam um padrão crítico pelas regras atuais. '
            'Amplie a amostra e valide tecnicamente antes de ajustar o roteiro.'
        ),
    }
