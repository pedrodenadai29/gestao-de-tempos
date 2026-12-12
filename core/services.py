from decimal import Decimal, InvalidOperation
from ipaddress import ip_address as parse_ip_address
from uuid import uuid4

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .analytics import measurement_metrics
from .access import require_measurement_editor, require_factory_editor, route_available_for_factory
from .models import (
    AuditLog,
    CatalogItem,
    FieldMeasurement,
    MeasurementStep,
    MeasurementSubstep,
    Route,
)

MINUTE_FACTORS = {
    'SS': Decimal('0.01666666666666666666666666667'),
    'MM': Decimal('1'),
    'HH': Decimal('60'),
}


def client_ip(request):
    candidates = []
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if settings.TRUST_PROXY_HEADERS and forwarded:
        candidates.append(forwarded.split(',')[0].strip())
    candidates.append(request.META.get('REMOTE_ADDR', ''))
    for candidate in candidates:
        try:
            return str(parse_ip_address(candidate))
        except ValueError:
            continue
    return None


def register_audit(user, action, entity, entity_id, detail='', before=None, after=None, reason='', ip_address=None):
    return AuditLog.objects.create(
        user=user,
        action=action,
        entity=entity,
        entity_id=str(entity_id),
        detail=detail,
        before=before or {},
        after=after or {},
        reason=reason,
        ip_address=ip_address,
    )


def next_measurement_number():
    return f'AF-{timezone.localdate():%Y%m%d}-{uuid4().hex[:6].upper()}'


def _decimal(value, label, allow_blank=False):
    if allow_blank and (value is None or str(value).strip() == ''):
        return None
    try:
        result = Decimal(str(value).strip().replace(',', '.'))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f'{label}: informe um número válido.') from exc
    if result < 0:
        raise ValueError(f'{label}: valores negativos não são permitidos.')
    return result


def _to_seconds(value, unit, label, allow_blank=False):
    number = _decimal(value, label, allow_blank=allow_blank)
    if number is None:
        return None
    normalized = str(unit or 'MM').strip().upper()
    if normalized not in MINUTE_FACTORS:
        raise ValueError(f'{label}: unidade inválida.')
    normalized_minutes = number * MINUTE_FACTORS[normalized]
    return (normalized_minutes * Decimal('60')).quantize(Decimal('0.001'))


def parse_steps_from_post(post):
    tokens = post.getlist('step_token[]')
    sequences = post.getlist('step_sequence[]')
    operation_codes = post.getlist('step_operation_code[]')
    process_stages = post.getlist('step_process_stage[]')
    standards = post.getlist('step_standard_description[]')
    factory_descriptions = post.getlist('step_factory_description[]')
    quantities = post.getlist('step_quantity[]')
    people = post.getlist('step_people[]')
    times = post.getlist('step_time_value[]')
    time_units = post.getlist('step_time_unit[]')
    machine_times = post.getlist('step_machine_value[]')
    machine_units = post.getlist('step_machine_unit[]')
    notes = post.getlist('step_notes[]')

    count = len(standards)
    if count == 0:
        raise ValueError('Adicione pelo menos uma etapa de fabricação.')

    lists = [
        tokens,
        sequences,
        operation_codes,
        process_stages,
        factory_descriptions,
        quantities,
        people,
        times,
        time_units,
        machine_times,
        machine_units,
        notes,
    ]
    for values in lists:
        while len(values) < count:
            values.append('')

    parsed = []
    used_sequences = set()
    for index in range(count):
        if not str(standards[index]).strip() and not str(times[index]).strip():
            continue
        try:
            sequence = int(sequences[index] or ((index + 1) * 10))
        except ValueError as exc:
            raise ValueError(f'Linha {index + 1}: sequência inválida.') from exc
        if sequence in used_sequences:
            raise ValueError(f'Linha {index + 1}: sequência {sequence} está duplicada.')
        used_sequences.add(sequence)

        process_stage = str(process_stages[index]).strip()
        standard = str(standards[index]).strip()
        if not process_stage:
            raise ValueError(f'Linha {index + 1}: informe a etapa do processo.')
        if not standard:
            raise ValueError(f'Linha {index + 1}: informe a descrição padrão.')

        quantity = _decimal(quantities[index] or '1', f'Linha {index + 1} - quantidade')
        person_count = _decimal(people[index] or '1', f'Linha {index + 1} - pessoas')
        if quantity <= 0 or person_count <= 0:
            raise ValueError(f'Linha {index + 1}: quantidade e pessoas devem ser maiores que zero.')

        elapsed_seconds = _to_seconds(
            times[index],
            time_units[index] or 'MM',
            f'Linha {index + 1} - tempo',
        )
        machine_seconds = _to_seconds(
            machine_times[index],
            machine_units[index] or time_units[index] or 'MM',
            f'Linha {index + 1} - tempo máquina',
            allow_blank=True,
        )
        token = str(tokens[index] or f'step-{index + 1}').strip()
        substep_sequences = post.getlist(f'substep_{token}_sequence[]')
        substep_descriptions = post.getlist(f'substep_{token}_description[]')
        substep_times = post.getlist(f'substep_{token}_time_value[]')
        substep_units = post.getlist(f'substep_{token}_time_unit[]')
        substep_notes = post.getlist(f'substep_{token}_notes[]')
        substeps = []
        used_substep_sequences = set()
        for sub_index, description in enumerate(substep_descriptions):
            description = str(description).strip()
            raw_time = substep_times[sub_index] if sub_index < len(substep_times) else ''
            if not description and not str(raw_time).strip():
                continue
            if not description:
                raise ValueError(
                    f'Linha {index + 1}, microetapa {sub_index + 1}: informe a descrição.'
                )
            try:
                sub_sequence = int(
                    substep_sequences[sub_index]
                    if sub_index < len(substep_sequences) and substep_sequences[sub_index]
                    else (sub_index + 1) * 10
                )
            except ValueError as exc:
                raise ValueError(
                    f'Linha {index + 1}, microetapa {sub_index + 1}: sequência inválida.'
                ) from exc
            if sub_sequence in used_substep_sequences:
                raise ValueError(
                    f'Linha {index + 1}: sequência de microetapa {sub_sequence} duplicada.'
                )
            used_substep_sequences.add(sub_sequence)
            substeps.append({
                'sequence': sub_sequence,
                'description': description,
                'elapsed_seconds': _to_seconds(
                    raw_time,
                    substep_units[sub_index] if sub_index < len(substep_units) else 'SS',
                    f'Linha {index + 1}, microetapa {sub_index + 1} - tempo',
                ),
                'notes': (
                    str(substep_notes[sub_index]).strip()
                    if sub_index < len(substep_notes)
                    else ''
                ),
            })
        parsed.append({
            'sequence': sequence,
            'operation_code': str(operation_codes[index]).strip(),
            'process_stage': process_stage,
            'standard_description': standard,
            'factory_description': str(factory_descriptions[index]).strip(),
            'quantity': quantity,
            'people_count': person_count,
            'elapsed_seconds': elapsed_seconds,
            'machine_seconds': machine_seconds,
            'notes': str(notes[index]).strip(),
            'substeps': substeps,
        })

    if not parsed:
        raise ValueError('Adicione pelo menos uma etapa preenchida.')
    return parsed


@transaction.atomic
def save_measurement(form, post, user, instance=None, ip_address=None):
    if instance and instance.pk:
        current = FieldMeasurement.all_objects.select_for_update().get(pk=instance.pk)
        require_measurement_editor(user, current)
    measurement = form.save(commit=False)
    require_factory_editor(user, measurement.factory_id)
    if instance is None:
        measurement.number = next_measurement_number()
        measurement.created_by = user
    elif instance.status == 'VALIDATED':
        raise ValueError(
            'Uma aferição validada não pode ser editada silenciosamente. '
            'Registre uma nova aferição para preservar o histórico.'
        )

    item_id = form.cleaned_data.get('item_id')
    try:
        measurement.item = CatalogItem.objects.get(pk=item_id, active=True)
    except CatalogItem.DoesNotExist as exc:
        raise ValueError('O produto/conjunto/peça selecionado não existe ou está inativo.') from exc

    measurement.comparison_route = _resolve_analysis_route(
        measurement,
        form.cleaned_data.get('comparison_route_id'),
    )
    if not measurement.item.factories.filter(pk=measurement.factory_id).exists():
        raise ValueError('O item não pertence à fábrica selecionada.')
    if not route_available_for_factory(measurement.comparison_route, measurement.factory_id):
        raise ValueError('O roteiro não está disponível para a fábrica da aferição.')

    if instance is not None and instance.status != 'DRAFT':
        measurement.status = 'DRAFT'
        measurement.validated_by = None
        measurement.validated_at = None

    before = {}
    if instance and instance.pk:
        original = FieldMeasurement.objects.get(pk=instance.pk)
        before = {
            'item': original.item_id,
            'factory': original.factory_id,
            'comparison_route': original.comparison_route_id,
            'status': original.status,
            'steps': original.steps.count(),
        }

    measurement.save()
    steps = parse_steps_from_post(post)
    measurement.steps.all().delete()
    substep_count = 0
    for step_data in steps:
        substeps = step_data.pop('substeps', [])
        step = MeasurementStep.objects.create(measurement=measurement, **step_data)
        MeasurementSubstep.objects.bulk_create([
            MeasurementSubstep(step=step, **substep) for substep in substeps
        ])
        substep_count += len(substeps)

    register_audit(
        user,
        'UPDATE' if instance and instance.pk else 'CREATE',
        'FieldMeasurement',
        measurement.pk,
        detail=f'{measurement.number} - {measurement.item.code} / {measurement.factory.code}',
        before=before,
        after={
            'item': measurement.item_id,
            'factory': measurement.factory_id,
            'comparison_route': measurement.comparison_route_id,
            'status': measurement.status,
            'steps': len(steps),
            'substeps': substep_count,
        },
        ip_address=ip_address,
    )
    return measurement


@transaction.atomic
def conclude_measurement(measurement, user, ip_address=None):
    measurement = FieldMeasurement.all_objects.select_for_update().get(pk=measurement.pk)
    require_measurement_editor(user, measurement)
    if measurement.status == 'VALIDATED':
        raise ValueError('Aferição já validada.')
    if not measurement.steps.exists():
        raise ValueError('A aferição não possui etapas.')
    old_status = measurement.status
    measurement.status = 'CONCLUDED'
    measurement.save(update_fields=['status', 'updated_at'])
    register_audit(
        user,
        'CONCLUDE',
        'FieldMeasurement',
        measurement.pk,
        detail=f'{measurement.number} concluída',
        before={'status': old_status},
        after={'status': measurement.status},
        ip_address=ip_address,
    )
    return measurement


def automatic_diagnosis(measurement, route=None):
    metrics = measurement_metrics(measurement, route)
    deviation = metrics['deviation_percent']
    classification = metrics['classification']
    if route is None:
        text = (
            'A aferição foi preservada sem roteiro de comparação. '
            'Selecione um roteiro associado ao item para analisar a aderência dos tempos.'
        )
    elif deviation is None:
        text = 'O roteiro selecionado não possui tempo homem comparável.'
    else:
        direction = 'acima' if deviation >= 0 else 'abaixo'
        text = (
            f'O tempo homem aferido por unidade está {abs(deviation):.2f}% {direction} '
            f'do tempo homem total do roteiro {route.sap_identifier}. '
            'O resultado é um sinal analítico; valide método, quantidade, recursos e condições locais '
            'antes de recomendar qualquer ajuste no roteiro.'
        )
    return classification, text, metrics


def _resolve_analysis_route(measurement, route_id):
    if not route_id:
        raise ValueError('Selecione o roteiro usado na análise.')
    try:
        return Route.objects.filter(pk=route_id, active=True).filter(
            Q(item_links__item=measurement.item)
            | Q(pk=measurement.comparison_route_id)
        ).distinct().get()
    except Route.DoesNotExist as exc:
        raise ValueError('Selecione um roteiro associado ao produto/conjunto/peça aferido.') from exc


@transaction.atomic
def validate_measurement(measurement, form, user, ip_address=None):
    measurement = FieldMeasurement.all_objects.select_for_update().get(pk=measurement.pk)
    require_measurement_editor(user, measurement, validate=True)
    if measurement.status == 'DRAFT':
        raise ValueError('Conclua a aferição antes de validá-la.')
    if measurement.status == 'VALIDATED':
        raise ValueError('Aferição já validada. Registre uma nova aferição para preservar o histórico.')

    route = _resolve_analysis_route(measurement, form.cleaned_data.get('analyzed_route_id'))
    if not route_available_for_factory(route, measurement.factory_id):
        raise ValueError('O roteiro não está disponível para a fábrica da aferição.')
    _, diagnosis, metrics = automatic_diagnosis(measurement, route)
    validation = form.save(commit=False)
    reference_minutes = form.cleaned_data.get('reference_minutes')
    validation.reference_seconds = (
        (reference_minutes * Decimal('60')).quantize(Decimal('0.001'))
        if reference_minutes is not None
        else None
    )
    validation.measurement = measurement
    validation.analyzed_route = route
    validation.deviation_percent = metrics['deviation_percent']
    validation.diagnosis = diagnosis
    validation.validated_by = user
    validation.validated_at = timezone.now()
    validation.save()

    old_status = measurement.status
    old_comparison_route_id = measurement.comparison_route_id
    measurement.status = 'VALIDATED'
    measurement.comparison_route = route
    measurement.validated_by = user
    measurement.validated_at = validation.validated_at
    measurement.save(update_fields=[
        'status', 'comparison_route', 'validated_by', 'validated_at', 'updated_at',
    ])
    register_audit(
        user,
        'VALIDATE',
        'FieldMeasurement',
        measurement.pk,
        detail=f'{measurement.number} - {validation.get_result_display()}',
        before={
            'status': old_status,
            'comparison_route': old_comparison_route_id,
        },
        after={
            'status': measurement.status,
            'result': validation.result,
            'analyzed_route': route.pk if route else None,
            'comparison_route': measurement.comparison_route_id,
            'deviation_percent': str(validation.deviation_percent or ''),
        },
        reason=validation.technical_notes,
        ip_address=ip_address,
    )
    return validation


@transaction.atomic
def delete_measurement(measurement, user, reason, ip_address=None):
    require_factory_editor(user, measurement.factory_id)
    reason = str(reason or '').strip()
    if len(reason) < 5 or len(reason) > 1000:
        raise ValueError('Informe um motivo de 5 a 1.000 caracteres.')
    locked = FieldMeasurement.all_objects.select_for_update().get(pk=measurement.pk)
    require_factory_editor(user, locked.factory_id)
    if locked.deleted_at:
        return
    locked.deleted_at = timezone.now()
    locked.deleted_by = user
    locked.deletion_reason = reason
    locked.save(update_fields=['deleted_at', 'deleted_by', 'deletion_reason', 'updated_at'])
    register_audit(user, 'DELETE_LOGICAL', 'FieldMeasurement', locked.pk,
        detail=f'{locked.number} - {locked.item.code} / {locked.factory.code}',
        before={'item': locked.item_id, 'factory': locked.factory_id, 'status': locked.status,
                'number': locked.number, 'steps': locked.steps.count(), 'validations': locked.validations.count()},
        after={'factory': locked.factory_id, 'deleted_at': locked.deleted_at.isoformat()},
        reason=reason, ip_address=ip_address)
