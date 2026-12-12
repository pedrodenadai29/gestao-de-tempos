from django import forms
from django.utils import timezone
from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError

from .access import edit_factories, policy_for, view_factories, visible_items

from .models import (
    CatalogItem,
    Factory,
    FieldMeasurement,
    ItemRouteLink,
    MeasurementValidation,
    Organization,
    UserFactoryAccess,
)


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.CheckboxInput, forms.RadioSelect)):
                continue
            current = widget.attrs.get('class', '')
            widget.attrs['class'] = f'{current} form-control'.strip()


class RouteImportForm(forms.Form):
    source_file = forms.FileField(
        label='Planilha de roteiros',
        help_text=(
            'Formatos aceitos: XLSX, XLS e CSV. O layout usa as colunas A a K; '
            'quando disponíveis, M e N identificam o código e o nome da fábrica.'
        ),
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.xlsx,.xls,.csv'}),
    )

    def clean_source_file(self):
        upload = self.cleaned_data['source_file']
        suffix = upload.name.lower().rsplit('.', 1)[-1] if '.' in upload.name else ''
        if suffix not in {'xlsx', 'xls', 'csv'}:
            raise forms.ValidationError('Envie um arquivo .xlsx, .xls ou .csv.')
        if upload.size > 50 * 1024 * 1024:
            raise forms.ValidationError('O arquivo excede o limite de 50 MB.')
        return upload


class FactoryForm(StyledModelForm):
    class Meta:
        model = Factory
        fields = ['code', 'name']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._default_organization = (
            self.instance.organization
            if self.instance and self.instance.pk
            else Organization.objects.filter(active=True).order_by('pk').first()
        )

    def clean(self):
        cleaned = super().clean()
        if self._default_organization is None:
            self.add_error(None, 'Cadastre a organização-base antes de incluir uma fábrica.')
            return cleaned

        code = (cleaned.get('code') or '').strip()
        if code:
            duplicate = Factory.objects.filter(
                organization=self._default_organization,
                code__iexact=code,
            )
            if self.instance and self.instance.pk:
                duplicate = duplicate.exclude(pk=self.instance.pk)
            if duplicate.exists():
                self.add_error('code', 'Já existe uma fábrica com este código.')
        return cleaned

    def save(self, commit=True):
        factory = super().save(commit=False)
        if not factory.organization_id:
            factory.organization = self._default_organization
        if commit:
            factory.save()
            self.save_m2m()
        return factory


class CatalogItemForm(StyledModelForm):
    class Meta:
        model = CatalogItem
        fields = ['code', 'description', 'item_type', 'parent', 'factories', 'active', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        self.actor = kwargs.pop('user', None) or (self.request.user if self.request else None)
        super().__init__(*args, **kwargs)
        self.fields['factories'].required = True
        self.fields['factories'].help_text = 'Unidades em que este item será aferido. A revisão periódica acompanha cada combinação item/fábrica.'
        self.fields['factories'].queryset = edit_factories(self.actor) if self.actor else Factory.objects.filter(active=True)
        self.fields['factories'].widget.attrs['size'] = '5'
        if self.actor and not policy_for(self.actor).can_edit_all:
            self.fields['factories'].disabled = True
            self.initial['factories'] = [policy_for(self.actor).factory_id]
        self.fields['parent'].label = 'Item pai'
        self.fields['parent'].required = False
        self.fields['parent'].help_text = (
            'Opcional. Produtos normalmente não possuem item pai; use-o apenas para conjuntos e peças.'
        )
        parent_queryset = CatalogItem.objects.filter(active=True).order_by('code')
        if self.request:
            parent_queryset = visible_items(self.request).filter(active=True).order_by('code')
        if self.instance and self.instance.pk:
            parent_queryset = parent_queryset.exclude(pk=self.instance.pk)
        self.fields['parent'].queryset = parent_queryset
        self.fields['parent'].widget.attrs['data-searchable-select'] = '1'
        if not self.instance or not self.instance.pk:
            self.fields.pop('active', None)

    def save(self, commit=True):
        item = super().save(commit=False)
        if not item.pk:
            item.active = True
        if commit:
            item.save()
            self.save_m2m()
        return item


    def clean(self):
        data = super().clean()
        factories = data.get('factories')
        if self.instance.pk and factories is not None:
            if FieldMeasurement.all_objects.filter(item=self.instance).exclude(factory__in=factories).exists():
                self.add_error('factories', 'Mantenha as fábricas que já possuem aferições para preservar o histórico e a revisão periódica.')
        return data


class FieldMeasurementForm(StyledModelForm):
    item_id = forms.IntegerField(required=True, widget=forms.HiddenInput())
    comparison_route_id = forms.IntegerField(
        required=True,
        widget=forms.HiddenInput(),
        error_messages={'required': 'Selecione o roteiro que será usado na comparação.'},
    )
    item_label = forms.CharField(
        label='Produto / conjunto / peça',
        widget=forms.TextInput(attrs={
            'placeholder': 'Pesquisar código ou descrição do item...',
            'autocomplete': 'off',
            'data-item-autocomplete': '1',
        }),
    )
    class Meta:
        model = FieldMeasurement
        fields = ['measurement_date', 'measurer_name', 'factory', 'total_quantity', 'notes']
        widgets = {
            'measurement_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M:%S',
                attrs={'type': 'datetime-local', 'step': '1'},
            ),
            'measurer_name': forms.TextInput(attrs={
                'placeholder': 'Nome completo do responsável pela aferição',
                'autocomplete': 'name',
            }),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Condições, lote, método, ocorrências ou contexto da aferição...'}),
        }

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        self.actor = kwargs.pop('user', None) or (self.request.user if self.request else None)
        super().__init__(*args, **kwargs)
        self.fields['measurement_date'].input_formats = ['%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M']
        self.fields['measurement_date'].initial = self.initial.get(
            'measurement_date',
            timezone.localtime(timezone.now()).replace(microsecond=0),
        )
        item_id = self.initial.get('item') or (self.instance.item_id if self.instance and self.instance.pk else None)
        if item_id:
            try:
                items = visible_items(self.request) if self.request else CatalogItem.objects.all()
                item = items.get(pk=item_id)
                self.fields['item_id'].initial = item.pk
                self.fields['item_label'].initial = f'{item.code} · {item.description} ({item.get_item_type_display()})'
            except (CatalogItem.DoesNotExist, ValueError, TypeError):
                pass
        route_id = self.initial.get('comparison_route') or (
            self.instance.comparison_route_id
            if self.instance and self.instance.pk
            else None
        )
        if route_id:
            self.fields['comparison_route_id'].initial = route_id
        factories = edit_factories(self.actor) if self.actor else Factory.objects.filter(active=True)
        if self.request:
            factories = factories.filter(pk__in=view_factories(self.request))
        self.fields['factory'].queryset = factories.select_related('organization').order_by('code')
        self.fields['factory'].widget.attrs['data-searchable-select'] = '1'

    def clean(self):
        cleaned = super().clean()
        item_label = (cleaned.get('item_label') or '').strip()
        item_id = cleaned.get('item_id')
        if item_label and not item_id:
            self.add_error('item_label', 'Selecione um item na lista de resultados.')
        route_id = cleaned.get('comparison_route_id')
        factory = cleaned.get('factory')
        if item_id and self.request and not visible_items(self.request).filter(pk=item_id, active=True).exists():
            self.add_error('item_id', 'O item não está disponível no recorte de fábricas do seu acesso.')
        if item_id and factory and not CatalogItem.objects.filter(pk=item_id, factories=factory).exists():
            self.add_error('factory', 'Este item não está cadastrado para a fábrica selecionada.')
        if item_id and route_id and not ItemRouteLink.objects.filter(
            item_id=item_id,
            route_id=route_id,
            route__active=True,
        ).exists():
            self.add_error(
                'comparison_route_id',
                'Selecione um roteiro associado ao produto, conjunto ou peça informado.',
            )
        return cleaned


class UserAccessForm(StyledModelForm):
    access_scope = forms.ChoiceField(label='Perfil de acesso', choices=[('UNIT', 'Administrador da unidade'), ('ALL', 'Administrador geral')], widget=forms.RadioSelect, initial='UNIT')
    username = forms.CharField(label='Login', max_length=150)
    full_name = forms.CharField(label='Nome', max_length=150, required=False)
    active = forms.BooleanField(label='Usuário ativo', required=False, initial=True)
    new_password = forms.CharField(label='Nova senha', required=False, widget=forms.PasswordInput(render_value=False),
                                   help_text='Deixe em branco para manter a senha atual. Obrigatória para um novo login.')

    class Meta:
        model = UserFactoryAccess
        fields = ['factory']

    def __init__(self, *args, **kwargs):
        self.account = kwargs.pop('account', None)
        self.actor = kwargs.pop('actor', None)
        super().__init__(*args, **kwargs)
        self.fields['factory'].queryset = Factory.objects.filter(active=True).order_by('code')
        self.fields['factory'].label = 'Unidade do funcionário'
        self.fields['factory'].help_text = 'Obrigatória para administrador da unidade. É a única fábrica que ele poderá consultar e modificar.'
        self.initial['access_scope'] = 'ALL' if self.instance.can_edit_all else 'UNIT'
        if self.account:
            self.initial.update(username=self.account.username, full_name=self.account.get_full_name(), active=self.account.is_active)

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        get_user_model()._meta.get_field('username').run_validators(username)
        duplicate = get_user_model().objects.filter(username__iexact=username)
        if self.account:
            duplicate = duplicate.exclude(pk=self.account.pk)
        if duplicate.exists():
            raise forms.ValidationError('Este login já existe.')
        return username

    def clean(self):
        data = super().clean()
        if not self.account and not data.get('new_password'):
            self.add_error('new_password', 'Defina uma senha para o novo login.')
        if data.get('new_password'):
            try:
                password_validation.validate_password(data['new_password'], self.account)
            except ValidationError as exc:
                self.add_error('new_password', exc)
        global_access = data.get('access_scope') == 'ALL'
        # Model validation runs after clean(): set the derived flags before it checks the origin.
        self.instance.can_view_all = global_access
        self.instance.can_edit_all = global_access
        self.instance.can_validate = True
        if not global_access and not data.get('factory'):
            self.add_error('factory', 'Escolha a unidade do funcionário para limitar a consulta e as alterações.')
        if self.account and self.actor and self.account.pk == self.actor.pk:
            if not data.get('active') or not global_access:
                self.add_error(None, 'Mantenha seu próprio acesso total e ativo para evitar bloqueio administrativo.')
        return data


class MeasurementValidationForm(StyledModelForm):
    analyzed_route_id = forms.IntegerField(
        required=True,
        widget=forms.HiddenInput(),
        error_messages={'required': 'Selecione o roteiro usado na análise.'},
    )
    reference_minutes = forms.DecimalField(
        label='Tempo técnico proposto (min/pç)',
        required=False,
        min_value=0,
        decimal_places=0,
        max_digits=16,
        widget=forms.NumberInput(attrs={'step': '1', 'inputmode': 'numeric'}),
        help_text=(
            'Meta de tempo sugerida pela Engenharia após avaliar o roteiro e a aferição real. '
            'Não altera o roteiro automaticamente e permanece registrada no histórico.'
        ),
    )

    class Meta:
        model = MeasurementValidation
        fields = ['result', 'technical_notes']
        widgets = {
            'technical_notes': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Parecer técnico, causa provável, ação recomendada...'}),
        }


class MeasurementDeletionForm(forms.Form):
    reason = forms.CharField(label='Motivo da exclusão', min_length=5, max_length=1000,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3,
            'placeholder': 'Ex.: registro duplicado ou aferição cadastrada incorretamente.'}))
    confirm = forms.BooleanField(label='Confirmo a exclusão desta aferição e sua retirada dos indicadores.')


class AuditClearForm(forms.Form):
    scope_token = forms.CharField(widget=forms.HiddenInput())
    confirmation = forms.CharField(label='Digite LIMPAR AUDITORIA para confirmar',
        widget=forms.TextInput(attrs={'class':'form-control','autocomplete':'off','spellcheck':'false'}))

    def __init__(self, *args, actor, **kwargs):
        self.actor = actor
        super().__init__(*args, **kwargs)

    def clean_confirmation(self):
        value = self.cleaned_data['confirmation'].strip()
        if value != 'LIMPAR AUDITORIA':
            raise forms.ValidationError('Digite exatamente LIMPAR AUDITORIA para confirmar.')
        return value

    def clean_scope_token(self):
        from django.conf import settings
        from django.core import signing
        try:
            data = signing.loads(self.cleaned_data['scope_token'], salt='gestao-tempos:audit-clear', max_age=900)
        except signing.BadSignature:
            raise forms.ValidationError('A confirmação expirou ou é inválida. Volte à auditoria e abra a limpeza novamente.')
        if (not isinstance(data, dict) or data.get('user') != self.actor.pk
            or data.get('profile') != settings.APP_PROFILE
            or data.get('signature') != settings.APP_SIGNATURE
            or type(data.get('through_id')) is not int or data['through_id'] < 0):
            raise forms.ValidationError('Esta confirmação não corresponde ao usuário ou ambiente atual.')
        return data['through_id']
