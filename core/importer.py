import csv
import hashlib
import re
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook

from .models import (
    Factory,
    ImportBatch,
    Organization,
    Route,
    RouteOperation,
    RouteOperationVersion,
    RouteVersion,
)

TIME_FACTORS = {
    'SS': Decimal('1'),
    'MM': Decimal('60'),
    'HH': Decimal('3600'),
}

EXPECTED_XLSX_HEADERS = {
    'A': 'Roteiro TOTVS (histórico)',
    'B': 'Roteiro / Grupo',
    'C': 'Roteiro / Numerador',
    'D': 'Descrição do roteiro',
    'E': 'Operação do roteiro',
    'F': 'Descrição da operação',
    'G': 'Grupo de máquina',
    'H': 'Tempo de preparação',
    'I': 'Tempo homem',
    'J': 'Tempo máquina',
    'K': 'Unidade',
    'M': 'Código da fábrica (opcional)',
    'N': 'Nome da fábrica (opcional)',
}

MISSING_FACTORY_CODES = {
    '',
    'n/a',
    'na',
    'nao encontrado',
    'não encontrado',
    'sem codigo',
    'sem código',
}


def clean_text(value, default=''):
    if value is None:
        return default
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def normalized_factory_code(code, name):
    """Preserva códigos reais e cria uma chave estável quando a origem não informa um."""
    clean_code = clean_text(code)
    clean_name = clean_text(name)
    if clean_code.casefold() not in MISSING_FACTORY_CODES:
        return clean_code
    if not clean_name:
        return ''

    ascii_name = unicodedata.normalize('NFKD', clean_name).encode('ascii', 'ignore').decode()
    slug = re.sub(r'[^A-Z0-9]+', '-', ascii_name.upper()).strip('-') or 'FABRICA'
    if len(slug) > 22:
        digest = hashlib.sha1(clean_name.casefold().encode('utf-8')).hexdigest()[:6].upper()
        slug = f'{slug[:15].rstrip("-")}-{digest}'
    return f'SEM-COD-{slug}'[:30]


def to_decimal(value, field_name):
    if value in (None, ''):
        return Decimal('0')
    try:
        result = Decimal(str(value).replace(',', '.'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f'{field_name}: valor numérico inválido ({value!r}).') from exc
    if result < 0:
        raise ValueError(f'{field_name}: valores negativos não são permitidos.')
    return result


def seconds_from(value, unit):
    normalized = clean_text(unit).upper()
    if normalized not in TIME_FACTORS:
        raise ValueError(f'Unidade de tempo não reconhecida: {unit!r}. Use SS, MM ou HH.')
    return (value * TIME_FACTORS[normalized]).quantize(Decimal('0.001'))


def route_source_key(totvs_route, sap_group, sap_counter):
    return f'{totvs_route.strip().upper()}|{sap_group.strip().upper()}|{sap_counter.strip().upper()}'


def row_to_record(row, row_number):
    values = list(row[:14]) + [None] * max(0, 14 - len(row))
    (
        totvs,
        sap_group,
        sap_counter,
        route_desc,
        op_code,
        op_desc,
        machine_group,
        prep,
        labor,
        machine,
        unit,
        _reserved,
        factory_code,
        factory_name,
    ) = values[:14]

    totvs = clean_text(totvs, 'N/A') or 'N/A'
    sap_group = clean_text(sap_group, 'N/A') or 'N/A'
    sap_counter = clean_text(sap_counter, 'N/A') or 'N/A'
    route_desc = clean_text(route_desc)
    op_code = clean_text(op_code)
    op_desc = clean_text(op_desc)
    machine_group = clean_text(machine_group)
    unit = clean_text(unit).upper()
    factory_name = clean_text(factory_name)
    factory_code = normalized_factory_code(factory_code, factory_name)

    errors = []
    if not route_desc:
        errors.append('Descrição do roteiro vazia.')
    if not op_code:
        errors.append('Operação do roteiro vazia.')
    if not op_desc:
        errors.append('Descrição da operação vazia.')
    if unit not in TIME_FACTORS:
        errors.append(f'Unidade {unit or "vazia"!r} não suportada.')
    if totvs.upper() == 'N/A' and sap_group.upper() == 'N/A':
        errors.append('Roteiro sem identificação TOTVS e SAP.')
    if bool(factory_code) != bool(factory_name):
        errors.append('As colunas M e N da fábrica devem ser preenchidas em conjunto.')

    try:
        prep_value = to_decimal(prep, 'Tempo de preparação')
        labor_value = to_decimal(labor, 'Tempo homem')
        machine_value = to_decimal(machine, 'Tempo máquina')
    except ValueError as exc:
        errors.append(str(exc))
        prep_value = labor_value = machine_value = Decimal('0')

    if errors:
        return None, errors

    return {
        'row_number': row_number,
        'totvs_route': totvs,
        'sap_group': sap_group,
        'sap_counter': sap_counter,
        'route_description': route_desc,
        'operation_code': op_code,
        'operation_description': op_desc,
        'machine_group': machine_group,
        'raw_preparation': prep_value,
        'raw_labor': labor_value,
        'raw_machine': machine_value,
        'unit': unit,
        'preparation_seconds': seconds_from(prep_value, unit),
        'labor_seconds': seconds_from(labor_value, unit),
        'machine_seconds': seconds_from(machine_value, unit),
        'source_key': route_source_key(totvs, sap_group, sap_counter),
        'factory_code': factory_code,
        'factory_name': factory_name,
    }, []


def iter_xlsx_records(path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        worksheet = workbook.active
        for row_number, row in enumerate(
            worksheet.iter_rows(min_row=3, max_col=14, values_only=True),
            start=3,
        ):
            if not any(value not in (None, '') for value in row[:11]):
                continue
            yield row_number, row[:14]
    finally:
        workbook.close()


def _normalize_header(value):
    return clean_text(value).lower().replace('.', '').replace('_', ' ').strip()


def iter_xls_records(path):
    try:
        import xlrd
    except ImportError as exc:
        raise ValueError(
            'Para arquivos .xls, instale a dependência xlrd definida em requirements.txt.'
        ) from exc
    workbook = xlrd.open_workbook(path, on_demand=True)
    worksheet = workbook.sheet_by_index(0)
    for row_index in range(2, worksheet.nrows):
        row = worksheet.row_values(row_index, start_colx=0, end_colx=min(14, worksheet.ncols))
        if not any(clean_text(value) for value in row[:11]):
            continue
        yield row_index + 1, row[:14]


def iter_csv_records(path):
    with open(path, 'r', encoding='utf-8-sig', newline='') as handle:
        sample = handle.read(4096)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=';,\t|')
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(handle, dialect)
        rows = list(reader)

    if not rows:
        return

    header_index = 0
    first = [_normalize_header(value) for value in rows[0]]
    if not ('grupo' in first or 'numerador' in first) and len(rows) > 1:
        second = [_normalize_header(value) for value in rows[1]]
        if 'grupo' in second or 'numerador' in second:
            header_index = 1

    start = header_index + 1
    for row_number, row in enumerate(rows[start:], start=start + 1):
        if not any(clean_text(value) for value in row[:11]):
            continue
        yield row_number, row[:14]


def iter_source_records(path):
    suffix = Path(path).suffix.lower()
    if suffix == '.xlsx':
        yield from iter_xlsx_records(path)
    elif suffix == '.xls':
        yield from iter_xls_records(path)
    elif suffix == '.csv':
        yield from iter_csv_records(path)
    else:
        raise ValueError('Formato não suportado. Utilize XLSX, XLS ou CSV.')


def calculate_sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _operation_key(record, route_id=None):
    return (
        route_id if route_id is not None else record['source_key'],
        record['operation_code'],
        record['operation_description'],
        record['machine_group'],
    )


def _collect_records(path):
    records = []
    issues = []
    seen_operation_keys = set()
    total_rows = 0
    units = Counter()
    blank_machine_groups = 0
    factory_names_by_code = {}

    for row_number, row in iter_source_records(path):
        total_rows += 1
        record, errors = row_to_record(row, row_number)
        if errors:
            if len(issues) < 100:
                issues.append({'row': row_number, 'errors': errors})
            continue
        natural_key = _operation_key(record)
        if natural_key in seen_operation_keys:
            if len(issues) < 100:
                issues.append({
                    'row': row_number,
                    'errors': ['Operação duplicada no mesmo roteiro (OP + descrição + GM).'],
                })
            continue
        if record['factory_code']:
            known_name = factory_names_by_code.get(record['factory_code'].casefold())
            if known_name and known_name.casefold() != record['factory_name'].casefold():
                if len(issues) < 100:
                    issues.append({
                        'row': row_number,
                        'errors': [
                            f'Código de fábrica {record["factory_code"]!r} possui mais de um nome no arquivo.'
                        ],
                    })
                continue
            factory_names_by_code[record['factory_code'].casefold()] = record['factory_name']
        seen_operation_keys.add(natural_key)
        records.append(record)
        units[record['unit']] += 1
        if not record['machine_group']:
            blank_machine_groups += 1

    return {
        'records': records,
        'issues': issues,
        'total_rows': total_rows,
        'units': dict(units),
        'blank_machine_groups': blank_machine_groups,
    }


def _route_changed(route, record):
    return route.description != record['route_description'] or not route.active


def _operation_changed(operation, record):
    return any([
        operation.preparation_seconds != record['preparation_seconds'],
        operation.labor_seconds != record['labor_seconds'],
        operation.machine_seconds != record['machine_seconds'],
        operation.source_unit != record['unit'],
        operation.raw_preparation != record['raw_preparation'],
        operation.raw_labor != record['raw_labor'],
        operation.raw_machine != record['raw_machine'],
        not operation.active,
    ])


def _comparison_summary(records):
    unique_route_data = {record['source_key']: record for record in records}
    existing_routes = {
        route.source_key: route
        for route in Route.objects.filter(source_key__in=unique_route_data.keys())
    }

    routes_created = routes_updated = routes_ignored = 0
    for source_key, record in unique_route_data.items():
        route = existing_routes.get(source_key)
        if route is None:
            routes_created += 1
        elif _route_changed(route, record):
            routes_updated += 1
        else:
            routes_ignored += 1

    route_ids = [route.pk for route in existing_routes.values()]
    existing_ops = {}
    if route_ids:
        for operation in RouteOperation.objects.filter(route_id__in=route_ids):
            existing_ops[(
                operation.route_id,
                operation.operation_code,
                operation.description,
                operation.machine_group,
            )] = operation

    operations_created = operations_updated = operations_ignored = 0
    for record in records:
        route = existing_routes.get(record['source_key'])
        operation = existing_ops.get(_operation_key(record, route.pk)) if route else None
        if operation is None:
            operations_created += 1
        elif _operation_changed(operation, record):
            operations_updated += 1
        else:
            operations_ignored += 1

    factory_pairs = {
        (record['factory_code'], record['factory_name'])
        for record in records
        if record['factory_code'] and record['factory_name']
    }
    existing_factories = {
        factory.code: factory
        for factory in Factory.objects.filter(
            organization__code='EMPRESA',
            code__in=[code for code, _name in factory_pairs],
        )
    }
    factories_created = factories_updated = factories_ignored = 0
    for code, name in factory_pairs:
        factory = existing_factories.get(code)
        if factory is None:
            factories_created += 1
        elif factory.name != name or not factory.active:
            factories_updated += 1
        else:
            factories_ignored += 1

    return {
        'routes_created': routes_created,
        'routes_updated': routes_updated,
        'routes_ignored': routes_ignored,
        'operations_created': operations_created,
        'operations_updated': operations_updated,
        'operations_ignored': operations_ignored,
        'factories_found': len(factory_pairs),
        'factories_with_generated_code': sum(
            1 for code, _name in factory_pairs if code.startswith('SEM-COD-')
        ),
        'factories_created': factories_created,
        'factories_updated': factories_updated,
        'factories_ignored': factories_ignored,
    }


def analyze_route_file(path):
    collected = _collect_records(path)
    records = collected['records']
    route_keys = {record['source_key'] for record in records}
    sap_routes = {
        record['source_key']
        for record in records
        if record['sap_group'].upper() != 'N/A'
    }
    legacy_routes = route_keys - sap_routes
    summary = {
        'total_rows': collected['total_rows'],
        'valid_rows': len(records),
        'error_rows': collected['total_rows'] - len(records),
        'unique_routes': len(route_keys),
        'sap_routes': len(sap_routes),
        'legacy_routes': len(legacy_routes),
        'units': collected['units'],
        'blank_machine_groups': collected['blank_machine_groups'],
        'issues': collected['issues'],
        'accepted_units': list(TIME_FACTORS.keys()),
        'expected_columns': EXPECTED_XLSX_HEADERS,
    }
    if not summary['error_rows']:
        summary.update(_comparison_summary(records))
    return summary


def create_import_preview(uploaded_file, user):
    batch = ImportBatch(
        original_name=uploaded_file.name,
        created_by=user,
        status='PREVIEW',
    )
    batch.source_file.save(uploaded_file.name, uploaded_file, save=False)
    batch.save()
    batch.sha256 = calculate_sha256(batch.source_file.path)

    duplicate = (
        ImportBatch.objects
        .filter(sha256=batch.sha256, status='COMPLETED')
        .exclude(pk=batch.pk)
        .order_by('-completed_at')
        .first()
    )
    if duplicate:
        batch.status = 'COMPLETED'
        batch.completed_at = timezone.now()
        batch.total_rows = duplicate.total_rows
        batch.valid_rows = duplicate.valid_rows
        batch.routes_ignored = duplicate.summary.get('unique_routes', duplicate.routes_created)
        batch.operations_ignored = duplicate.valid_rows
        batch.summary = {
            'duplicate': True,
            'duplicate_completed_batch_id': duplicate.pk,
            'duplicate_completed_at': (
                duplicate.completed_at.isoformat() if duplicate.completed_at else ''
            ),
            'total_rows': duplicate.total_rows,
            'valid_rows': duplicate.valid_rows,
            'error_rows': 0,
            'unique_routes': batch.routes_ignored,
            'routes_created': 0,
            'routes_updated': 0,
            'routes_ignored': batch.routes_ignored,
            'operations_created': 0,
            'operations_updated': 0,
            'operations_ignored': batch.operations_ignored,
            'factories_created': 0,
            'factories_updated': 0,
            'message': 'Arquivo idêntico já importado; nenhum registro foi reprocessado.',
        }
        batch.save(update_fields=[
            'sha256', 'status', 'completed_at', 'total_rows', 'valid_rows',
            'routes_ignored', 'operations_ignored', 'summary', 'updated_at',
        ])
        return batch

    summary = analyze_route_file(batch.source_file.path)
    batch.total_rows = summary['total_rows']
    batch.valid_rows = summary['valid_rows']
    batch.error_rows = summary['error_rows']
    batch.summary = summary
    batch.save(update_fields=[
        'sha256', 'total_rows', 'valid_rows', 'error_rows', 'summary', 'updated_at',
    ])
    return batch


def _chunks(values, size=500):
    values = list(values)
    for index in range(0, len(values), size):
        yield values[index:index + size]


@transaction.atomic
def execute_import(batch):
    if batch.status != 'PREVIEW':
        raise ValueError('Somente uma importação validada e ainda não processada pode ser executada.')
    if batch.error_rows:
        raise ValueError('Corrija as linhas inválidas antes de executar a importação.')

    batch.status = 'PROCESSING'
    batch.save(update_fields=['status', 'updated_at'])

    collected = _collect_records(batch.source_file.path)
    if collected['issues'] or len(collected['records']) != batch.valid_rows:
        raise ValueError('O arquivo mudou ou contém inconsistências desde a validação inicial.')
    records = collected['records']
    unique_route_data = {record['source_key']: record for record in records}
    now = timezone.now()

    factory_pairs = {
        (record['factory_code'], record['factory_name'])
        for record in records
        if record['factory_code'] and record['factory_name']
    }
    factories_created = factories_updated = 0
    if factory_pairs:
        organization, _ = Organization.objects.get_or_create(
            code='EMPRESA',
            defaults={'name': 'Organização industrial', 'active': True},
        )
        for code, name in sorted(factory_pairs):
            factory = Factory.objects.filter(
                organization=organization,
                code=code,
            ).first()
            if factory is None:
                Factory.objects.create(
                    organization=organization,
                    code=code,
                    name=name,
                    active=True,
                )
                factories_created += 1
            elif factory.name != name or not factory.active:
                factory.name = name
                factory.active = True
                factory.save(update_fields=['name', 'active', 'updated_at'])
                factories_updated += 1

    existing_routes = {route.source_key: route for route in Route.objects.all()}
    new_routes = []
    updated_routes = []
    ignored_routes = 0
    for source_key, record in unique_route_data.items():
        route = existing_routes.get(source_key)
        if route is None:
            new_routes.append(Route(
                source_key=source_key,
                totvs_route=record['totvs_route'],
                sap_group=record['sap_group'],
                sap_counter=record['sap_counter'],
                description=record['route_description'],
                latest_batch=batch,
                active=True,
            ))
        elif _route_changed(route, record):
            route.description = record['route_description']
            route.active = True
            route.latest_batch = batch
            route.updated_at = now
            updated_routes.append(route)
        else:
            ignored_routes += 1

    if new_routes:
        Route.objects.bulk_create(new_routes, batch_size=1000)
    if updated_routes:
        Route.objects.bulk_update(
            updated_routes,
            ['description', 'active', 'latest_batch', 'updated_at'],
            batch_size=1000,
        )

    route_map = {
        route.source_key: route
        for route in Route.objects.filter(source_key__in=unique_route_data.keys())
    }
    changed_route_keys = {route.source_key for route in new_routes + updated_routes}
    RouteVersion.objects.bulk_create([
        RouteVersion(
            route=route_map[source_key],
            batch=batch,
            description=unique_route_data[source_key]['route_description'],
        )
        for source_key in changed_route_keys
    ], batch_size=1000, ignore_conflicts=True)

    affected_route_ids = [route.pk for route in route_map.values()]
    existing_ops = {}
    for chunk in _chunks(affected_route_ids, 400):
        for operation in RouteOperation.objects.filter(route_id__in=chunk):
            existing_ops[(
                operation.route_id,
                operation.operation_code,
                operation.description,
                operation.machine_group,
            )] = operation

    new_ops = []
    updated_ops = []
    ignored_ops = 0
    for record in records:
        route = route_map[record['source_key']]
        key = _operation_key(record, route.pk)
        operation = existing_ops.get(key)
        if operation is None:
            new_ops.append(RouteOperation(
                route=route,
                operation_code=record['operation_code'],
                description=record['operation_description'],
                machine_group=record['machine_group'],
                preparation_seconds=record['preparation_seconds'],
                labor_seconds=record['labor_seconds'],
                machine_seconds=record['machine_seconds'],
                source_unit=record['unit'],
                raw_preparation=record['raw_preparation'],
                raw_labor=record['raw_labor'],
                raw_machine=record['raw_machine'],
                latest_batch=batch,
                active=True,
            ))
        elif _operation_changed(operation, record):
            operation.preparation_seconds = record['preparation_seconds']
            operation.labor_seconds = record['labor_seconds']
            operation.machine_seconds = record['machine_seconds']
            operation.source_unit = record['unit']
            operation.raw_preparation = record['raw_preparation']
            operation.raw_labor = record['raw_labor']
            operation.raw_machine = record['raw_machine']
            operation.latest_batch = batch
            operation.active = True
            operation.updated_at = now
            updated_ops.append(operation)
        else:
            ignored_ops += 1

    if new_ops:
        RouteOperation.objects.bulk_create(new_ops, batch_size=1000)
    if updated_ops:
        RouteOperation.objects.bulk_update(
            updated_ops,
            [
                'preparation_seconds', 'labor_seconds', 'machine_seconds', 'source_unit',
                'raw_preparation', 'raw_labor', 'raw_machine', 'latest_batch', 'active',
                'updated_at',
            ],
            batch_size=1000,
        )

    operation_map = {}
    for chunk in _chunks(affected_route_ids, 400):
        for operation in RouteOperation.objects.filter(route_id__in=chunk):
            operation_map[(
                operation.route_id,
                operation.operation_code,
                operation.description,
                operation.machine_group,
            )] = operation

    changed_operation_keys = {
        (operation.route_id, operation.operation_code, operation.description, operation.machine_group)
        for operation in new_ops + updated_ops
    }
    version_rows = []
    for record in records:
        route = route_map[record['source_key']]
        key = _operation_key(record, route.pk)
        if key not in changed_operation_keys:
            continue
        version_rows.append(RouteOperationVersion(
            operation=operation_map[key],
            batch=batch,
            preparation_seconds=record['preparation_seconds'],
            labor_seconds=record['labor_seconds'],
            machine_seconds=record['machine_seconds'],
            source_unit=record['unit'],
            raw_preparation=record['raw_preparation'],
            raw_labor=record['raw_labor'],
            raw_machine=record['raw_machine'],
        ))
    RouteOperationVersion.objects.bulk_create(
        version_rows,
        batch_size=1000,
        ignore_conflicts=True,
    )

    batch.routes_created = len(new_routes)
    batch.routes_updated = len(updated_routes)
    batch.routes_ignored = ignored_routes
    batch.operations_created = len(new_ops)
    batch.operations_updated = len(updated_ops)
    batch.operations_ignored = ignored_ops
    batch.factories_created = factories_created
    batch.factories_updated = factories_updated
    batch.status = 'COMPLETED'
    batch.completed_at = timezone.now()
    summary = dict(batch.summary or {})
    summary.update({
        'routes_created': batch.routes_created,
        'routes_updated': batch.routes_updated,
        'routes_ignored': batch.routes_ignored,
        'operations_created': batch.operations_created,
        'operations_updated': batch.operations_updated,
        'operations_ignored': batch.operations_ignored,
        'factories_created': batch.factories_created,
        'factories_updated': batch.factories_updated,
        'message': 'Importação concluída; registros existentes e inalterados foram ignorados.',
    })
    batch.summary = summary
    batch.save(update_fields=[
        'routes_created', 'routes_updated', 'routes_ignored',
        'operations_created', 'operations_updated', 'operations_ignored',
        'factories_created', 'factories_updated', 'summary',
        'status', 'completed_at', 'updated_at',
    ])
    return batch
