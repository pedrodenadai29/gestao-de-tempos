from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone
from django.conf import settings

from core.analytics import classify_deviation, route_totals
from core.models import (
    CatalogItem,
    Factory,
    FieldMeasurement,
    ItemRouteLink,
    MeasurementStep,
    MeasurementSubstep,
    MeasurementValidation,
    Organization,
    Route,
    RouteOperation,
)


DEMO_FACTORY_FALLBACK = [
    ('DEMO-01', 'Unidade de demonstração 01'),
    ('DEMO-02', 'Unidade Industrial 02'),
    ('DEMO-03', 'Unidade Industrial 03'),
    ('DEMO-04', 'Unidade Industrial 04'),
    ('DEMO-05', 'Unidade Industrial 05'),
    ('DEMO-06', 'Unidade Industrial 06'),
    ('DEMO-07', 'Unidade Industrial 07'),
    ('DEMO-08', 'Unidade Industrial 08'),
    ('DEMO-09', 'Unidade Industrial 09'),
    ('DEMO-10', 'Unidade Industrial 10'),
]

MEASURERS = [
    'Operador de exemplo 01',
    'Operador de exemplo 02',
    'Operador de exemplo 03',
    'Operador de exemplo 04',
    'Operador de exemplo 05',
]

DEMO_OPERATION_BLUEPRINTS = [
    ('0010', 'Preparar posto e recursos', 'GM-DEMO-PREP', Decimal('60'), Decimal('180'), Decimal('120')),
    ('0020', 'Executar processo de fabricação', 'GM-DEMO-PROC', Decimal('30'), Decimal('420'), Decimal('360')),
    ('0030', 'Inspecionar e liberar o item', 'GM-DEMO-INSP', Decimal('15'), Decimal('150'), Decimal('90')),
]


def ensure_demo_routes(route_count):
    """Cria roteiros sintéticos independentes da planilha de produção."""
    for index in range(1, route_count + 1):
        route, _ = Route.objects.get_or_create(
            source_key=f'DEMO-ROUTE-{index:03d}',
            defaults={
                'totvs_route': f'TOTVS-DEMO-{index:03d}',
                'sap_group': f'DEMO{index:04d}',
                'sap_counter': '1',
                'description': f'Roteiro industrial de demonstração {index:03d}',
                'active': True,
            },
        )
        for code, description, machine_group, preparation, labor, machine in DEMO_OPERATION_BLUEPRINTS:
            RouteOperation.objects.get_or_create(
                route=route,
                operation_code=code,
                description=description,
                machine_group=machine_group,
                defaults={
                    'preparation_seconds': preparation,
                    'labor_seconds': labor + Decimal(index % 9) * Decimal('15'),
                    'machine_seconds': machine + Decimal(index % 7) * Decimal('12'),
                    'source_unit': 'MM',
                    'raw_preparation': preparation / Decimal('60'),
                    'raw_labor': (labor + Decimal(index % 9) * Decimal('15')) / Decimal('60'),
                    'raw_machine': (machine + Decimal(index % 7) * Decimal('12')) / Decimal('60'),
                    'active': True,
                },
            )


class Command(BaseCommand):
    help = 'Gera materiais e aferições de demonstração, de forma idempotente.'

    def add_arguments(self, parser):
        parser.add_argument('--materials', type=int, default=50)
        parser.add_argument('--measurements-per-item', type=int, default=10)
        parser.add_argument('--user', default='demo-admin')

    @transaction.atomic
    def handle(self, *args, **options):
        if settings.APP_PROFILE != 'TEST':
            raise CommandError('A massa de demonstração é permitida somente no ambiente TESTE.')
        material_count = max(1, min(options['materials'], 500))
        measurements_per_item = max(1, min(options['measurements_per_item'], 100))

        try:
            user = get_user_model().objects.get(username=options['user'])
        except get_user_model().DoesNotExist as exc:
            raise CommandError(
                f'Usuário {options["user"]!r} não encontrado. Execute bootstrap_system primeiro.'
            ) from exc

        organization, _ = Organization.objects.get_or_create(
            code='EMPRESA',
            defaults={'name': 'Empresa', 'active': True},
        )
        factories = []
        for code, name in DEMO_FACTORY_FALLBACK:
            factory, _ = Factory.objects.update_or_create(
                organization=organization,
                code=code[:30],
                defaults={'name': name[:160], 'active': True},
            )
            factories.append(factory)

        ensure_demo_routes(max(material_count, 50))
        routes = list(
            Route.objects
            .filter(active=True, source_key__startswith='DEMO-ROUTE-')
            .prefetch_related(Prefetch(
                'operations',
                queryset=RouteOperation.objects.filter(active=True).order_by('operation_code', 'id'),
            ))
            .order_by('id')[:max(material_count, 50)]
        )
        if not routes:
            raise CommandError('Não foi possível criar os roteiros genéricos de demonstração.')

        materials = []
        for index in range(1, material_count + 1):
            if index <= max(1, material_count // 5):
                item_type = 'PRODUCT'
                parent = None
            elif index <= max(2, material_count * 3 // 5):
                item_type = 'ASSEMBLY'
                product_count = max(1, material_count // 5)
                parent = materials[(index - product_count - 1) % product_count]
            else:
                item_type = 'PART'
                assembly_start = max(1, material_count // 5)
                assembly_count = max(1, material_count * 2 // 5)
                parent = materials[assembly_start + (index - 1) % assembly_count]

            item, _ = CatalogItem.objects.update_or_create(
                code=f'MAT-DEMO-{index:03d}',
                defaults={
                    'description': f'Material industrial de demonstração {index:03d}',
                    'item_type': item_type,
                    'parent': parent,
                    'active': True,
                    'notes': 'Massa controlada para validação funcional em ambiente de teste isolado.',
                    'created_by': user,
                },
            )
            route = routes[(index - 1) % len(routes)]
            ItemRouteLink.objects.filter(item=item, is_primary=True).exclude(route=route).update(is_primary=False)
            ItemRouteLink.objects.update_or_create(
                item=item,
                route=route,
                defaults={'is_primary': True, 'notes': 'Referência automática da massa de demonstração.'},
            )
            materials.append(item)
            item.factories.set(factories)
            route.factories.add(*factories)

        created_measurements = 0
        created_steps = 0
        created_substeps = 0
        now = timezone.now().replace(microsecond=0)
        variation_pattern = [
            Decimal('-0.18'), Decimal('-0.10'), Decimal('-0.04'), Decimal('0.02'), Decimal('0.06'),
            Decimal('0.11'), Decimal('0.16'), Decimal('0.21'), Decimal('0.27'), Decimal('0.32'),
        ]

        for item_index, item in enumerate(materials, start=1):
            link = item.route_links.select_related('route').filter(is_primary=True).first()
            route = link.route
            operations = list(route.operations.all()[:3])
            if not operations:
                continue
            reference = route_totals(route)['labor_seconds'] or Decimal('60')
            weights = [operation.labor_seconds or Decimal('1') for operation in operations]
            weight_total = sum(weights, Decimal('0')) or Decimal(len(weights))

            for sample_index in range(1, measurements_per_item + 1):
                number = f'DEMO-{item_index:03d}-{sample_index:02d}'
                expected_factory = factories[(item_index + sample_index - 2) % len(factories)]
                existing_measurement = FieldMeasurement.all_objects.filter(number=number).first()
                if existing_measurement:
                    if not existing_measurement.deleted_at and existing_measurement.factory_id != expected_factory.pk:
                        existing_measurement.factory = expected_factory
                        existing_measurement.save(update_fields=['factory', 'updated_at'])
                    continue
                variation = variation_pattern[(item_index + sample_index - 2) % len(variation_pattern)]
                factor = Decimal('1') + variation
                quantity = Decimal(str(1 + (sample_index % 4)))
                people = Decimal(str(1 + ((item_index + sample_index) % 3)))
                measured_at = now - timedelta(
                    days=(item_index * 3 + sample_index * 7) % 180,
                    hours=(item_index + sample_index) % 9,
                    minutes=(item_index * sample_index) % 60,
                )
                validated = sample_index % 3 == 0
                measurement = FieldMeasurement.objects.create(
                    number=number,
                    measurement_date=measured_at,
                    measurer_name=MEASURERS[(item_index + sample_index) % len(MEASURERS)],
                    item=item,
                    factory=expected_factory,
                    comparison_route=route,
                    total_quantity=quantity,
                    status='VALIDATED' if validated else 'CONCLUDED',
                    notes='Aferição simulada com variação controlada para validação do painel gerencial.',
                    created_by=user,
                    validated_by=user if validated else None,
                    validated_at=measured_at + timedelta(hours=2) if validated else None,
                )
                created_measurements += 1

                for operation_index, (operation, weight) in enumerate(zip(operations, weights), start=1):
                    target_labor_per_unit = reference * factor * weight / weight_total
                    elapsed_seconds = (target_labor_per_unit * quantity / people).quantize(Decimal('0.001'))
                    step = MeasurementStep.objects.create(
                        measurement=measurement,
                        sequence=operation_index * 10,
                        operation_code=operation.operation_code,
                        process_stage=f'Operação {operation.operation_code}',
                        standard_description=operation.description,
                        factory_description=f'Execução controlada na {measurement.factory.name}',
                        quantity=quantity,
                        people_count=people,
                        elapsed_seconds=elapsed_seconds,
                        machine_seconds=(operation.machine_seconds * factor).quantize(Decimal('0.001')),
                        notes='Macroetapa originada automaticamente do roteiro principal do material.',
                    )
                    created_steps += 1
                    MeasurementSubstep.objects.bulk_create([
                        MeasurementSubstep(
                            step=step,
                            sequence=10,
                            description=f'Preparar recursos para {operation.description.lower()}',
                            elapsed_seconds=(elapsed_seconds * Decimal('0.35')).quantize(Decimal('0.001')),
                            notes='Preparação simulada.',
                        ),
                        MeasurementSubstep(
                            step=step,
                            sequence=20,
                            description=f'Executar e conferir {operation.description.lower()}',
                            elapsed_seconds=(elapsed_seconds * Decimal('0.65')).quantize(Decimal('0.001')),
                            notes='Execução e conferência simuladas.',
                        ),
                    ])
                    created_substeps += 2

                if validated:
                    deviation = (variation * Decimal('100')).quantize(Decimal('0.001'))
                    result = classify_deviation(deviation)
                    MeasurementValidation.objects.create(
                        measurement=measurement,
                        analyzed_route=route,
                        result=result,
                        reference_seconds=reference,
                        deviation_percent=deviation,
                        diagnosis='Aferição simulada comparada à referência principal do material.',
                        technical_notes='Registro de demonstração para validação do fluxo de decisão.',
                        validated_by=user,
                        validated_at=measurement.validated_at,
                    )

        self.stdout.write(self.style.SUCCESS(
            f'Massa validada: {len(routes)} roteiros genéricos, {len(materials)} materiais, '
            f'{created_measurements} novas aferições, '
            f'{created_steps} macroetapas e {created_substeps} microetapas.'
        ))
