from django.contrib import admin

from .models import (
    AuditLog,
    CatalogItem,
    Factory,
    FieldMeasurement,
    ImportBatch,
    MeasurementStep,
    MeasurementSubstep,
    Organization,
    Route,
    RouteOperation,
    UserFactoryAccess,
)

admin.site.site_header = 'Gestão de Tempos — Administração técnica'
admin.site.site_title = 'Gestão de Tempos'
admin.site.index_title = 'Configurações essenciais'


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'active')
    list_filter = ('active',)
    search_fields = ('code', 'name')


@admin.register(Factory)
class FactoryAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'organization')
    list_filter = ('organization',)
    search_fields = ('code', 'name', 'organization__name')


@admin.register(CatalogItem)
class CatalogItemAdmin(admin.ModelAdmin):
    list_display = ('code', 'description', 'item_type', 'parent', 'active')
    list_filter = ('item_type', 'active')
    search_fields = ('code', 'description')


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('description', 'sap_group', 'sap_counter', 'active', 'latest_batch')
    list_filter = ('active',)
    search_fields = ('description', 'sap_group', 'sap_counter', 'totvs_route')
    fields = ('description', 'sap_group', 'sap_counter', 'active', 'latest_batch', 'factories')
    readonly_fields = ('description', 'sap_group', 'sap_counter', 'active', 'latest_batch')
    filter_horizontal = ('factories',)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RouteOperation)
class RouteOperationAdmin(admin.ModelAdmin):
    list_display = ('route', 'operation_code', 'description', 'machine_group', 'source_unit', 'active')
    list_filter = ('active', 'source_unit')
    search_fields = (
        'route__description',
        'route__sap_group',
        'route__totvs_route',
        'operation_code',
        'description',
        'machine_group',
    )
    readonly_fields = (
        'route',
        'operation_code',
        'description',
        'machine_group',
        'preparation_seconds',
        'labor_seconds',
        'machine_seconds',
        'source_unit',
        'raw_preparation',
        'raw_labor',
        'raw_machine',
        'latest_batch',
        'active',
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class MeasurementStepInline(admin.TabularInline):
    model = MeasurementStep
    extra = 0
    can_delete = False
    readonly_fields = (
        'sequence',
        'operation_code',
        'process_stage',
        'standard_description',
        'factory_description',
        'quantity',
        'people_count',
        'elapsed_seconds',
        'machine_seconds',
        'notes',
    )

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(FieldMeasurement)
class FieldMeasurementAdmin(admin.ModelAdmin):
    list_display = (
        'number', 'measurement_date', 'measurer_name', 'item', 'factory',
        'comparison_route', 'status', 'created_by', 'deleted_at',
    )
    list_filter = ('status', 'factory', 'deleted_at')
    search_fields = ('number', 'item__code', 'item__description', 'factory__name')
    readonly_fields = (
        'number',
        'measurement_date',
        'measurer_name',
        'item',
        'factory',
        'comparison_route',
        'total_quantity',
        'status',
        'notes',
        'created_by',
        'validated_by',
        'validated_at',
        'deleted_at', 'deleted_by', 'deletion_reason',
    )
    inlines = [MeasurementStepInline]

    def get_queryset(self, request):
        return self.model.all_objects.select_related('item', 'factory', 'created_by')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MeasurementSubstep)
class MeasurementSubstepAdmin(admin.ModelAdmin):
    list_display = ('step', 'sequence', 'description', 'elapsed_seconds')
    search_fields = ('step__measurement__number', 'description')
    readonly_fields = ('step', 'sequence', 'description', 'elapsed_seconds', 'notes')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):
    list_display = ('id', 'display_name_admin', 'status', 'valid_rows', 'created_by', 'created_at')
    list_filter = ('status',)
    search_fields = ('original_name', 'created_by__username', 'sha256')
    readonly_fields = (
        'display_name_admin',
        'sha256',
        'status',
        'total_rows',
        'valid_rows',
        'error_rows',
        'routes_created',
        'routes_updated',
        'routes_ignored',
        'operations_created',
        'operations_updated',
        'operations_ignored',
        'factories_created',
        'factories_updated',
        'summary',
        'created_by',
        'completed_at',
        'created_at',
        'updated_at',
    )

    @admin.display(description='Arquivo')
    def display_name_admin(self, obj):
        return obj.display_name

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'action', 'entity', 'entity_id', 'detail')
    list_filter = ('action', 'entity')
    search_fields = ('user__username', 'entity', 'entity_id', 'detail', 'reason')
    readonly_fields = (
        'created_at',
        'user',
        'action',
        'entity',
        'entity_id',
        'detail',
        'before',
        'after',
        'reason',
        'ip_address',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UserFactoryAccess)
class UserFactoryAccessAdmin(admin.ModelAdmin):
    list_display = ('user', 'factory', 'can_view_all', 'can_edit_all', 'can_validate')
    list_filter = ('factory', 'can_view_all', 'can_edit_all')
    search_fields = ('user__username', 'factory__code', 'factory__name')
