from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


def import_upload_path(instance, filename):
    return f'imports/{settings.APP_PROFILE.lower()}/{timezone.localdate():%Y/%m}/{filename}'


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Organization(TimeStampedModel):
    name = models.CharField('Nome', max_length=160)
    code = models.CharField('Código', max_length=30, unique=True)
    active = models.BooleanField('Ativa', default=True)

    class Meta:
        verbose_name = 'Organização'
        verbose_name_plural = 'Organizações'

    def __str__(self):
        return f'{self.code} - {self.name}'


class Factory(TimeStampedModel):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        related_name='factories',
        verbose_name='Organização',
    )
    code = models.CharField('Código', max_length=30)
    name = models.CharField('Nome', max_length=160)
    active = models.BooleanField('Ativa', default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['organization', 'code'], name='uq_factory_org_code')]
        ordering = ['code', 'name']
        verbose_name = 'Fábrica'
        verbose_name_plural = 'Fábricas'

    def __str__(self):
        return f'{self.code} - {self.name}'


class ImportBatch(TimeStampedModel):
    STATUS_CHOICES = [
        ('PREVIEW', 'Pendências encontradas'),
        ('PROCESSING', 'Processando'),
        ('COMPLETED', 'Concluída'),
        ('FAILED', 'Falhou'),
        ('CANCELLED', 'Cancelada'),
    ]

    original_name = models.CharField('Arquivo original', max_length=255)
    source_file = models.FileField('Arquivo', upload_to=import_upload_path)
    sha256 = models.CharField('SHA-256', max_length=64, db_index=True)
    status = models.CharField('Status', max_length=20, choices=STATUS_CHOICES, default='PREVIEW', db_index=True)
    total_rows = models.PositiveIntegerField('Linhas encontradas', default=0)
    valid_rows = models.PositiveIntegerField('Linhas válidas', default=0)
    error_rows = models.PositiveIntegerField('Linhas com erro', default=0)
    routes_created = models.PositiveIntegerField('Roteiros criados', default=0)
    routes_updated = models.PositiveIntegerField('Roteiros atualizados', default=0)
    operations_created = models.PositiveIntegerField('Operações criadas', default=0)
    operations_updated = models.PositiveIntegerField('Operações atualizadas', default=0)
    routes_ignored = models.PositiveIntegerField('Roteiros ignorados', default=0)
    operations_ignored = models.PositiveIntegerField('Operações ignoradas', default=0)
    factories_created = models.PositiveIntegerField('Fábricas criadas', default=0)
    factories_updated = models.PositiveIntegerField('Fábricas atualizadas', default=0)
    summary = models.JSONField('Resumo da análise', default=dict, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='route_imports')
    completed_at = models.DateTimeField('Concluída em', null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Importação de roteiros'
        verbose_name_plural = 'Importações de roteiros'

    def __str__(self):
        return f'Importação #{self.pk or "-"} - {self.display_name}'

    @property
    def display_name(self):
        suffix = self.original_name.rsplit('.', 1)[-1].lower() if '.' in self.original_name else ''
        return f'Roteiros SAP.{suffix}' if suffix else 'Roteiros SAP'


class Route(TimeStampedModel):
    factories = models.ManyToManyField(Factory, related_name='routes', blank=True, verbose_name='Fábricas do roteiro')
    source_key = models.CharField('Chave de origem', max_length=240, unique=True, db_index=True)
    # Campo TOTVS de suporte. Participa da importação, identidade histórica
    # e pesquisas internas; a interface o exibe somente para comparação.
    totvs_route = models.CharField(
        'Identificador TOTVS interno',
        max_length=80,
        db_column='ROTEIRO TOTVS',
        db_index=True,
        editable=False,
    )
    sap_group = models.CharField('Grupo do roteiro SAP', max_length=80, db_index=True)
    sap_counter = models.CharField('Numerador do roteiro SAP', max_length=40, db_index=True)
    description = models.CharField('Descrição do roteiro', max_length=255, db_index=True)
    active = models.BooleanField('Ativo', default=True)
    latest_batch = models.ForeignKey(ImportBatch, on_delete=models.PROTECT, related_name='current_routes', null=True, blank=True)

    class Meta:
        ordering = ['description', 'sap_group', 'sap_counter', 'totvs_route']
        indexes = [
            models.Index(fields=['sap_group', 'sap_counter']),
            models.Index(fields=['totvs_route']),
        ]
        verbose_name = 'Roteiro'
        verbose_name_plural = 'Roteiros'

    def __str__(self):
        sap = f'{self.sap_group}/{self.sap_counter}' if self.sap_group.upper() != 'N/A' else 'SAP N/A'
        return f'{self.description} - {sap}'

    @property
    def has_sap(self):
        return self.sap_group.strip().upper() not in {'', 'N/A', 'NA', 'N/D'}

    @property
    def sap_identifier(self):
        if not self.has_sap:
            return 'Sem identificação SAP'
        return f'{self.sap_group}/{self.sap_counter}'


class RouteVersion(TimeStampedModel):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='versions')
    batch = models.ForeignKey(ImportBatch, on_delete=models.PROTECT, related_name='route_versions')
    description = models.CharField('Descrição do roteiro', max_length=255)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['route', 'batch'], name='uq_route_version_batch')]
        ordering = ['-batch__created_at', '-id']
        verbose_name = 'Versão do roteiro'
        verbose_name_plural = 'Versões dos roteiros'


class RouteOperation(TimeStampedModel):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='operations')
    operation_code = models.CharField('Operação', max_length=40, db_index=True)
    description = models.CharField('Descrição da operação', max_length=255, db_index=True)
    machine_group = models.CharField('Grupo de máquina', max_length=80, blank=True, db_index=True)
    preparation_seconds = models.DecimalField('Tempo de preparação (s)', max_digits=16, decimal_places=3, default=0)
    labor_seconds = models.DecimalField('Tempo homem (s)', max_digits=16, decimal_places=3, default=0)
    machine_seconds = models.DecimalField('Tempo máquina (s)', max_digits=16, decimal_places=3, default=0)
    source_unit = models.CharField('Unidade original', max_length=8, default='MM')
    raw_preparation = models.DecimalField('Preparação original', max_digits=16, decimal_places=6, default=0)
    raw_labor = models.DecimalField('Tempo homem original', max_digits=16, decimal_places=6, default=0)
    raw_machine = models.DecimalField('Tempo máquina original', max_digits=16, decimal_places=6, default=0)
    latest_batch = models.ForeignKey(ImportBatch, on_delete=models.PROTECT, related_name='current_operations', null=True, blank=True)
    active = models.BooleanField('Ativa', default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['route', 'operation_code', 'description', 'machine_group'],
                name='uq_route_operation_natural',
            )
        ]
        ordering = ['route_id', 'operation_code', 'id']
        indexes = [
            models.Index(fields=['route', 'operation_code']),
            models.Index(fields=['machine_group']),
        ]
        verbose_name = 'Operação do roteiro'
        verbose_name_plural = 'Operações dos roteiros'

    def __str__(self):
        return f'{self.route.description} / {self.operation_code} - {self.description}'


class RouteOperationVersion(TimeStampedModel):
    operation = models.ForeignKey(RouteOperation, on_delete=models.CASCADE, related_name='versions')
    batch = models.ForeignKey(ImportBatch, on_delete=models.PROTECT, related_name='operation_versions')
    preparation_seconds = models.DecimalField(max_digits=16, decimal_places=3, default=0)
    labor_seconds = models.DecimalField(max_digits=16, decimal_places=3, default=0)
    machine_seconds = models.DecimalField(max_digits=16, decimal_places=3, default=0)
    source_unit = models.CharField(max_length=8, default='MM')
    raw_preparation = models.DecimalField(max_digits=16, decimal_places=6, default=0)
    raw_labor = models.DecimalField(max_digits=16, decimal_places=6, default=0)
    raw_machine = models.DecimalField(max_digits=16, decimal_places=6, default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['operation', 'batch'], name='uq_operation_version_batch')]
        ordering = ['-batch__created_at', '-id']
        verbose_name = 'Versão da operação'
        verbose_name_plural = 'Versões das operações'


class CatalogItem(TimeStampedModel):
    factories = models.ManyToManyField(Factory, related_name='catalog_items', blank=True, verbose_name='Fábricas do item')
    TYPE_CHOICES = [
        ('PRODUCT', 'Produto'),
        ('ASSEMBLY', 'Conjunto'),
        ('PART', 'Peça'),
    ]

    code = models.CharField('Código', max_length=80, unique=True, db_index=True)
    description = models.CharField('Descrição', max_length=255, db_index=True)
    item_type = models.CharField('Tipo', max_length=20, choices=TYPE_CHOICES)
    parent = models.ForeignKey('self', on_delete=models.PROTECT, related_name='children', null=True, blank=True)
    active = models.BooleanField('Ativo', default=True)
    notes = models.TextField('Observações', blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='catalog_items_created')
    routes = models.ManyToManyField(Route, through='ItemRouteLink', related_name='catalog_items', blank=True)

    class Meta:
        ordering = ['code']
        verbose_name = 'Item do catálogo'
        verbose_name_plural = 'Itens do catálogo'

    def __str__(self):
        return f'{self.code} - {self.description}'

    def clean(self):
        super().clean()
        if not self.parent_id:
            return
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({'parent': 'Um item não pode ser pai de si mesmo.'})
        current = self.parent
        visited = set()
        while current is not None:
            if current.pk in visited:
                break
            visited.add(current.pk)
            if self.pk and current.pk == self.pk:
                raise ValidationError({'parent': 'A hierarquia criaria um ciclo entre produto, conjunto e peça.'})
            current = current.parent


class ItemRouteLink(TimeStampedModel):
    item = models.ForeignKey(CatalogItem, on_delete=models.CASCADE, related_name='route_links')
    route = models.ForeignKey(Route, on_delete=models.PROTECT, related_name='item_links')
    is_primary = models.BooleanField('Roteiro principal para análise', default=False)
    notes = models.CharField('Observações', max_length=255, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['item', 'route'], name='uq_item_route'),
            models.UniqueConstraint(fields=['item'], condition=models.Q(is_primary=True), name='uq_item_primary_route'),
        ]
        ordering = ['-is_primary', 'route__description']
        verbose_name = 'Vínculo item/roteiro'
        verbose_name_plural = 'Vínculos item/roteiro'


class ActiveMeasurementManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class FieldMeasurement(TimeStampedModel):
    STATUS_CHOICES = [
        ('DRAFT', 'Rascunho'),
        ('CONCLUDED', 'Concluída'),
        ('UNDER_REVIEW', 'Em análise'),
        ('VALIDATED', 'Validada'),
    ]

    number = models.CharField('Número', max_length=30, unique=True, db_index=True)
    measurement_date = models.DateTimeField('Data e hora da aferição', default=timezone.now, db_index=True)
    measurer_name = models.CharField(
        'Aferidor (nome do responsável)',
        max_length=160,
        default='Não informado',
        db_index=True,
    )
    item = models.ForeignKey(CatalogItem, on_delete=models.PROTECT, related_name='measurements')
    factory = models.ForeignKey(Factory, on_delete=models.PROTECT, related_name='measurements')
    comparison_route = models.ForeignKey(
        Route,
        on_delete=models.PROTECT,
        related_name='measurements_selected_for_comparison',
        null=True,
        blank=True,
        verbose_name='Roteiro selecionado para comparação',
    )
    total_quantity = models.DecimalField('Quantidade aferida', max_digits=14, decimal_places=3, default=1, validators=[MinValueValidator(Decimal('0.001'))])
    status = models.CharField('Status', max_length=20, choices=STATUS_CHOICES, default='DRAFT', db_index=True)
    notes = models.TextField('Observações gerais', blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='measurements_created')
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='measurements_validated', null=True, blank=True)
    validated_at = models.DateTimeField('Validada em', null=True, blank=True)

    deleted_at = models.DateTimeField('Excluída em', null=True, blank=True, db_index=True)
    deleted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='measurements_deleted', null=True, blank=True, verbose_name='Excluída por')
    deletion_reason = models.TextField('Motivo da exclusão', blank=True)
    objects = ActiveMeasurementManager()
    all_objects = models.Manager()

    class Meta:
        base_manager_name = 'all_objects'
        default_manager_name = 'objects'
        ordering = ['-measurement_date', '-id']
        indexes = [
            models.Index(fields=['item', 'factory', 'measurement_date']),
            models.Index(fields=['factory', 'status']),
        ]
        verbose_name = 'Aferição de campo'
        verbose_name_plural = 'Aferições de campo'

    def __str__(self):
        return f'{self.number} - {self.item} / {self.factory}'

    @property
    def total_labor_per_unit_seconds(self):
        values = [step.labor_per_unit_seconds for step in self.steps.all()]
        return sum(values, Decimal('0'))

    @property
    def total_elapsed_per_unit_seconds(self):
        values = [step.elapsed_per_unit_seconds for step in self.steps.all()]
        return sum(values, Decimal('0'))


class MeasurementStep(TimeStampedModel):
    measurement = models.ForeignKey(FieldMeasurement, on_delete=models.CASCADE, related_name='steps')
    sequence = models.PositiveIntegerField('Sequência')
    operation_code = models.CharField('Operação de referência', max_length=40, blank=True, db_index=True)
    process_stage = models.CharField('Etapa do processo', max_length=160)
    standard_description = models.CharField('Descrição padrão', max_length=255)
    factory_description = models.CharField('Descrição na fábrica', max_length=255, blank=True)
    quantity = models.DecimalField('Quantidade executada', max_digits=14, decimal_places=3, default=1, validators=[MinValueValidator(Decimal('0.001'))])
    people_count = models.DecimalField('Pessoas', max_digits=8, decimal_places=2, default=1, validators=[MinValueValidator(Decimal('0.01'))])
    elapsed_seconds = models.DecimalField('Tempo medido (s)', max_digits=16, decimal_places=3, validators=[MinValueValidator(Decimal('0'))])
    machine_seconds = models.DecimalField('Tempo máquina aferido (s)', max_digits=16, decimal_places=3, null=True, blank=True, validators=[MinValueValidator(Decimal('0'))])
    notes = models.TextField('Observações', blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['measurement', 'sequence'], name='uq_measurement_step_sequence')]
        ordering = ['measurement_id', 'sequence']
        verbose_name = 'Etapa da aferição'
        verbose_name_plural = 'Etapas das aferições'

    def __str__(self):
        return f'{self.measurement.number} / {self.sequence} - {self.standard_description}'

    @property
    def labor_total_seconds(self):
        return self.elapsed_seconds * self.people_count

    @property
    def labor_per_unit_seconds(self):
        if not self.quantity:
            return Decimal('0')
        return self.labor_total_seconds / self.quantity

    @property
    def elapsed_per_unit_seconds(self):
        if not self.quantity:
            return Decimal('0')
        return self.elapsed_seconds / self.quantity


class MeasurementSubstep(TimeStampedModel):
    step = models.ForeignKey(MeasurementStep, on_delete=models.CASCADE, related_name='substeps')
    sequence = models.PositiveIntegerField('Sequência')
    description = models.CharField('Microetapa / suboperação', max_length=255)
    elapsed_seconds = models.DecimalField(
        'Tempo medido (s)',
        max_digits=16,
        decimal_places=3,
        validators=[MinValueValidator(Decimal('0'))],
    )
    notes = models.CharField('Observações', max_length=255, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['step', 'sequence'],
                name='uq_measurement_substep_sequence',
            )
        ]
        ordering = ['step_id', 'sequence', 'id']
        verbose_name = 'Microetapa da aferição'
        verbose_name_plural = 'Microetapas das aferições'

    def __str__(self):
        return f'{self.step.measurement.number} / {self.step.sequence}.{self.sequence} - {self.description}'


class MeasurementValidation(TimeStampedModel):
    RESULT_CHOICES = [
        ('ADEQUATE', 'Adequado'),
        ('ATTENTION', 'Atenção'),
        ('DIVERGENT', 'Divergente'),
        ('CRITICAL', 'Crítico'),
        ('ROUTE_REVIEW', 'Revisão do roteiro sugerida'),
    ]

    measurement = models.ForeignKey(FieldMeasurement, on_delete=models.CASCADE, related_name='validations')
    analyzed_route = models.ForeignKey(
        Route,
        on_delete=models.PROTECT,
        related_name='measurement_validations',
        null=True,
        blank=True,
        verbose_name='Roteiro analisado',
    )
    result = models.CharField('Resultado', max_length=20, choices=RESULT_CHOICES)
    reference_seconds = models.DecimalField('Referência técnica (s)', max_digits=16, decimal_places=3, null=True, blank=True)
    deviation_percent = models.DecimalField('Desvio (%)', max_digits=10, decimal_places=3, null=True, blank=True)
    diagnosis = models.TextField('Diagnóstico')
    technical_notes = models.TextField('Parecer da Engenharia', blank=True)
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='measurement_validations')
    validated_at = models.DateTimeField('Validada em', default=timezone.now)

    class Meta:
        ordering = ['-validated_at', '-id']
        verbose_name = 'Validação da aferição'
        verbose_name_plural = 'Validações das aferições'


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('CREATE', 'Criação'),
        ('UPDATE', 'Alteração'),
        ('IMPORT_PREVIEW', 'Pré-análise de importação'),
        ('IMPORT', 'Importação'),
        ('CONCLUDE', 'Conclusão'),
        ('VALIDATE', 'Validação'),
        ('DELETE_LOGICAL', 'Exclusão lógica'),
        ('DELETE', 'Exclusão'),
    ]

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='gestao_tempos_audit_logs')
    action = models.CharField(max_length=30, choices=ACTION_CHOICES, db_index=True)
    entity = models.CharField(max_length=80, db_index=True)
    entity_id = models.CharField(max_length=80, db_index=True)
    detail = models.CharField(max_length=255, blank=True)
    before = models.JSONField(default=dict, blank=True)
    after = models.JSONField(default=dict, blank=True)
    reason = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['entity', 'entity_id', 'created_at'])]
        verbose_name = 'Registro de auditoria'
        verbose_name_plural = 'Registros de auditoria'

    def __str__(self):
        return f'{self.created_at:%d/%m/%Y %H:%M} - {self.get_action_display()} - {self.entity}'


class UserFactoryAccess(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='factory_access')
    factory = models.ForeignKey(Factory, on_delete=models.PROTECT, null=True, blank=True, related_name='user_accesses', verbose_name='Fábrica de origem')
    can_view_all = models.BooleanField('Consultar todas as fábricas', default=False)
    can_edit_all = models.BooleanField('Modificar todas as fábricas', default=False)
    can_validate = models.BooleanField('Validar aferições nas fábricas autorizadas', default=False)

    class Meta:
        verbose_name = 'Acesso por fábrica'
        verbose_name_plural = 'Acessos por fábrica'

    def __str__(self):
        return f'{self.user.username} — {self.factory.code if self.factory_id else "todas / sem fábrica"}'

    def clean(self):
        super().clean()
        if self.can_edit_all and not self.can_view_all:
            raise ValidationError({'can_view_all': 'A edição de todas as fábricas exige consulta de todas.'})
        if not self.factory_id and not (self.can_view_all and self.can_edit_all):
            raise ValidationError({'factory': 'Informe a fábrica de origem para o acesso restrito.'})
