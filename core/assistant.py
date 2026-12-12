"""Local, source-grounded retrieval. No external service, generated SQL or hidden write actions.

The versioned corpus is the adapter boundary for future semantic retrieval/generation.
Live records are always retrieved afresh from the same authorization querysets as the UI.
"""
import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

from django.db.models import Count, Q
from django.urls import reverse

from .access import (can_clear_audit, policy, view_factories, visible_audits, visible_imports,
                     visible_items, visible_measurements, visible_operations, visible_routes)
from .reviews import review_summary

STOP = set('a o as os de da do das dos e em um uma uns umas no na nos nas para por com que qual quais como onde eu meu minha meus minhas voce voces quero preciso pode posso favor porfavor sistema referente coisa sobre esta este isto esse essa ser fazer ter me mostre mostrar encontrar pesquisar buscar tenho tem consigo nao ao se isso os'.split())
ALIASES = {'deletar':'excluir','apagar':'excluir','remover':'excluir','delecao':'excluir',
           'exclusao':'excluir','excluidas':'excluir','excluida':'excluir',
           'medicao':'afericao','medicoes':'afericao','afericoes':'afericao',
           'fabricas':'fabrica','unidades':'unidade','permissoes':'permissao',
           'roteiros':'roteiro','materiais':'material','pecas':'peca',
           'revisoes':'revisao','usuarios':'usuario','criar':'cadastrar',
           'criacao':'cadastrar','quantas':'quantidade','quantos':'quantidade',
           'total':'quantidade','contagem':'contador','travou':'contador','trocar':'alterar'}


def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.casefold()) if not unicodedata.combining(c))


def tokens(value):
    return [ALIASES.get(w, w) for w in re.findall(r'[\w-]+', normalized(value)) if w not in STOP and len(w) > 1]


@lru_cache(maxsize=1)
def corpus():
    return json.loads((Path(__file__).parent / 'knowledge/system.json').read_text(encoding='utf-8'))


def topic_url(doc):
    url = reverse(doc['page'])
    return url + ('?' + urlencode(doc['query']) if doc['query'] else '')


def retrieve_topics(request, query):
    docs = [d for d in corpus()['documents'] if not d['global_only'] or policy(request).can_edit_all]
    if not policy(request).can_edit_all:
        docs = [d for d in docs if d['page'] != 'measurement_create' or policy(request).factory_id]
    docs = [d for d in docs if not d.get('primary_only') or can_clear_audit(request.user)]
    indexed = [(d, tokens(d['title'] + ' ' + d['terms'] + ' ' + d['text'])) for d in docs]
    terms = set(tokens(query))
    average = sum(len(words) for _, words in indexed) / max(len(indexed), 1)
    ranked = []
    for doc, words in indexed:
        score = 0
        title_terms = set(tokens(doc['title']))
        for term in terms:
            tf = words.count(term)
            if not tf:
                continue
            df = sum(term in other for _, other in indexed)
            idf = math.log(1 + (len(indexed) - df + .5) / (df + .5))
            score += idf * tf * 2.2 / (tf + 1.2 * (.25 + .75 * len(words) / average))
            if term in title_terms:
                score += idf
        if score:
            ranked.append((score, doc))
    ranked.sort(key=lambda row: (-row[0], row[1]['id']))
    return [doc for _, doc in ranked[:3]]


def live_results(request, query):
    # Bound both query length and result size; use parameters through the ORM only.
    raw_terms = [w for w in re.findall(r'[\w-]+', query) if normalized(w) not in STOP and len(w) > 1][:6]
    if len(raw_terms) > 1:
        categories = {'material','afericao','roteiro','operacao','fabrica','item','codigo','numero','registro'}
        specific = [w for w in raw_terms if ALIASES.get(normalized(w), normalized(w)) not in categories]
        raw_terms = specific or raw_terms
    if not raw_terms:
        return []
    definitions = [
        (visible_items(request), ['code','description','notes'], 'Material',
         lambda o: f'{o.code} · {o.description}', lambda o: reverse('item_detail', args=[o.pk])),
        (visible_routes(request), ['description','totvs_route','sap_group','sap_counter'], 'Roteiro',
         lambda o: f'{o.description} · SAP {o.sap_identifier} · TOTVS {o.totvs_route}', lambda o: reverse('route_detail', args=[o.pk])),
        (visible_measurements(request).select_related('item','factory'), ['number','item__code','item__description','notes','measurer_name'], 'Aferição',
         lambda o: f'{o.number} · {o.item.code} · {o.factory.code} · {o.get_status_display()}', lambda o: reverse('measurement_detail', args=[o.pk])),
        (visible_operations(request).select_related('route'), ['operation_code','description','machine_group'], 'Operação',
         lambda o: f'{o.operation_code} · {o.description} · {o.route.description}', lambda o: reverse('route_detail', args=[o.route_id])),
        (view_factories(request), ['code','name'], 'Fábrica', lambda o: f'{o.code} · {o.name}',
         lambda o: reverse('factory_list') + '?' + urlencode({'q':o.code})),
        (visible_audits(request), ['detail','reason'], 'Auditoria', lambda o: f'{o.get_action_display()} · {o.detail}',
         lambda o: reverse('audit_list') + '?' + urlencode({'q':o.entity_id})),
        (visible_imports(request), ['original_name'], 'Importação', lambda o: o.original_name,
         lambda o: reverse('import_preview', args=[o.pk])),
    ]
    results = []
    for queryset, fields, kind, label, url in definitions:
        condition = Q()
        for term in raw_terms:
            term_q = Q()
            for field in fields:
                term_q |= Q(**{field+'__icontains':term})
            condition &= term_q
        for obj in queryset.filter(condition).distinct().order_by('-pk')[:3]:
            results.append({'title': label(obj)[:250], 'url':url(obj), 'kind':kind, 'source':'live'})
    return results[:14]


def answer(request, query):
    docs = retrieve_topics(request, query)
    records = live_results(request, query)
    terms = set(tokens(query))
    text = docs[0]['text'] if docs else (
        'Encontrei registros no recorte atual. Abra um dos resultados abaixo.' if records else
        'Não encontrei evidência suficiente no recorte atual. Tente um código, número de aferição ou uma dúvida mais específica. O filtro de fábricas e seu perfil também limitam os resultados.')
    if 'afericao' in terms and terms & {'quantidade','contador'}:
        counts = visible_measurements(request).aggregate(total=Count('pk'), draft=Count('pk', filter=Q(status='DRAFT')),
            pending=Count('pk', filter=Q(status__in=['CONCLUDED','UNDER_REVIEW'])), validated=Count('pk', filter=Q(status='VALIDATED')))
        text = (f"No recorte atual há {counts['total']} aferição(ões): {counts['draft']} rascunho(s), "
                f"{counts['pending']} pendente(s) de validação e {counts['validated']} validada(s). "
                'O contador do menu representa o total, incluindo todos esses status.')
        docs = [d for d in corpus()['documents'] if d['id']=='overview']
    elif terms & {'quantidade','contador'} and terms & {'cobertura','revisao'}:
        summary = review_summary(request)
        text = (f"No recorte atual: {summary['never']} combinação(ões) de material e fábrica sem aferição concluída, "
                f"{summary['overdue']} revisão(ões) vencida(s), {summary['soon']} próxima(s) e {summary['current']} em dia. "
                f"O contador de Cobertura e revisões é {summary['pending']} (sem aferição + vencidas).")
        docs = [d for d in corpus()['documents'] if d['id']=='coverage']
    sources = [{'id':d['id'], 'title':d['title'], 'text':d['text'], 'url':topic_url(d), 'kind':'Orientação', 'source':'knowledge'} for d in docs]
    return {'answer':text, 'sources':sources, 'results':records,
            'factory_scope':request.factory_scope_key, 'knowledge_version':corpus()['version'],
            'mode':'local_retrieval', 'found':bool(docs or records)}
