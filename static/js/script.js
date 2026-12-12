(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const storageNamespace = document.documentElement.dataset.storageNamespace || 'gestao_tempos:isolated';
  const scopedStorageKey = (key) => key.startsWith('gestao_tempos:') ? `${storageNamespace}:${key.slice(14)}` : `${storageNamespace}:${key}`;

  const storage = {
    get(key) {
      try { return window.localStorage.getItem(scopedStorageKey(key)); } catch (error) { return null; }
    },
    set(key, value) {
      try { window.localStorage.setItem(scopedStorageKey(key), value); return true; } catch (error) { return false; }
    },
    remove(key) {
      try { window.localStorage.removeItem(scopedStorageKey(key)); } catch (error) {
        // O fluxo principal continua disponível quando o armazenamento é bloqueado.
      }
    },
  };

  const sessionState = {
    get(key) {
      try { return window.sessionStorage.getItem(scopedStorageKey(key)); } catch (error) { return null; }
    },
    set(key, value) {
      try { window.sessionStorage.setItem(scopedStorageKey(key), value); return true; } catch (error) { return false; }
    },
    remove(key) {
      try { window.sessionStorage.removeItem(scopedStorageKey(key)); } catch (error) {
        // A navegação continua funcional quando o armazenamento da sessão é bloqueado.
      }
    },
  };

  const debounce = (callback, delay = 280) => {
    let timer;
    return (...args) => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => callback(...args), delay);
    };
  };
  const dispatchInput = (control) => control.dispatchEvent(new Event('input', {bubbles: true}));
  const iconMarkup = {
    microphone: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"></rect><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3M9 21h6"></path></svg>',
    chevron: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m7 9.5 5 5 5-5"></path></svg>',
  };
  const setIcon = (element, name) => {
    if (element && iconMarkup[name]) element.innerHTML = iconMarkup[name];
  };

  let resolveDialog = null;
  function closeAppDialog(result = false) {
    const modal = $('#appConfirmModal');
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    modal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
    const resolver = resolveDialog;
    resolveDialog = null;
    resolver?.(result);
  }

  function openAppDialog(message, options = {}) {
    const modal = $('#appConfirmModal');
    if (!modal) return Promise.resolve(false);
    $('#appConfirmEyebrow').textContent = options.eyebrow || (options.notice ? 'Informação do sistema' : 'Confirmação necessária');
    $('#appConfirmTitle').textContent = options.title || (options.notice ? 'Atenção' : 'Confirmar ação');
    $('#appConfirmMessage').textContent = message;
    const accept = $('#appConfirmAccept');
    accept.textContent = options.acceptLabel || (options.notice ? 'Entendi' : 'Confirmar');
    accept.classList.toggle('btn-danger', options.danger === true);
    accept.classList.toggle('btn-primary', options.danger !== true);
    modal.classList.toggle('is-danger', options.danger === true);
    modal.classList.toggle('is-notice', options.notice === true);
    modal.hidden = false;
    modal.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
    window.setTimeout(() => accept.focus(), 20);
    return new Promise((resolve) => { resolveDialog = resolve; });
  }

  function initAppDialog() {
    const modal = $('#appConfirmModal');
    if (!modal) return;
    $$('[data-modal-cancel]', modal).forEach((button) => button.addEventListener('click', () => closeAppDialog(false)));
    $('#appConfirmAccept')?.addEventListener('click', () => closeAppDialog(true));
    window.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && !modal.hidden) closeAppDialog(false);
    });
  }

  function initTheme() {
    const themeToggle = $('#themeToggle');
    const root = document.documentElement;
    const savedTheme = storage.get('gestao_tempos:theme');
    if (savedTheme === 'dark' || savedTheme === 'light') root.dataset.theme = savedTheme;
    root.style.colorScheme = root.dataset.theme;
    themeToggle?.addEventListener('click', () => {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      root.dataset.theme = next;
      root.style.colorScheme = next;
      storage.set('gestao_tempos:theme', next);
    });
  }

  function initPrecisionClock() {
    const clock = $('[data-precision-clock]');
    if (!clock) return;
    const stage = clock.closest('[data-clock-stage]');
    const face = $('[data-clock-face]', clock);
    const now = new Date();
    const seconds = now.getSeconds() + now.getMilliseconds() / 1000;
    const minutes = now.getMinutes() + seconds / 60;
    const hours = (now.getHours() % 12) + minutes / 60;
    $('.second-motion', clock)?.style.setProperty('--clock-angle', `${seconds * 6}deg`);
    $('.minute-motion', clock)?.style.setProperty('--clock-angle', `${minutes * 6}deg`);
    $('.hour-motion', clock)?.style.setProperty('--clock-angle', `${hours * 30}deg`);

    if (!stage || !face || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    let animationFrame = 0;
    let targetX = 0;
    let targetY = 0;
    const paint = () => {
      animationFrame = 0;
      face.style.setProperty('--clock-tilt-x', `${(-targetY * 4.5).toFixed(2)}deg`);
      face.style.setProperty('--clock-tilt-y', `${(targetX * 5.5).toFixed(2)}deg`);
      clock.style.setProperty('--clock-light-x', `${(50 + targetX * 24).toFixed(1)}%`);
      clock.style.setProperty('--clock-light-y', `${(50 + targetY * 24).toFixed(1)}%`);
    };
    const schedulePaint = () => {
      if (!animationFrame) animationFrame = window.requestAnimationFrame(paint);
    };
    stage.addEventListener('pointermove', (event) => {
      const bounds = stage.getBoundingClientRect();
      targetX = Math.max(-1, Math.min(1, ((event.clientX - bounds.left) / bounds.width - .5) * 2));
      targetY = Math.max(-1, Math.min(1, ((event.clientY - bounds.top) / bounds.height - .5) * 2));
      schedulePaint();
    }, {passive: true});
    stage.addEventListener('pointerleave', () => {
      targetX = 0;
      targetY = 0;
      schedulePaint();
    }, {passive: true});
  }

  function initFullscreen() {
    const button = $('#fullscreenToggle');
    if (!button) return;
    const supported = Boolean(document.documentElement.requestFullscreen && document.exitFullscreen);
    if (!supported) {
      button.addEventListener('click', () => openAppDialog(
        'Este navegador não disponibiliza o modo de tela cheia para a aplicação.',
        {title: 'Tela cheia indisponível', notice: true},
      ));
      return;
    }
    const sync = () => {
      const active = Boolean(document.fullscreenElement);
      button.classList.toggle('is-active', active);
      button.setAttribute('aria-pressed', String(active));
      button.setAttribute('aria-label', active ? 'Sair da tela cheia' : 'Ativar tela cheia');
      button.title = active ? 'Sair da tela cheia' : 'Tela cheia';
    };
    button.addEventListener('click', async () => {
      try {
        if (document.fullscreenElement) await document.exitFullscreen();
        else await document.documentElement.requestFullscreen();
      } catch (error) {
        openAppDialog('O navegador bloqueou a mudança para tela cheia. Verifique as permissões da janela.', {title: 'Não foi possível ampliar', notice: true});
      }
    });
    document.addEventListener('fullscreenchange', sync);
    sync();
  }

  function initSidebar() {
    const sidebar = $('#sidebar');
    const backdrop = $('#sidebarBackdrop');
    const menuToggle = $('#menuToggle');
    const setOpen = (open) => {
      sidebar?.classList.toggle('open', open);
      backdrop?.classList.toggle('show', open);
      menuToggle?.setAttribute('aria-expanded', String(open));
      document.body.classList.toggle('menu-open', open);
    };
    menuToggle?.addEventListener('click', () => setOpen(!sidebar?.classList.contains('open')));
    backdrop?.addEventListener('click', () => setOpen(false));
    $$('.nav-item', sidebar).forEach((link) => link.addEventListener('click', () => setOpen(false)));
    window.addEventListener('keydown', (event) => { if (event.key === 'Escape') setOpen(false); });
  }

  function initFeedback(root = document) {
    $$('.toast-close', root).forEach((button) => button.addEventListener('click', () => button.closest('.toast')?.remove()));
    window.setTimeout(() => $$('.toast', root).forEach((toast) => toast.classList.add('fade')), 6500);
    $$('form[data-confirm]', root).forEach((form) => {
      form.addEventListener('submit', async (event) => {
        if (form.dataset.confirmed === 'true') return;
        event.preventDefault();
        const accepted = await openAppDialog(form.dataset.confirm, {
          eyebrow: form.dataset.confirmEyebrow || 'Ação irreversível',
          title: form.dataset.confirmTitle || 'Confirmar exclusão',
          acceptLabel: form.dataset.confirmAccept || 'Sim, continuar',
          danger: form.dataset.confirmDanger !== 'false',
        });
        if (accepted) {
          form.dataset.confirmed = 'true';
          form.requestSubmit();
        }
      });
    });
  }

  function initLiveFilters(root = document) {
    $$('form[data-live-filter]', root).forEach((form) => {
      const minimum = Number(form.dataset.minLength || 0);
      const submit = debounce(() => {
        const searchInput = $('[data-live-search]', form);
        const value = searchInput?.value.trim() || '';
        if (value.length > 0 && value.length < minimum) return;
        form.classList.add('is-filtering');
        form.requestSubmit();
      }, 320);
      $$('[data-live-search]', form).forEach((input) => {
        input.addEventListener('input', (event) => { if (!event.isComposing) submit(); });
      });
      $$('select', form).forEach((select) => {
        select.addEventListener('change', () => {
          form.classList.add('is-filtering');
          form.requestSubmit();
        });
      });
      form.addEventListener('item:selected', () => {
        if (form.dataset.autoSubmitOnSelect !== undefined) {
          form.classList.add('is-filtering');
          form.requestSubmit();
        }
      });
    });
  }

  // A short grace period bridges the gap between trigger and floating menu.
  // Touch and keyboard interaction retain explicit close controls.
  function bindPointerDismiss(element, close) {
    if (!element || element.dataset.pointerDismiss) return;
    element.dataset.pointerDismiss = 'true';
    let timer;
    element.addEventListener('pointerleave', (event) => {
      if (event.pointerType !== 'mouse') return;
      window.clearTimeout(timer);
      timer = window.setTimeout(close, 180);
    });
    element.addEventListener('pointerenter', () => window.clearTimeout(timer));
  }

  function initUserAccessForms(root) {
    $$('[data-user-access-form]', root).forEach((form) => {
      const sync = () => {
        const global = $('input[name="access_scope"]:checked', form)?.value === 'ALL';
        const factory = $('select[name="factory"]', form);
        factory.setAttribute('aria-required', String(!global));
        factory.parentElement.querySelector('.searchable-select-input')?.setAttribute('aria-required', String(!global));
        $('[data-access-summary]', form).textContent = global
          ? 'Pode consultar e modificar todas as fábricas. A unidade informada é opcional neste perfil.'
          : 'Pode consultar, cadastrar, editar, excluir e validar somente na unidade selecionada acima.';
      };
      form.addEventListener('change', sync);
      sync();
    });
  }

  function initNavCounters() {
    const endpoint = document.body.dataset.navCountersUrl;
    if (!endpoint) return;
    let revision = 0;
    let controller;
    let timer;
    let scopeBusy = false;
    const refresh = async () => {
      if (scopeBusy || document.visibilityState !== 'visible') return;
      controller?.abort();
      controller = new AbortController();
      const current = ++revision;
      const scope = document.documentElement.dataset.factoryScope;
      try {
        const response = await fetch(endpoint, {signal:controller.signal, credentials:'same-origin', cache:'no-store', headers:{'Accept':'application/json'}});
        if (!response.ok || response.redirected) return;
        const data = await response.json();
        if (current !== revision || scope !== data.factory_scope || scope !== document.documentElement.dataset.factoryScope) return;
        Object.entries(data.counts).forEach(([key, value]) => {
          const badge = $(`[data-nav-counter="${key}"]`);
          if (badge) badge.textContent = String(value);
        });
      } catch (error) { /* Keep the last server-rendered count if the network is unavailable. */ }
    };
    const schedule = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(refresh, 120);
    };
    document.addEventListener('app:page-ready', schedule);
    document.addEventListener('app:scope-changing', () => { scopeBusy = true; ++revision; controller?.abort(); });
    document.addEventListener('app:scope-ready', () => { scopeBusy = false; schedule(); });
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') schedule(); });
    window.addEventListener('focus', schedule);
    window.setInterval(refresh, 45000);
  }

  function initSystemAssistant() {
    const panel = $('#systemAssistant');
    const toggle = $('#assistantToggle');
    if (!panel || !toggle) return;
    const form = $('[data-assistant-form]', panel);
    const input = $('textarea', form);
    const log = $('[data-assistant-messages]', panel);
    const scopeLabel = $('[data-assistant-scope]', panel);
    let controller;
    let revision = 0;
    let scopeBusy = false;
    let busy = false;
    const scrollLog = () => { log.scrollTop = log.scrollHeight; };
    const message = (text, kind = 'assistant') => {
      const row = document.createElement('article');
      row.className = `assistant-message ${kind}`;
      const body = document.createElement('p');
      body.textContent = text;
      row.appendChild(body);
      log.appendChild(row);
      // Keep the conversation bounded and memory-only; it is never shared between users.
      while (log.children.length > 30) log.firstElementChild.remove();
      scrollLog();
      return row;
    };
    const syncScope = () => {
      scopeLabel.textContent = `Consulta: ${$('[data-global-factory-summary]')?.textContent.trim() || 'fábricas autorizadas'}.`;
    };
    const reset = () => {
      controller?.abort(); ++revision; busy = false;
      form.removeAttribute('aria-busy');
      $('button[type="submit"]', form).disabled = scopeBusy;
      log.replaceChildren();
      syncScope();
      message('Posso ajudar a encontrar telas, explicar procedimentos e pesquisar registros. Digite sua dúvida ou um código. As respostas trazem os links de origem e respeitam suas fábricas.');
    };
    const close = () => {
      panel.hidden = true;
      toggle.setAttribute('aria-expanded', 'false');
      toggle.focus({preventScroll:true});
    };
    toggle.addEventListener('click', () => {
      if (!panel.hidden) { close(); return; }
      syncScope(); panel.hidden = false; toggle.setAttribute('aria-expanded', 'true'); input.focus({preventScroll:true});
    });
    $('[data-assistant-close]', panel).addEventListener('click', close);
    $('[data-assistant-clear]', panel).addEventListener('click', reset);
    const addLinks = (row, records, title) => {
      if (!records.length) return;
      const heading = document.createElement('strong'); heading.className = 'assistant-source-heading'; heading.textContent = title;
      const list = document.createElement('ul'); list.className = 'assistant-sources';
      records.forEach((record) => {
        const destination = new URL(record.url, window.location.origin);
        if (destination.origin !== window.location.origin || !['http:', 'https:'].includes(destination.protocol)) return;
        const item = document.createElement('li');
        const link = document.createElement('a'); link.href = destination.pathname + destination.search;
        link.textContent = `${record.kind} · ${record.title} →`;
        link.addEventListener('click', () => { panel.hidden = true; toggle.setAttribute('aria-expanded','false'); });
        item.appendChild(link); list.appendChild(item);
      });
      row.append(heading, list);
    };
    const ask = async (query) => {
      query = query.trim();
      if (scopeBusy || busy || query.length < 2 || query.length > 300) return;
      const scope = document.documentElement.dataset.factoryScope;
      const current = ++revision;
      controller?.abort(); controller = new AbortController();
      busy = true; form.setAttribute('aria-busy','true'); $('button[type="submit"]',form).disabled = true;
      message(query, 'user'); input.value = '';
      const waiting = message('Pesquisando nas orientações e nos registros autorizados…', 'waiting');
      try {
        const url = new URL(panel.dataset.assistantUrl, window.location.origin); url.searchParams.set('q',query);
        const response = await fetch(url, {signal:controller.signal, credentials:'same-origin', cache:'no-store', headers:{'Accept':'application/json'}});
        if (current !== revision) return;
        if (response.redirected || response.status === 401) throw new Error('Sua sessão expirou. Entre novamente para pesquisar.');
        if (!response.ok) throw new Error('Não foi possível pesquisar agora. Tente novamente.');
        const data = await response.json();
        if (current !== revision) return;
        if (data.factory_scope !== scope || scope !== document.documentElement.dataset.factoryScope) { reset(); return; }
        waiting.remove();
        const row = message(data.answer);
        addLinks(row, data.sources || [], 'Orientações de origem');
        addLinks(row, data.results || [], 'Registros no recorte atual');
        scrollLog();
      } catch (error) {
        if (current === revision && error.name !== 'AbortError') { waiting.remove(); message(error.message, 'error'); }
      } finally {
        if (current === revision) { busy = false; form.removeAttribute('aria-busy'); $('button[type="submit"]',form).disabled = scopeBusy; }
      }
    };
    form.addEventListener('submit', (event) => { event.preventDefault(); ask(input.value); });
    input.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); ask(input.value); }
    });
    $$('[data-assistant-question]',panel).forEach((button) => button.addEventListener('click', () => ask(button.dataset.assistantQuestion)));
    document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && !panel.hidden) close(); });
    document.addEventListener('app:scope-changing', () => { scopeBusy = true; reset(); });
    document.addEventListener('app:scope-ready', () => { scopeBusy = false; reset(); });
    reset();
  }

  const globalFactoryInputs = (form) => $$('input[data-global-factory]', form);
  const globalFactoryKey = (form) => {
    const values = new FormData(form).getAll('factory');
    return values.includes('ALL') ? 'all' : Array.from(new Set(values.map(Number))).sort((a, b) => a - b).join(',') || 'none';
  };
  function renderGlobalFactoryPicker(form) {
    if (!form) return;
    const options = globalFactoryInputs(form);
    const selected = options.filter((input) => input.checked);
    const all = globalFactoryKey(form) === 'all';
    const summary = $('[data-global-factory-summary]', form);
    const caption = $('[data-global-factory-caption]', form);
    if (summary) summary.textContent = all ? 'Todas as fábricas' : selected.length === 1
      ? `${selected[0].dataset.factoryCode} · ${selected[0].dataset.factoryName}`
      : selected.length ? `${selected.length} fábricas selecionadas` : 'Selecione as fábricas';
    if (caption) caption.textContent = all ? `${options.length} unidades disponíveis` : selected.length === 1 ? '1 fábrica selecionada'
      : selected.slice(0, 4).map((input) => input.dataset.factoryCode).join(' · ') + (selected.length > 4 ? ` · +${selected.length - 4}` : '');
    const count = $('[data-global-selected-count]', form);
    if (count) count.textContent = all ? 'Todas' : `${selected.length} selecionada(s)`;
    $('[data-global-all]', form)?.setAttribute('aria-pressed', String(all));
  }
  function syncGlobalFactoryPicker(form, scope) {
    if (!form) return;
    const all = $('[data-global-all-value]', form);
    if (all) all.disabled = scope !== 'all';
    const ids = new Set(scope.split(','));
    globalFactoryInputs(form).forEach((input) => { input.checked = scope !== 'all' && ids.has(input.value); });
    renderGlobalFactoryPicker(form);
  }

  function initSmoothNavigation() {
    if (!document.body.hasAttribute('data-authenticated-shell')) return;
    const pageCache = new Map();
    let activeController = null;
    let navigationId = 0;
    let activeUrl = window.location.href;
    let scopeRevision = 0;
    let factoryChangePending = false;
    let factoryRefreshRequired = false;
    let factorySelectionTimer;
    const prefetchQueue = [];

    const sessionUser = $('[data-session-heartbeat]')?.dataset.sessionUser || 'user';
    let factoryScope = document.documentElement.dataset.factoryScope || 'all';
    const filterKey = (pathname) => `gestao_tempos:filters:v3:${sessionUser}:${factoryScope}:${pathname}`;
    const scheduleFactoryChange = (form) => {
      window.clearTimeout(factorySelectionTimer);
      factorySelectionTimer = window.setTimeout(() => form.requestSubmit(), 220);
    };

    const normalizeUrl = (value) => {
      const url = value instanceof URL ? new URL(value.href) : new URL(value, window.location.href);
      url.hash = '';
      return url;
    };
    const stableBodyClass = (value = '') => value
      .split(/\s+/)
      .filter((name) => name && !['is-dynamic-navigating', 'menu-open', 'modal-open'].includes(name))
      .join(' ');
    const cachePage = (value, entry) => {
      const key = normalizeUrl(value).href;
      pageCache.delete(key);
      pageCache.set(key, entry);
      if (pageCache.size <= 24) return entry;
      const activeContent = $('.page-content');
      for (const [cachedKey, cachedEntry] of pageCache) {
        if (cachedEntry.content !== activeContent && cachedKey !== key) {
          document.dispatchEvent(new CustomEvent('app:page-evicted', {detail: {content: cachedEntry.content}}));
          pageCache.delete(cachedKey);
          break;
        }
      }
      return entry;
    };
    const invalidateScopePages = () => {
      scopeRevision += 1;
      const contents = new Set([$('.page-content'), ...Array.from(pageCache.values(), (entry) => entry.content)]);
      contents.forEach((content) => {
        if (content) document.dispatchEvent(new CustomEvent('app:page-evicted', {detail: {content}}));
      });
      pageCache.clear();
      prefetchQueue.length = 0;
      $$('.nav-item[data-prefetched], .sidebar-home-link[data-prefetched]').forEach((link) => link.removeAttribute('data-prefetched'));
    };
    const rememberFilter = (value) => {
      const url = normalizeUrl(value);
      if (url.search) sessionState.set(filterKey(url.pathname), url.href);
      else sessionState.remove(filterKey(url.pathname));
    };
    const forgetFilter = (value) => sessionState.remove(filterKey(normalizeUrl(value).pathname));
    const recallFilter = (value) => {
      const url = normalizeUrl(value);
      if (url.search) return url;
      const saved = sessionState.get(filterKey(url.pathname));
      if (!saved) return url;
      try {
        const restored = normalizeUrl(saved);
        if (restored.origin === url.origin && restored.pathname === url.pathname) return restored;
      } catch (error) {
        forgetFilter(url);
      }
      return url;
    };
    const formUrl = (form) => {
      const url = normalizeUrl(form.getAttribute('action') || window.location.href);
      const params = new URLSearchParams();
      new FormData(form).forEach((value, key) => {
        if (typeof value === 'string' && value !== '') params.append(key, value);
      });
      url.search = params.toString();
      return url;
    };
    const captureFocus = (content) => {
      const active = document.activeElement;
      if (!(active instanceof HTMLInputElement) || !content?.contains(active)) return null;
      return {
        id: active.id,
        name: active.name,
        value: active.value,
        start: active.selectionStart,
        end: active.selectionEnd,
      };
    };
    const restoreFocus = (snapshot, content) => {
      if (!snapshot) return;
      const escape = (value) => CSS.escape(value || '');
      let control = snapshot.id ? `#${escape(snapshot.id)}` : '';
      control = control ? $(control, content) : null;
      if (!control && snapshot.name) control = $(`input[name="${escape(snapshot.name)}"]`, content);
      if (!(control instanceof HTMLInputElement)) return;
      control.focus({preventScroll: true});
      const valueLength = control.value.length;
      const start = Math.min(snapshot.start ?? valueLength, valueLength);
      const end = Math.min(snapshot.end ?? start, valueLength);
      try { control.setSelectionRange(start, end); } catch (error) {
        // Alguns tipos de input não oferecem seleção programática.
      }
    };
    const pageEntry = (parsedDocument, finalUrl) => ({
      content: $('.page-content', parsedDocument),
      title: parsedDocument.title,
      bodyClass: stableBodyClass(parsedDocument.body.className),
      activeHrefs: $$('.nav-item.active', parsedDocument).map((link) => link.getAttribute('href')),
      navBadges: $$('.nav-item', parsedDocument).map((link) => ({
        href: link.getAttribute('href'),
        badge: $('.nav-count', link)?.cloneNode(true) || null,
      })),
      factoryScope: parsedDocument.documentElement.dataset.factoryScope || 'all',
      navigation: $('.nav-group', parsedDocument)?.cloneNode(true) || null,
      finalUrl,
      scrollX: 0,
      scrollY: 0,
      mounted: false,
    });
    const syncShell = (entry) => {
      if (factoryScope !== entry.factoryScope) invalidateScopePages();
      factoryScope = entry.factoryScope;
      document.documentElement.dataset.factoryScope = factoryScope;
      syncGlobalFactoryPicker($('[data-factory-scope-form]'), factoryScope);
      if (factoryChangePending && entry.navigation) $('.nav-group')?.replaceWith(entry.navigation.cloneNode(true));
      const nextField = $('[data-factory-scope-form] input[name="next"]');
      if (nextField) {
        const destination = normalizeUrl(entry.finalUrl);
        nextField.value = destination.pathname + destination.search;
      }
      document.title = entry.title;
      const busy = document.body.classList.contains('is-dynamic-navigating');
      if (stableBodyClass(document.body.className) !== entry.bodyClass) {
        document.body.className = entry.bodyClass;
        if (busy) document.body.classList.add('is-dynamic-navigating');
      }
      document.body.classList.remove('menu-open', 'modal-open');
      const activeHrefs = new Set(entry.activeHrefs);
      $$('.nav-item', document).forEach((link) => {
        const active = activeHrefs.has(link.getAttribute('href'));
        link.classList.toggle('active', active);
        if (active) link.setAttribute('aria-current', 'page');
        else link.removeAttribute('aria-current');
        const badge = entry.navBadges.find((item) => item.href === link.getAttribute('href'))?.badge;
        $('.nav-count', link)?.remove();
        if (badge) link.appendChild(badge.cloneNode(true));
      });
      $('#sidebar')?.classList.remove('open');
      $('#sidebarBackdrop')?.classList.remove('show');
      $('#menuToggle')?.setAttribute('aria-expanded', 'false');
    };
    const loadPage = async (url, signal, useCache = true) => {
      const revision = scopeRevision;
      const key = normalizeUrl(url).href;
      if (useCache && pageCache.has(key)) return pageCache.get(key);
      const response = await fetch(key, {
        method: 'GET',
        credentials: 'same-origin',
        cache: 'no-store',
        signal,
        headers: {
          'Accept': 'text/html',
          'X-Requested-With': 'XMLHttpRequest',
        },
      });
      if (!response.ok) throw new Error(`Falha HTTP ${response.status}`);
      const markup = await response.text();
      if (revision !== scopeRevision) throw new DOMException('A fábrica mudou durante a consulta.', 'AbortError');
      const parsed = new DOMParser().parseFromString(markup, 'text/html');
      const entry = pageEntry(parsed, response.url || key);
      if (!entry.content || !parsed.body.hasAttribute('data-authenticated-shell')) {
        return {fallbackUrl: response.url || key};
      }
      if (useCache && !response.redirected && entry.factoryScope === factoryScope) cachePage(key, entry);
      return entry;
    };
    const navigate = async (destination, options = {}) => {
      if (factoryChangePending) return;
      const url = normalizeUrl(destination);
      const mode = options.mode || 'page';
      const historyMode = options.historyMode || 'push';
      const sourceForm = options.sourceForm || null;
      const currentContent = $('.page-content');
      if (!currentContent) {
        window.location.assign(url.href);
        return;
      }
      if (url.href === normalizeUrl(window.location.href).href && historyMode !== 'none') {
        sourceForm?.classList.remove('is-filtering');
        sourceForm?.removeAttribute('aria-busy');
        return;
      }

      activeController?.abort();
      activeController = new AbortController();
      const currentNavigationId = ++navigationId;
      const focusSnapshot = mode === 'filter' ? captureFocus(currentContent) : null;
      const previousScroll = {x: window.scrollX, y: window.scrollY};
      currentContent.setAttribute('aria-busy', 'true');
      sourceForm?.setAttribute('aria-busy', 'true');
      const loadingTimer = window.setTimeout(() => {
        if (currentNavigationId === navigationId) document.body.classList.add('is-dynamic-navigating');
      }, 180);

      try {
        const entry = await loadPage(url, activeController.signal, true);
        if (currentNavigationId !== navigationId) return;
        if (sourceForm?.isConnected && formUrl(sourceForm).href !== url.href) {
          navigate(formUrl(sourceForm), {
            mode: 'filter',
            historyMode: 'replace',
            sourceForm,
          });
          return;
        }

        if (entry.fallbackUrl || !entry.content) {
          window.location.assign(entry.fallbackUrl || entry.finalUrl || url.href);
          return;
        }

        const currentKey = normalizeUrl(activeUrl).href;
        if (mode === 'filter') {
          // O formulário atual já contém o novo valor digitado; não o associe à URL anterior.
          document.dispatchEvent(new CustomEvent('app:page-evicted', {detail: {content: currentContent}}));
          pageCache.delete(currentKey);
        } else {
          const cachedCurrent = pageCache.get(currentKey) || pageEntry(document, currentKey);
          cachedCurrent.content = currentContent;
          cachedCurrent.scrollX = previousScroll.x;
          cachedCurrent.scrollY = previousScroll.y;
          cachedCurrent.mounted = true;
          cachePage(currentKey, cachedCurrent);
        }

        const incomingContent = entry.content;
        const restoreCachedScroll = Boolean(entry.mounted && (historyMode === 'none' || options.restoreCachedScroll));
        // Read the live offset: the user may have scrolled while the filter loaded.
        const filterScroll = mode === 'filter' ? {x: window.scrollX, y: window.scrollY} : null;
        if (filterScroll) {
          const contentTop = currentContent.getBoundingClientRect().top + filterScroll.y;
          // A shorter/empty result must not clamp the viewport back toward the top.
          incomingContent.style.minHeight = `${Math.max(0, Math.ceil(filterScroll.y + window.innerHeight - contentTop))}px`;
          incomingContent.dataset.filterScrollHeight = 'true';
        } else if (incomingContent.dataset.filterScrollHeight && !restoreCachedScroll) {
          incomingContent.style.removeProperty('min-height');
          delete incomingContent.dataset.filterScrollHeight;
        }
        currentContent.replaceWith(incomingContent);
        entry.mounted = true;
        syncShell(entry);
        if (historyMode === 'push') window.history.pushState({gestaoTempos: true}, '', url.href);
        else if (historyMode === 'replace') window.history.replaceState({gestaoTempos: true}, '', url.href);
        activeUrl = url.href;
        initPageScope(incomingContent);
        document.dispatchEvent(new CustomEvent('app:page-ready'));

        if (mode === 'filter') {
          window.scrollTo({left: filterScroll.x, top: filterScroll.y, behavior: 'instant'});
          restoreFocus(focusSnapshot, incomingContent);
        } else if (restoreCachedScroll) {
          window.scrollTo(entry.scrollX, entry.scrollY);
        } else {
          window.scrollTo(0, 0);
        }
      } catch (error) {
        if (error.name !== 'AbortError') window.location.assign(url.href);
      } finally {
        window.clearTimeout(loadingTimer);
        if (currentNavigationId === navigationId) {
          document.body.classList.remove('is-dynamic-navigating');
          sourceForm?.classList.remove('is-filtering');
          sourceForm?.removeAttribute('aria-busy');
          $('.page-content')?.removeAttribute('aria-busy');
        }
      }
    };
    const changeFactory = async (form) => {
      if (factoryChangePending || globalFactoryKey(form) === 'none') return;
      if (!factoryRefreshRequired && globalFactoryKey(form) === factoryScope) return;
      factoryChangePending = true;
      document.dispatchEvent(new CustomEvent('app:scope-changing'));
      activeController?.abort();
      activeController = new AbortController();
      navigationId += 1;
      invalidateScopePages();
      document.body.classList.remove('is-dynamic-navigating');
      form.setAttribute('aria-busy', 'true');
      const currentContent = $('.page-content');
      if (currentContent) {
        currentContent.inert = true;
        currentContent.setAttribute('aria-busy', 'true');
      }
      try {
        // Serialize POSTs. Rapid checkbox changes replace the desired selection;
        // an older response is never mounted over a newer choice.
        for (;;) {
          const desired = globalFactoryKey(form);
          if (desired === 'none') throw new Error('Selecione ao menos uma fábrica.');
          const payload = new FormData(form);
          payload.set('next', window.location.pathname + window.location.search);
          const response = await fetch(form.action, {
            method: 'POST', credentials: 'same-origin', cache: 'no-store',
            signal: activeController.signal,
            headers: {'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'},
            body: payload,
          });
          const loginPath = new URL($('[data-session-heartbeat]')?.dataset.sessionLoginUrl || '/login/', window.location.href).pathname;
          if (response.redirected && new URL(response.url).pathname === loginPath) {
            window.location.assign(response.url);
            return;
          }
          if (!response.ok) throw new Error('Não foi possível aplicar a seleção de fábricas.');
          const result = await response.json();
          const destination = normalizeUrl(result.url);
          if (destination.origin !== window.location.origin) throw new Error('Destino inválido.');
          factoryScope = String(result.factory_scope);
          document.documentElement.dataset.factoryScope = factoryScope;
          if (desired !== globalFactoryKey(form)) continue;
          const entry = await loadPage(destination, activeController.signal, false);
          if (desired !== globalFactoryKey(form)) continue;
          if (entry.fallbackUrl && new URL(entry.fallbackUrl).pathname === loginPath) {
            window.location.assign(entry.fallbackUrl);
            return;
          }
          if (!entry.content || entry.factoryScope !== factoryScope) throw new Error('Não foi possível carregar as fábricas selecionadas.');
          const position = {x: window.scrollX, y: window.scrollY};
          const previous = $('.page-content');
          const top = previous.getBoundingClientRect().top + position.y;
          entry.content.style.minHeight = `${Math.max(0, Math.ceil(position.y + window.innerHeight - top))}px`;
          entry.content.dataset.filterScrollHeight = 'true';
          previous.replaceWith(entry.content);
          syncShell(entry);
          entry.mounted = true;
          entry.scrollX = position.x;
          entry.scrollY = position.y;
          const finalUrl = normalizeUrl(entry.finalUrl || destination);
          window.history.replaceState({gestaoTempos: true}, '', finalUrl.href);
          activeUrl = finalUrl.href;
          initPageScope(entry.content);
          cachePage(finalUrl, entry);
          if (finalUrl.search) rememberFilter(finalUrl);
          window.scrollTo({left: position.x, top: position.y, behavior: 'instant'});
          factoryRefreshRequired = false;
          break;
        }
      } catch (error) {
        factoryRefreshRequired = true;
        const failure = document.createElement('section');
        failure.className = 'page-content';
        failure.innerHTML = '<div class="empty-state" role="alert"><strong>Não foi possível atualizar os dados.</strong><p>Tente novamente para carregar as fábricas selecionadas.</p><button class="btn btn-primary" type="button" data-factory-retry>Tentar novamente</button></div>';
        $('[data-factory-retry]', failure).addEventListener('click', () => form.requestSubmit());
        $('.page-content')?.replaceWith(failure);
      } finally {
        factoryChangePending = false;
        document.dispatchEvent(new CustomEvent('app:scope-ready'));
        form.removeAttribute('aria-busy');
      }
    };
    const eligibleLink = (event) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return null;
      const origin = event.target instanceof Element ? event.target : event.target?.parentElement;
      const link = origin?.closest('a[href]');
      if (!link?.closest('.app-shell') || link.hasAttribute('download') || link.target || link.dataset.noDynamicNav !== undefined) return null;
      const url = new URL(link.href, window.location.href);
      if (url.origin !== window.location.origin || !['http:', 'https:'].includes(url.protocol)) return null;
      if (url.hash && url.pathname === window.location.pathname && url.search === window.location.search) return null;
      return {link, url};
    };

    document.addEventListener('click', (event) => {
      const origin = event.target instanceof Element ? event.target : event.target?.parentElement;
      const allButton = origin?.closest('[data-global-all]');
      const closeButton = origin?.closest('[data-global-picker-close]');
      if (allButton) {
        const form = allButton.closest('form');
        globalFactoryInputs(form).forEach((input) => { input.checked = false; });
        $('[data-global-all-value]', form).disabled = false;
        renderGlobalFactoryPicker(form);
        scheduleFactoryChange(form);
        return;
      }
      if (closeButton) {
        const picker = closeButton.closest('[data-global-factory-picker]');
        picker.open = false;
        $('summary', picker)?.focus({preventScroll: true});
        return;
      }
      const target = eligibleLink(event);
      if (!target) return;
      event.preventDefault();
      if (factoryChangePending) return;
      const isClearAction = target.link.classList.contains('btn-clear');
      const isFilterAction = isClearAction || target.link.hasAttribute('data-filter-link');
      let destination = target.url;
      let restoreCachedScroll = false;
      if (isClearAction) {
        forgetFilter(destination);
      } else if (destination.search) {
        rememberFilter(destination);
      } else {
        const restored = recallFilter(destination);
        restoreCachedScroll = restored.href !== destination.href;
        destination = restored;
      }
      navigate(destination, {
        mode: isFilterAction ? 'filter' : 'page',
        historyMode: isFilterAction ? 'replace' : 'push',
        restoreCachedScroll,
      });
    });
    document.addEventListener('submit', (event) => {
      const form = event.target;
      if (form instanceof HTMLFormElement && form.matches('[data-factory-scope-form]')) {
        event.preventDefault();
        changeFactory(form);
        return;
      }
      if (!(form instanceof HTMLFormElement) || form.dataset.liveFilter === undefined) return;
      event.preventDefault();
      if (factoryChangePending) return;
      const destination = formUrl(form);
      rememberFilter(destination);
      navigate(destination, {
        mode: 'filter',
        historyMode: 'replace',
        sourceForm: form,
      });
    });
    document.addEventListener('change', (event) => {
      if (!(event.target instanceof HTMLInputElement) || !event.target.matches('[data-global-factory]')) return;
      const form = event.target.form;
      const selected = globalFactoryInputs(form).some((input) => input.checked);
      const canUseAll = Boolean($('[data-global-all]', form));
      if (!selected && !canUseAll) event.target.checked = true;
      $('[data-global-all-value]', form).disabled = selected || !canUseAll;
      renderGlobalFactoryPicker(form);
      scheduleFactoryChange(form);
    });
    document.addEventListener('input', (event) => {
      if (!(event.target instanceof HTMLInputElement) || !event.target.matches('[data-global-factory-search]')) return;
      const normalize = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
      const query = normalize(event.target.value.trim());
      const form = event.target.form;
      let matches = 0;
      $$('[data-global-factory-option]', form).forEach((option) => {
        const input = $('[data-global-factory]', option);
        option.hidden = !normalize(`${input.dataset.factoryCode} ${input.dataset.factoryName}`).includes(query);
        if (!option.hidden) matches += 1;
      });
      $('[data-global-search-empty]', form).hidden = matches > 0;
    });
    document.addEventListener('pointerdown', (event) => {
      const picker = $('[data-global-factory-picker]');
      if (picker?.open && !picker.contains(event.target)) picker.open = false;
    });
    document.addEventListener('keydown', (event) => {
      const picker = $('[data-global-factory-picker]');
      if (event.key === 'Escape' && picker?.open) {
        picker.open = false;
        $('summary', picker)?.focus({preventScroll: true});
      }
    });
    document.addEventListener('mouseover', (event) => {
      if (factoryChangePending) return;
      const origin = event.target instanceof Element ? event.target : event.target?.parentElement;
      const link = origin?.closest('a.nav-item[href], a.sidebar-home-link[href]');
      if (!link || link.dataset.prefetched === 'true') return;
      const url = recallFilter(new URL(link.href, window.location.href));
      if (url.origin !== window.location.origin) return;
      link.dataset.prefetched = 'true';
      loadPage(url, undefined, true).catch(() => {});
    }, {passive: true});
    window.addEventListener('popstate', () => navigate(window.location.href, {
      mode: 'page',
      historyMode: 'none',
    }));
    window.history.replaceState({gestaoTempos: true}, '', window.location.href);
    syncGlobalFactoryPicker($('[data-factory-scope-form]'), factoryScope);
    const pointerPicker = $('[data-global-factory-picker]');
    bindPointerDismiss(pointerPicker, () => { pointerPicker.open = false; });

    const initialEntry = pageEntry(document, window.location.href);
    initialEntry.mounted = true;
    cachePage(window.location.href, initialEntry);
    if (window.location.search && $('form[data-live-filter]', initialEntry.content)) {
      rememberFilter(window.location.href);
    }

    prefetchQueue.push(...new Set(
      $$('.nav-item[href]', document)
        .map((link) => recallFilter(link.href).href)
        .filter((href) => href !== normalizeUrl(window.location.href).href),
    ));
    const prefetchNext = () => {
      if (factoryChangePending || document.visibilityState !== 'visible') return;
      const nextUrl = prefetchQueue.shift();
      if (!nextUrl) return;
      loadPage(nextUrl, undefined, true)
        .catch(() => {})
        .finally(() => {
          if ('requestIdleCallback' in window) window.requestIdleCallback(prefetchNext, {timeout: 1200});
          else window.setTimeout(prefetchNext, 160);
        });
    };
    if ('requestIdleCallback' in window) {
      window.requestIdleCallback(prefetchNext, {timeout: 1600});
    } else {
      window.setTimeout(prefetchNext, 1100);
    }
  }

  function voiceTarget(button) {
    const explicitId = button.dataset.voiceInput;
    if (explicitId) return $(`#${CSS.escape(explicitId)}`);
    const scope = button.closest('form, .filter-search, .global-search');
    return $('[data-live-search], [data-dashboard-search], input[type="search"], input[type="text"], input:not([type])', scope || document);
  }

  function createVoiceButton(input) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'voice-search-button injected';
    button.dataset.voiceTrigger = '';
    if (input.id) button.dataset.voiceInput = input.id;
    button.setAttribute('aria-label', 'Pesquisar por voz');
    button.dataset.tooltip = 'Dite o termo de pesquisa';
    setIcon(button, 'microphone');
    return button;
  }

  let voiceInputCounter = 0;

  function initVoiceSearch(root = document) {
    $$('[data-live-search]', root).forEach((input) => {
      const scope = input.closest('.filter-search, .global-search');
      if (!scope || $('[data-voice-trigger]', scope)) return;
      voiceInputCounter += 1;
      if (!input.id) input.id = `voiceSearchInput${voiceInputCounter}`;
      scope.appendChild(createVoiceButton(input));
    });
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    $$('[data-voice-trigger]', root).forEach((button) => {
      if (!$('svg', button)) setIcon(button, 'microphone');
      button.title = 'Dite o termo de pesquisa';
      let recognition = null;
      let listening = false;
      const stop = () => {
        listening = false;
        button.classList.remove('is-listening');
        button.setAttribute('aria-pressed', 'false');
      };
      button.addEventListener('click', async () => {
        if (listening) { recognition?.stop(); return; }
        if (!Recognition) {
          await openAppDialog(
            'O comando de voz requer Google Chrome ou Microsoft Edge com reconhecimento de fala habilitado.',
            {title: 'Comando de voz indisponível', notice: true},
          );
          return;
        }
        const target = voiceTarget(button);
        if (!target) return;
        if (navigator.mediaDevices?.getUserMedia) {
          try {
            const stream = await navigator.mediaDevices.getUserMedia({audio: true});
            stream.getTracks().forEach((track) => track.stop());
          } catch (error) {
            await openAppDialog(
              'O acesso ao microfone foi negado. Libere o microfone para 127.0.0.1 nas permissões do navegador e tente novamente.',
              {title: 'Microfone bloqueado', notice: true},
            );
            return;
          }
        }
        recognition = new Recognition();
        recognition.lang = 'pt-BR';
        recognition.continuous = false;
        recognition.interimResults = true;
        recognition.maxAlternatives = 1;
        recognition.onstart = () => {
          listening = true;
          button.classList.add('is-listening');
          button.setAttribute('aria-pressed', 'true');
          button.title = 'Ouvindo… clique para interromper';
        };
        recognition.onresult = (event) => {
          let transcript = '';
          for (let index = event.resultIndex; index < event.results.length; index += 1) transcript += event.results[index][0].transcript;
          target.value = transcript.trim();
          dispatchInput(target);
          target.dispatchEvent(new Event('change', {bubbles: true}));
        };
        recognition.onerror = async (event) => {
          stop();
          const messages = {
            'not-allowed': 'O acesso ao microfone foi bloqueado pelo navegador.',
            'audio-capture': 'Nenhum microfone disponível foi encontrado.',
            'network': 'O serviço de reconhecimento de voz não respondeu.',
            'no-speech': 'Nenhuma fala foi detectada. Aproxime-se do microfone e tente novamente.',
          };
          await openAppDialog(messages[event.error] || 'Não foi possível reconhecer a fala.', {title: 'Comando de voz', notice: true});
        };
        recognition.onend = () => { stop(); button.title = 'Dite o termo de pesquisa'; };
        try { recognition.start(); } catch (error) {
          stop();
          await openAppDialog('O reconhecimento de voz já está em uso ou foi bloqueado. Aguarde e tente novamente.', {title: 'Comando de voz', notice: true});
        }
      });
    });
  }

  function initDashboardSearch(root = document) {
    const form = $('#dashboardSearchForm', root);
    const input = $('#dashboardSearchInput', root);
    const results = $('#dashboardSearchResults', root);
    const clear = $('[data-dashboard-search-clear]', root);
    if (!form || !input || !results) return;
    const sessionUser = $('[data-session-heartbeat]')?.dataset.sessionUser || 'user';
    const stateKey = `gestao_tempos:dashboard-search:v1:${sessionUser}`;
    let controller = null;

    const showMessage = (message, className = '') => {
      results.replaceChildren();
      const status = document.createElement('div');
      status.className = `dashboard-search-status ${className}`.trim();
      status.textContent = message;
      results.appendChild(status);
      results.hidden = false;
    };
    const render = (payload) => {
      results.replaceChildren();
      if (!payload.groups?.length) {
        showMessage(`Nenhum resultado encontrado para “${payload.query}”.`, 'empty');
        return;
      }
      payload.groups.forEach((group) => {
        const section = document.createElement('section');
        const heading = document.createElement('h3');
        heading.textContent = group.label;
        section.appendChild(heading);
        group.results.forEach((record) => {
          const link = document.createElement('a');
          link.href = record.url;
          const copy = document.createElement('span');
          const title = document.createElement('strong');
          const meta = document.createElement('small');
          title.textContent = record.title;
          meta.textContent = record.meta;
          copy.append(title, meta);
          const arrow = document.createElement('b');
          arrow.setAttribute('aria-hidden', 'true');
          arrow.textContent = '→';
          link.append(copy, arrow);
          section.appendChild(link);
        });
        results.appendChild(section);
      });
      results.hidden = false;
    };
    const search = async () => {
      const query = input.value.trim();
      if (query.length < 2) {
        controller?.abort();
        results.hidden = true;
        results.replaceChildren();
        return;
      }
      controller?.abort();
      controller = new AbortController();
      showMessage('Pesquisando na base…', 'loading');
      try {
        const response = await fetch(`/api/pesquisa-global/?q=${encodeURIComponent(query)}`, {
          headers: {'X-Requested-With': 'XMLHttpRequest'},
          credentials: 'same-origin',
          signal: controller.signal,
        });
        if (!response.ok) throw new Error('Falha na pesquisa');
        render(await response.json());
      } catch (error) {
        if (error.name !== 'AbortError') showMessage('Não foi possível pesquisar agora. Tente novamente.', 'error');
      }
    };
    const liveSearch = debounce(search, 220);
    input.addEventListener('input', (event) => {
      const query = input.value.trim();
      if (query) sessionState.set(stateKey, input.value);
      else sessionState.remove(stateKey);
      if (!event.isComposing) liveSearch();
    });
    form.addEventListener('submit', (event) => { event.preventDefault(); search(); });
    clear?.addEventListener('click', () => {
      controller?.abort();
      sessionState.remove(stateKey);
      input.value = '';
      results.replaceChildren();
      results.hidden = true;
      input.focus();
    });
    const savedQuery = sessionState.get(stateKey);
    if (savedQuery) {
      input.value = savedQuery;
      search();
    }
  }

  function initDashboardFeeds(root = document) {
    $$('[data-dashboard-feed]', root).forEach((container) => {
      let nextPage = Number(container.dataset.nextPage || 0);
      let loading = false;
      const feed = container.dataset.dashboardFeed;
      const statusClass = (code) => ({VALIDATED: 'success', CONCLUDED: 'warning', UNDER_REVIEW: 'warning'}[code] || 'neutral');
      const appendRoute = (record) => {
        const row = document.createElement('a');
        row.className = 'mini-bar-row feed-row';
        row.href = record.url;
        const label = document.createElement('span');
        label.textContent = record.title;
        label.title = record.title;
        const bar = document.createElement('div');
        const fill = document.createElement('i');
        fill.style.width = `${Math.max(0, Math.min(100, record.width))}%`;
        bar.appendChild(fill);
        const value = document.createElement('strong');
        value.textContent = `${Math.round(record.minutes).toLocaleString('pt-BR')} min/pç`;
        row.append(label, bar, value);
        container.appendChild(row);
      };
      const appendMeasurement = (record) => {
        const row = document.createElement('a');
        row.className = 'attention-item feed-row';
        row.href = record.url;
        const icon = document.createElement('span');
        icon.className = `attention-icon ${record.status_code === 'VALIDATED' ? 'success' : 'warning'}`;
        icon.textContent = '◷';
        const copy = document.createElement('span');
        const title = document.createElement('strong');
        title.textContent = `${record.item} · ${record.factory}`;
        const meta = document.createElement('small');
        meta.textContent = `${record.number} · ${record.date}`;
        copy.append(title, meta);
        const badge = document.createElement('span');
        badge.className = `status-badge ${statusClass(record.status_code)}`;
        badge.textContent = record.status;
        row.append(icon, copy, badge);
        container.appendChild(row);
      };
      const load = async () => {
        if (!nextPage || loading) return;
        loading = true;
        container.classList.add('is-loading-more');
        try {
          const response = await fetch(`/api/visao-geral/${encodeURIComponent(feed)}/?page=${nextPage}`, {
            headers: {'X-Requested-With': 'XMLHttpRequest'}, credentials: 'same-origin',
          });
          if (!response.ok) throw new Error('Falha ao carregar dados');
          const payload = await response.json();
          payload.results.forEach(feed === 'routes' ? appendRoute : appendMeasurement);
          nextPage = Number(payload.next_page || 0);
          container.dataset.nextPage = String(nextPage);
        } catch (error) {
          nextPage = 0;
          container.dataset.nextPage = '0';
        } finally {
          loading = false;
          container.classList.remove('is-loading-more');
        }
      };
      container.addEventListener('scroll', () => {
        if (container.scrollTop + container.clientHeight >= container.scrollHeight - 90) load();
      }, {passive: true});
    });
  }

  function initScatterTooltip(root = document) {
    $$('.scatter-chart', root).forEach((chart) => {
      const tooltip = $('.scatter-rich-tooltip', chart);
      if (!tooltip) return;
      const show = (target, event) => {
        const data = target.dataset;
        tooltip.replaceChildren();
        const title = document.createElement('strong');
        title.textContent = data.item || 'Aferição';
        const rows = [
          ['Fábrica', data.factory], ['Aferição', data.measurement], ['Data', data.date],
          ['Tempo do roteiro', data.reference], ['Tempo aferido', data.observed],
          ['Desvio', data.deviation], ['Classificação', data.classification],
        ];
        tooltip.appendChild(title);
        rows.forEach(([label, value]) => {
          const line = document.createElement('span');
          const term = document.createElement('b');
          term.textContent = label;
          const content = document.createElement('em');
          content.textContent = value || '—';
          line.append(term, content);
          tooltip.appendChild(line);
        });
        tooltip.hidden = false;
        const rect = chart.getBoundingClientRect();
        const pointRect = target.getBoundingClientRect();
        const x = event?.clientX ?? (pointRect.left + pointRect.width / 2);
        const y = event?.clientY ?? pointRect.top;
        const left = Math.max(12, Math.min(rect.width - 286, x - rect.left + 14));
        const top = Math.max(12, Math.min(rect.height - 250, y - rect.top - 30));
        tooltip.style.left = `${left}px`;
        tooltip.style.top = `${top}px`;
      };
      const hide = () => { tooltip.hidden = true; };
      $$('.scatter-point-link', chart).forEach((target) => {
        target.addEventListener('mouseenter', (event) => show(target, event));
        target.addEventListener('mousemove', (event) => show(target, event));
        target.addEventListener('mouseleave', hide);
        target.addEventListener('focus', (event) => show(target, event));
        target.addEventListener('blur', hide);
      });
    });
  }

  function initHeatmapScrollSync(root = document) {
    $$('[data-heatmap-scroll-sync]', root).forEach((component) => {
      const proxy = $('[data-heatmap-scroll-proxy]', component);
      const track = $('[data-heatmap-scroll-track]', proxy);
      const viewport = $('[data-heatmap-scroll-target]', component);
      const table = $('.heatmap-table', viewport);
      if (!proxy || !track || !viewport || !table) return;
      let syncing = false;
      const updateSize = () => {
        const width = Math.max(table.scrollWidth, viewport.clientWidth);
        track.style.width = `${width}px`;
        proxy.classList.toggle('is-disabled', width <= viewport.clientWidth + 1);
        proxy.scrollLeft = viewport.scrollLeft;
      };
      const syncScroll = (source, destination) => {
        if (syncing) return;
        syncing = true;
        destination.scrollLeft = source.scrollLeft;
        window.requestAnimationFrame(() => { syncing = false; });
      };
      proxy.addEventListener('scroll', () => syncScroll(proxy, viewport), {passive: true});
      viewport.addEventListener('scroll', () => syncScroll(viewport, proxy), {passive: true});
      let observer = null;
      if ('ResizeObserver' in window) {
        observer = new ResizeObserver(updateSize);
        observer.observe(table);
        observer.observe(viewport);
      } else {
        window.addEventListener('resize', updateSize, {passive: true});
      }
      const pageContent = component.closest('.page-content');
      const release = (event) => {
        if (event.detail?.content !== pageContent) return;
        observer?.disconnect();
        if (!observer) window.removeEventListener('resize', updateSize);
        document.removeEventListener('app:page-evicted', release);
      };
      document.addEventListener('app:page-evicted', release);
      window.requestAnimationFrame(updateSize);
    });
  }

  function autocompleteHiddenInput(input) {
    if (input.id === 'itemRouteSearch') return $('#itemRouteId');
    return input.closest('.autocomplete-wrap')?.querySelector('input[type="hidden"]');
  }

  function initAutocomplete(input, type) {
    const wrap = input.closest('.autocomplete-wrap');
    const results = $('.autocomplete-results', wrap);
    const hidden = autocompleteHiddenInput(input);
    if (!wrap || !results) return;
    const endpoint = type === 'route' ? '/api/roteiros/' : '/api/itens/';
    const cache = new Map();
    let selectedLabel = input.value;
    let activeIndex = -1;
    let controller = null;
    results.setAttribute('role', 'listbox');
    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-expanded', 'false');
    const close = () => {
      results.replaceChildren();
      results.classList.add('is-hidden');
      wrap.classList.remove('is-open');
      input.setAttribute('aria-expanded', 'false');
      activeIndex = -1;
    };
    const options = () => $$('button.autocomplete-option', results);
    const activate = (index) => {
      const available = options();
      if (!available.length) return;
      activeIndex = (index + available.length) % available.length;
      available.forEach((option, optionIndex) => {
        option.classList.toggle('active', optionIndex === activeIndex);
        option.setAttribute('aria-selected', String(optionIndex === activeIndex));
      });
      available[activeIndex].scrollIntoView({block: 'nearest'});
    };
    const selectResult = (record) => {
      input.value = record.label;
      selectedLabel = record.label;
      if (hidden) hidden.value = record.id;
      close();
      input.dispatchEvent(new CustomEvent(`${type}:selected`, {bubbles: true, detail: record}));
    };
    const render = (records) => {
      results.replaceChildren();
      if (!records.length) {
        const empty = document.createElement('div');
        empty.className = 'autocomplete-empty';
        empty.textContent = type === 'route' ? 'Nenhum roteiro encontrado.' : 'Nenhum item encontrado.';
        results.appendChild(empty);
      }
      records.forEach((record) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'autocomplete-option';
        button.setAttribute('role', 'option');
        button.setAttribute('aria-selected', 'false');
        const strong = document.createElement('strong');
        const small = document.createElement('small');
        if (type === 'route') {
          strong.textContent = record.description;
          small.textContent = `SAP ${record.sap} · TOTVS ${record.totvs}`;
        } else {
          strong.textContent = `${record.code} · ${record.description}`;
          small.textContent = record.primary_route ? `${record.type} · roteiro ${record.primary_route.description}` : `${record.type} · sem roteiro principal`;
        }
        button.append(strong, small);
        button.addEventListener('click', () => selectResult(record));
        results.appendChild(button);
      });
      results.classList.remove('is-hidden');
      wrap.classList.add('is-open');
      input.setAttribute('aria-expanded', 'true');
      activeIndex = -1;
    };
    const performSearch = async (showAll = false) => {
      const query = input.value.trim();
      if (hidden && query !== selectedLabel) hidden.value = '';
      if (!showAll && query.length < 2) { controller?.abort(); close(); return; }
      const effectiveQuery = showAll ? '' : query;
      const cacheKey = effectiveQuery.toLocaleLowerCase('pt-BR');
      if (cache.has(cacheKey)) { render(cache.get(cacheKey)); return; }
      controller?.abort();
      controller = new AbortController();
      wrap.classList.add('is-loading');
      try {
        const response = await fetch(`${endpoint}?q=${encodeURIComponent(effectiveQuery)}`, {
          headers: {'X-Requested-With': 'XMLHttpRequest'},
          credentials: 'same-origin',
          signal: controller.signal,
        });
        if (!response.ok) throw new Error('Falha na busca');
        const payload = await response.json();
        const records = payload.results || [];
        cache.set(cacheKey, records);
        render(records);
      } catch (error) {
        if (error.name !== 'AbortError') close();
      } finally { wrap.classList.remove('is-loading'); }
    };
    const search = debounce(() => performSearch(false), 220);
    input.addEventListener('input', search);
    input.addEventListener('focus', () => performSearch(true));
    input.addEventListener('click', () => performSearch(true));
    input.addEventListener('keydown', (event) => {
      if (event.key === 'ArrowDown') { event.preventDefault(); activate(activeIndex + 1); }
      else if (event.key === 'ArrowUp') { event.preventDefault(); activate(activeIndex - 1); }
      else if (event.key === 'Enter' && activeIndex >= 0) { event.preventDefault(); options()[activeIndex]?.click(); }
      else if (event.key === 'Escape') close();
    });
    const eventRoot = wrap.closest('.page-content') || document;
    eventRoot.addEventListener('click', (event) => { if (!wrap.contains(event.target)) close(); });
  }

  function initAutocompletes(root = document) {
    $$('[data-route-autocomplete]', root).forEach((input) => initAutocomplete(input, 'route'));
    $$('[data-item-autocomplete]', root).forEach((input) => initAutocomplete(input, 'item'));
  }

  function initSearchableSelect(select) {
    if (select.multiple || select.size > 1 || select.dataset.noCombobox !== undefined || select.closest('.searchable-select')) return;
    const wrap = document.createElement('div');
    wrap.className = 'searchable-select';
    select.parentNode.insertBefore(wrap, select);
    wrap.appendChild(select);
    select.classList.add('native-select-accessible');
    const input = document.createElement('input');
    input.type = 'text';
    input.className = 'searchable-select-input';
    input.autocomplete = 'off';
    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-expanded', 'false');
    const componentRoot = select.closest('.page-content') || document;
    const relatedLabel = select.id ? componentRoot.querySelector(`label[for="${CSS.escape(select.id)}"]`) : null;
    input.setAttribute(
      'aria-label',
      select.getAttribute('aria-label') || relatedLabel?.textContent.trim() || 'Selecionar e pesquisar opção',
    );
    if (select.id) {
      input.id = `${select.id}Searchable`;
      if (relatedLabel) relatedLabel.htmlFor = input.id;
    }
    const arrow = document.createElement('span');
    arrow.className = 'searchable-select-arrow';
    arrow.setAttribute('aria-hidden', 'true');
    setIcon(arrow, 'chevron');
    const menu = document.createElement('div');
    menu.className = 'searchable-select-menu is-hidden';
    menu.setAttribute('role', 'listbox');
    wrap.append(input, arrow, menu);
    const records = () => Array.from(select.options).map((option) => ({option, value: option.value, label: option.textContent.trim()}));
    const selectedLabel = () => select.selectedOptions[0]?.textContent.trim() || '';
    const sync = () => { input.value = selectedLabel(); input.classList.toggle('is-placeholder', !select.value); };
    const close = () => { menu.classList.add('is-hidden'); wrap.classList.remove('is-open'); input.setAttribute('aria-expanded', 'false'); };
    const choose = (record) => {
      select.value = record.value;
      sync();
      close();
      select.dispatchEvent(new Event('change', {bubbles: true}));
    };
    const render = (query = '') => {
      const normalized = query.trim().toLocaleLowerCase('pt-BR');
      const matches = records().filter((record) => !normalized || record.label.toLocaleLowerCase('pt-BR').includes(normalized));
      menu.replaceChildren();
      matches.forEach((record) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'searchable-select-option';
        button.setAttribute('role', 'option');
        button.setAttribute('aria-selected', String(record.option.selected));
        button.textContent = record.label;
        button.addEventListener('mousedown', (event) => event.preventDefault());
        button.addEventListener('click', () => choose(record));
        menu.appendChild(button);
      });
      if (!matches.length) {
        const empty = document.createElement('div');
        empty.className = 'searchable-select-empty';
        empty.textContent = 'Nenhuma opção correspondente.';
        menu.appendChild(empty);
      }
      menu.classList.remove('is-hidden');
      wrap.classList.add('is-open');
      input.setAttribute('aria-expanded', 'true');
    };
    sync();
    input.addEventListener('focus', () => { input.select(); render(''); });
    input.addEventListener('click', () => render(''));
    input.addEventListener('input', () => render(input.value));
    input.addEventListener('keydown', (event) => {
      const options = $$('.searchable-select-option', menu);
      const active = options.findIndex((option) => option.classList.contains('active'));
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        if (!options.length) return;
        const delta = event.key === 'ArrowDown' ? 1 : -1;
        const next = (active + delta + options.length) % options.length;
        options.forEach((option, index) => option.classList.toggle('active', index === next));
        options[next].scrollIntoView({block: 'nearest'});
      } else if (event.key === 'Enter' && active >= 0) { event.preventDefault(); options[active].click(); }
      else if (event.key === 'Escape') { close(); sync(); }
    });
    bindPointerDismiss(wrap, () => { close(); sync(); });
    select.addEventListener('change', sync);
    const eventRoot = wrap.closest('.page-content') || document;
    eventRoot.addEventListener('click', (event) => { if (!wrap.contains(event.target)) { close(); sync(); } });
  }

  function initSearchableSelects(root = document) {
    $$('select.form-control, select.form-select, select[data-searchable-select]', root).forEach(initSearchableSelect);
  }

  function initMultiSelectFilters(root = document) {
    $$('[data-multi-select]', root).forEach((component) => {
      const trigger = $('.multi-select-trigger', component);
      const menu = $('.multi-select-menu', component);
      const checkboxes = $$('input[type="checkbox"]', component);
      const summary = $('[data-multi-summary]', trigger) || $('strong', trigger);
      const tags = $('[data-multi-tags]', trigger);
      const filterForm = component.closest('form[data-multi-auto-submit]');
      if (!trigger || !menu) return;
      const updateSummary = () => {
        const selected = checkboxes.filter((checkbox) => checkbox.checked);
        if (summary) summary.textContent = selected.length ? `${selected.length} unidade(s)` : 'Todas as fábricas';
        if (tags) {
          tags.replaceChildren(...selected.map((checkbox) => {
            const tag = document.createElement('span');
            tag.textContent = checkbox.dataset.factoryCode || checkbox.value;
            return tag;
          }));
        }
      };
      const close = () => {
        menu.hidden = true;
        component.classList.remove('is-open');
        trigger.setAttribute('aria-expanded', 'false');
      };
      const submitSelection = debounce(() => {
        if (!filterForm) return;
        close();
        filterForm.classList.add('is-filtering');
        filterForm.requestSubmit();
      }, 520);
      const selectionChanged = () => {
        updateSummary();
        submitSelection();
      };
      trigger.addEventListener('click', () => {
        const open = menu.hidden;
        menu.hidden = !open;
        component.classList.toggle('is-open', open);
        trigger.setAttribute('aria-expanded', String(open));
      });
      $('[data-multi-clear]', component)?.addEventListener('click', () => {
        checkboxes.forEach((checkbox) => { checkbox.checked = false; });
        selectionChanged();
      });
      checkboxes.forEach((checkbox) => checkbox.addEventListener('change', selectionChanged));
      const eventRoot = component.closest('.page-content') || document;
      eventRoot.addEventListener('click', (event) => { if (!component.contains(event.target)) close(); });
      component.addEventListener('keydown', (event) => { if (event.key === 'Escape') { close(); trigger.focus(); } });
      updateSummary();
    });
  }

 function initSessionHeartbeat() {
    const logoutForm = $('[data-session-heartbeat]');
    if (!logoutForm) return;
    const timeout = Math.max(60000, Number(logoutForm.dataset.sessionTimeout) || 1800000);
    const heartbeatUrl = logoutForm.dataset.sessionHeartbeatUrl;
    const loginUrl = logoutForm.dataset.sessionLoginUrl || '/accounts/login/';
    const sessionKey = `gestao_tempos:activity:${logoutForm.dataset.sessionUser || 'user'}:${logoutForm.dataset.sessionId || 'session'}`;
    const pingEvery = 5 * 60 * 1000;
    let lastActivity = Number(storage.get(sessionKey)) || Date.now();
    let lastPersistedAt = 0;
    let lastHeartbeatAt = 0;
    let heartbeatPending = false;
    let endingSession = false;

    if (!storage.get(sessionKey)) storage.set(sessionKey, String(lastActivity));

    const markActivity = () => {
      const now = Date.now();
      lastActivity = now;
      if (now - lastPersistedAt >= 5000) {
        storage.set(sessionKey, String(now));
        lastPersistedAt = now;
      }
    };
    const goToLogin = () => {
      if (endingSession) return;
      endingSession = true;
      storage.remove(sessionKey);
      const next = `${window.location.pathname}${window.location.search}`;
      window.location.assign(`${loginUrl}?next=${encodeURIComponent(next)}`);
    };
    const logout = () => {
      if (endingSession) return;
      endingSession = true;
      storage.remove(sessionKey);
      logoutForm.requestSubmit();
    };
    const heartbeat = async () => {
      if (!heartbeatUrl || heartbeatPending || endingSession) return;
      heartbeatPending = true;
      try {
        const response = await fetch(heartbeatUrl, {
          method: 'GET',
          credentials: 'same-origin',
          cache: 'no-store',
          headers: {'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'},
        });
        if (response.status === 401 || response.redirected) goToLogin();
        else if (response.ok) lastHeartbeatAt = Date.now();
      } catch (error) {
        // Uma falha de rede não encerra o trabalho; a expiração do servidor continua válida.
      } finally {
        heartbeatPending = false;
      }
    };
    const checkSession = () => {
      if (endingSession) return;
      const sharedActivity = Number(storage.get(sessionKey)) || 0;
      if (sharedActivity > lastActivity) lastActivity = sharedActivity;
      const now = Date.now();
      if (now - lastActivity >= timeout) {
        logout();
        return;
      }
      if (document.visibilityState === 'visible' && now - lastHeartbeatAt >= pingEvery) heartbeat();
    };

    ['pointerdown', 'pointermove', 'keydown', 'touchstart', 'scroll'].forEach((eventName) => {
      document.addEventListener(eventName, markActivity, {passive: true});
    });
    window.addEventListener('focus', checkSession);
    window.addEventListener('pageshow', checkSession);
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') checkSession();
    });
    window.addEventListener('storage', (event) => {
      if (event.key === scopedStorageKey(sessionKey) && event.newValue) checkSession();
    });
    window.setInterval(checkSession, 30000);
    checkSession();
  }

  function initMeasurementEditor(root = document) {
    const form = $('[data-measurement-form]', root);
    const editor = $('[data-measurement-editor]', root);
    if (!form || !editor) return;
    const rowsContainer = $('#measurementRows', root);
    const rowTemplate = $('#measurementRowTemplate', root);
    const substepTemplate = $('#substepRowTemplate', root);
    const addButton = $('#addMeasurementRow', root);
    const discardButton = $('#discardMeasurementDraft', root);
    const draftStatus = $('#draftStatus', root);
    const draftRestored = $('#draftRestored', root);
    const operationCount = $('#operationCount', root);
    const substepCount = $('#substepCount', root);
    const itemInput = $('[data-item-autocomplete]', form);
    const factoryInput = $('select[name="factory"]', form);
    const itemIdInput = $('input[name="item_id"]', form);
    const routeCard = $('#routeReferenceCard', root);
    const routeTitle = $('#routeReferenceTitle', root);
    const routeMeta = $('#routeReferenceMeta', root);
    const routeSelect = $('#routeComparisonSelect', root);
    const routeIdInput = $('input[name="comparison_route_id"]', form);
    const loadRouteButton = $('#loadRouteOperations', root);
    const draftEnabled = form.dataset.draftEnabled === 'true';
    const serverPosted = form.dataset.serverPosted === 'true';
    const draftKey = form.dataset.draftKey;
    let routeBlueprint = null;
    let blueprintController = null;
    let submitting = false;
    let tokenCounter = Date.now();

    const unitMinuteFactor = (unit) => ({SS: 1 / 60, MM: 1, HH: 60}[unit] || 1);
    const numeric = (value, fallback = 0) => {
      const parsed = Number(String(value ?? '').replace(',', '.'));
      return Number.isFinite(parsed) ? parsed : fallback;
    };
    const formatMinutesPerPiece = (minutes) => {
      if (!Number.isFinite(minutes)) return '—';
      return `${Math.round(minutes).toLocaleString('pt-BR')} min/pç`;
    };
    const secondsToMinutes = (seconds) => {
      const value = numeric(seconds, 0) / 60;
      return value ? String(Number(value.toFixed(9))) : '';
    };
    const newToken = () => { tokenCounter += 1; return `step-${tokenCounter.toString(36)}`; };
    const fieldValue = (row, name) => $(`[name="${name}"]`, row)?.value || '';
    const setFieldValue = (row, name, value) => {
      const control = $(`[name="${name}"]`, row);
      if (control && value !== undefined && value !== null) control.value = value;
    };

    const reindexSubsteps = (row) => {
      const token = row.dataset.stepToken;
      $$('.substep-row', row).forEach((substep, index) => {
        $('.substep-index', substep).textContent = String(index + 1).padStart(2, '0');
        $$('[data-substep-field], [name^="substep_"]', substep).forEach((control) => {
          const field = control.dataset.substepField || control.name.replace(/^substep_.+?_/, '').replace(/\[\]$/, '');
          control.dataset.substepField = field;
          control.name = `substep_${token}_${field}[]`;
        });
      });
      $('.substep-empty', row)?.classList.toggle('is-hidden', $$('.substep-row', row).length > 0);
    };
    const updateSummary = () => {
      const rows = $$('.step-row', rowsContainer);
      const substeps = $$('.substep-row', rowsContainer);
      if (operationCount) operationCount.textContent = `${rows.length} ${rows.length === 1 ? 'operação' : 'operações'}`;
      if (substepCount) substepCount.textContent = `${substeps.length} ${substeps.length === 1 ? 'microetapa' : 'microetapas'}`;
      rows.forEach((row) => {
        const code = fieldValue(row, 'step_operation_code[]') || 'nova';
        const title = fieldValue(row, 'step_standard_description[]') || 'Nova operação';
        const total = $$('.substep-row', row).length;
        $('.js-operation-label', row).textContent = code;
        $('.js-operation-title', row).textContent = title;
        $('.js-operation-meta', row).textContent = total ? `${total} microetapa${total === 1 ? '' : 's'} registrada${total === 1 ? '' : 's'}` : 'Configure o tempo macro e suas microetapas';
      });
    };
    const recalcRow = (row) => {
      const quantity = Math.max(numeric($('.js-qty', row)?.value, 1), 0.000001);
      const people = Math.max(numeric($('.js-people', row)?.value, 1), 0.000001);
      const time = Math.max(numeric($('.js-time', row)?.value, 0), 0);
      const unit = $('.js-unit', row)?.value || 'MM';
      const output = $('.js-row-total', row);
      if (output) {
        const computedMinutes = time * unitMinuteFactor(unit) * people / quantity;
        output.textContent = time ? formatMinutesPerPiece(computedMinutes) : '—';
        output.title = time ? 'Tempo homem normalizado em minutos por peça' : '';
      }
      updateSummary();
    };

    const addSubstep = (row, data = {}) => {
      const list = $('.substep-list', row);
      const fragment = substepTemplate.content.cloneNode(true);
      const substep = $('.substep-row', fragment);
      Object.entries(data).forEach(([field, value]) => {
        const control = $(`[data-substep-field="${field}"]`, substep);
        if (control && value !== undefined && value !== null) control.value = value;
      });
      list.appendChild(fragment);
      const added = $$('.substep-row', list).at(-1);
      if (!data.sequence) $('[data-substep-field="sequence"]', added).value = String($$('.substep-row', list).length * 10);
      $('.remove-substep', added).addEventListener('click', () => {
        added.remove(); reindexSubsteps(row); updateSummary(); scheduleDraftSave();
      });
      reindexSubsteps(row);
      updateSummary();
      return added;
    };
    const rowData = (row) => ({
      sequence: fieldValue(row, 'step_sequence[]'),
      operation_code: fieldValue(row, 'step_operation_code[]'),
      process_stage: fieldValue(row, 'step_process_stage[]'),
      standard_description: fieldValue(row, 'step_standard_description[]'),
      factory_description: fieldValue(row, 'step_factory_description[]'),
      quantity: fieldValue(row, 'step_quantity[]'),
      people: fieldValue(row, 'step_people[]'),
      time_value: fieldValue(row, 'step_time_value[]'),
      time_unit: fieldValue(row, 'step_time_unit[]'),
      machine_value: fieldValue(row, 'step_machine_value[]'),
      machine_unit: fieldValue(row, 'step_machine_unit[]'),
      notes: fieldValue(row, 'step_notes[]'),
      substeps: $$('.substep-row', row).map((substep) => ({
        sequence: $('[data-substep-field="sequence"]', substep)?.value || '',
        description: $('[data-substep-field="description"]', substep)?.value || '',
        time_value: $('[data-substep-field="time_value"]', substep)?.value || '',
        time_unit: $('[data-substep-field="time_unit"]', substep)?.value || 'MM',
        notes: $('[data-substep-field="notes"]', substep)?.value || '',
      })),
    });
    const setRowData = (row, data = {}) => {
      const mapping = {
        sequence: 'step_sequence[]', operation_code: 'step_operation_code[]', process_stage: 'step_process_stage[]',
        standard_description: 'step_standard_description[]', factory_description: 'step_factory_description[]',
        quantity: 'step_quantity[]', people: 'step_people[]', time_value: 'step_time_value[]',
        time_unit: 'step_time_unit[]', machine_value: 'step_machine_value[]', machine_unit: 'step_machine_unit[]', notes: 'step_notes[]',
      };
      Object.entries(mapping).forEach(([key, name]) => setFieldValue(row, name, data[key]));
      (data.substeps || []).forEach((substep) => addSubstep(row, substep));
      recalcRow(row);
    };

    const bindRow = (row) => {
      if (!row || row.dataset.bound === 'true') return;
      row.dataset.bound = 'true';
      let token = row.dataset.stepToken || $('input[name="step_token[]"]', row)?.value;
      if (!token) token = newToken();
      row.dataset.stepToken = token;
      $('input[name="step_token[]"]', row).value = token;
      $('.operation-toggle', row)?.addEventListener('click', (event) => {
        const open = event.currentTarget.getAttribute('aria-expanded') !== 'false';
        event.currentTarget.setAttribute('aria-expanded', String(!open));
        row.classList.toggle('is-collapsed', open);
      });
      $('.add-substep', row)?.addEventListener('click', () => {
        const added = addSubstep(row);
        $('[data-substep-field="description"]', added)?.focus();
        scheduleDraftSave();
      });
      $$('.substep-row', row).forEach((substep) => {
        $$('[name^="substep_"]', substep).forEach((control) => {
          const marker = control.name.match(/^substep_.+?_(sequence|description|time_value|time_unit|notes)\[\]$/);
          if (marker) control.dataset.substepField = marker[1];
        });
        $('.remove-substep', substep)?.addEventListener('click', () => {
          substep.remove(); reindexSubsteps(row); updateSummary(); scheduleDraftSave();
        });
      });
      reindexSubsteps(row);
      $$('.js-qty, .js-people, .js-time, .js-unit', row).forEach((control) => {
        control.addEventListener('input', () => recalcRow(row));
        control.addEventListener('change', () => recalcRow(row));
      });
      $$('input[name="step_operation_code[]"], input[name="step_standard_description[]"]', row).forEach((control) => control.addEventListener('input', updateSummary));
      $('.remove-step', row)?.addEventListener('click', () => {
        if ($$('.step-row', rowsContainer).length <= 1) {
          row.remove();
          addRow({sequence: '10', quantity: '1', people: '1', time_unit: 'MM', machine_unit: 'MM'});
        } else row.remove();
        updateSummary();
        scheduleDraftSave();
      });
      recalcRow(row);
    };
    const addRow = (data = {}) => {
      rowsContainer.appendChild(rowTemplate.content.cloneNode(true));
      const row = $$('.step-row', rowsContainer).at(-1);
      bindRow(row);
      setRowData(row, data);
      return row;
    };
    const isPristine = () => {
      const rows = $$('.step-row', rowsContainer);
      if (rows.length !== 1) return false;
      const data = rowData(rows[0]);
      return !data.operation_code && !data.process_stage && !data.standard_description && !data.factory_description && !data.time_value && !data.notes && !data.substeps.length;
    };

    const applyBlueprint = () => {
      if (!routeBlueprint?.operations?.length) return;
      rowsContainer.replaceChildren();
      routeBlueprint.operations.forEach((operation, index) => {
        const numericCode = Number.parseInt(operation.code, 10);
        addRow({
          sequence: String(Number.isFinite(numericCode) && numericCode > 0 ? numericCode : (index + 1) * 10),
          operation_code: operation.code,
          process_stage: operation.machine_group || 'Operação',
          standard_description: operation.description,
          factory_description: '', quantity: '1', people: '1',
          time_value: secondsToMinutes(operation.labor_seconds), time_unit: 'MM',
          machine_value: secondsToMinutes(operation.machine_seconds), machine_unit: 'MM',
          notes: 'Macrooperação carregada do roteiro selecionado para orientação da aferição.', substeps: [],
        });
      });
      routeCard?.classList.add('is-loaded');
      if (routeMeta) routeMeta.textContent = `${routeBlueprint.operations.length} operações carregadas. O cálculo permanece normalizado em minutos.`;
      updateSummary();
      scheduleDraftSave();
    };
    const showBlueprint = (payload) => {
      routeBlueprint = payload;
      routeCard?.classList.remove('is-hidden', 'is-error', 'is-loaded');
      if (routeSelect) {
        routeSelect.replaceChildren();
        (payload.routes || []).forEach((route) => {
          const option = document.createElement('option');
          option.value = String(route.id);
          option.textContent = `${route.description} · SAP ${route.sap} · TOTVS ${route.totvs}${route.is_primary ? ' · principal' : ''}`;
          routeSelect.appendChild(option);
        });
      }
      if (!payload.route) {
        routeCard?.classList.add('is-error');
        if (routeTitle) routeTitle.textContent = 'Material sem roteiro associado';
        if (routeMeta) routeMeta.textContent = 'Associe um roteiro ao material para habilitar o carregamento automático.';
        if (routeSelect) routeSelect.disabled = true;
        if (routeIdInput) routeIdInput.value = '';
        if (loadRouteButton) loadRouteButton.disabled = true;
        return;
      }
      if (routeSelect) {
        routeSelect.disabled = false;
        routeSelect.value = String(payload.route.id);
      }
      if (routeIdInput) routeIdInput.value = String(payload.route.id);
      if (routeTitle) routeTitle.textContent = payload.route.description;
      if (routeMeta) routeMeta.textContent = `SAP ${payload.route.sap} · TOTVS ${payload.route.totvs} · ${payload.operations.length} operações disponíveis.`;
      if (loadRouteButton) loadRouteButton.disabled = !payload.operations.length;
    };
    const fetchBlueprint = async (itemId, autoApply = false, selectedRouteId = '') => {
      if (!itemId) { routeBlueprint = null; routeCard?.classList.add('is-hidden'); return; }
      blueprintController?.abort();
      blueprintController = new AbortController();
      routeCard?.classList.remove('is-hidden', 'is-error');
      routeCard?.classList.add('is-loading');
      if (routeTitle) routeTitle.textContent = 'Carregando roteiro…';
      if (routeMeta) routeMeta.textContent = 'Consultando operações do material selecionado.';
      try {
        const parameters = new URLSearchParams();
        if (selectedRouteId) parameters.set('route', selectedRouteId);
        if (factoryInput?.value) parameters.set('factory', factoryInput.value);
        const routeQuery = parameters.size ? `?${parameters}` : '';
        const response = await fetch(`/api/itens/${encodeURIComponent(itemId)}/roteiro-padrao/${routeQuery}`, {
          headers: {'X-Requested-With': 'XMLHttpRequest'}, credentials: 'same-origin', signal: blueprintController.signal,
        });
        if (!response.ok) throw new Error('Falha ao consultar o roteiro principal.');
        const payload = await response.json();
        showBlueprint(payload);
        if (autoApply && payload.operations.length && isPristine()) applyBlueprint();
      } catch (error) {
        if (error.name === 'AbortError') return;
        routeBlueprint = null;
        routeCard?.classList.add('is-error');
        if (routeTitle) routeTitle.textContent = 'Não foi possível carregar o roteiro';
        if (routeMeta) routeMeta.textContent = 'A aferição manual continua disponível. Tente novamente em instantes.';
      } finally { routeCard?.classList.remove('is-loading'); }
    };

    const controlValue = (control) => control.type === 'checkbox' ? control.checked : control.value;
    const setControlValue = (control, value) => {
      if (control.type === 'checkbox') control.checked = Boolean(value);
      else if (value !== undefined && value !== null) control.value = value;
    };
    const snapshot = () => {
      const header = {};
      $$('[name]', form).forEach((control) => {
        if (control.closest('.step-row') || control.name === 'csrfmiddlewaretoken' || control.type === 'submit' || control.type === 'file') return;
        header[control.name] = controlValue(control);
      });
      return {version: 2, savedAt: new Date().toISOString(), header, steps: $$('.step-row', rowsContainer).map(rowData)};
    };
    const showSavedStatus = (savedAt) => {
      if (!draftStatus) return;
      const time = new Date(savedAt).toLocaleTimeString('pt-BR', {hour: '2-digit', minute: '2-digit'});
      draftStatus.textContent = `Rascunho salvo neste navegador às ${time}.`;
    };
    const saveDraft = () => {
      if (!draftEnabled || !draftKey || submitting) return;
      const data = snapshot();
      if (storage.set(draftKey, JSON.stringify(data))) showSavedStatus(data.savedAt);
      else if (draftStatus) draftStatus.textContent = 'O navegador bloqueou o rascunho local. Salve a aferição antes de sair.';
    };
    const scheduleDraftSave = debounce(saveDraft, 240);
    const restoreDraft = () => {
      if (!draftEnabled || serverPosted || !draftKey) return false;
      const serialized = storage.get(draftKey);
      if (!serialized) return false;
      try {
        const data = JSON.parse(serialized);
        if (data.version !== 2 || !data.header || !Array.isArray(data.steps)) return false;
        $$('[name]', form).forEach((control) => {
          if (control.closest('.step-row') || control.name === 'csrfmiddlewaretoken') return;
          if (Object.prototype.hasOwnProperty.call(data.header, control.name)) {
            setControlValue(control, data.header[control.name]);
            if (control.tagName === 'SELECT') control.dispatchEvent(new Event('change', {bubbles: false}));
          }
        });
        rowsContainer.replaceChildren();
        data.steps.forEach((step) => addRow(step));
        if (!data.steps.length) addRow({sequence: '10', quantity: '1', people: '1', time_unit: 'MM'});
        draftRestored?.classList.remove('is-hidden');
        showSavedStatus(data.savedAt);
        return true;
      } catch (error) { storage.remove(draftKey); return false; }
    };

    $$('.step-row', rowsContainer).forEach(bindRow);
    const restored = restoreDraft();
    if (!$('.step-row', rowsContainer)) addRow({sequence: '10', quantity: '1', people: '1', time_unit: 'MM'});
    updateSummary();
    itemInput?.addEventListener('item:selected', (event) => {
      const suggestedRouteId = event.detail.primary_route?.id || '';
      if (routeIdInput) routeIdInput.value = suggestedRouteId;
      fetchBlueprint(event.detail.id, true, suggestedRouteId);
    });
    itemInput?.addEventListener('input', () => {
      if (!itemIdInput?.value) {
        routeBlueprint = null;
        if (routeIdInput) routeIdInput.value = '';
        routeCard?.classList.add('is-hidden');
      }
    });
    routeSelect?.addEventListener('change', () => {
      if (routeIdInput) routeIdInput.value = routeSelect.value;
      if (itemIdInput?.value && routeSelect.value) {
        fetchBlueprint(itemIdInput.value, false, routeSelect.value);
      }
      scheduleDraftSave();
    });
    factoryInput?.addEventListener('change', () => {
      if (itemIdInput?.value) fetchBlueprint(itemIdInput.value, false, routeIdInput?.value || '');
    });
    loadRouteButton?.addEventListener('click', async () => {
      if (!routeBlueprint?.operations?.length) return;
      if (!isPristine() && !await openAppDialog(
        'As operações preenchidas serão substituídas pelas operações do roteiro selecionado. O cabeçalho da aferição será preservado.',
        {title: 'Carregar operações do roteiro?', acceptLabel: 'Substituir operações'},
      )) return;
      applyBlueprint();
    });
    if (itemIdInput?.value) fetchBlueprint(
      itemIdInput.value,
      !restored && isPristine(),
      routeIdInput?.value || '',
    );
    addButton?.addEventListener('click', () => {
      const sequences = $$('.step-row', rowsContainer).map((row) => numeric(fieldValue(row, 'step_sequence[]'), 0));
      const nextSequence = sequences.length ? Math.max(...sequences) + 10 : 10;
      const added = addRow({sequence: String(nextSequence), quantity: '1', people: '1', time_unit: 'MM', machine_unit: 'MM'});
      $('input[name="step_process_stage[]"]', added)?.focus();
      scheduleDraftSave();
    });
    form.addEventListener('input', scheduleDraftSave);
    form.addEventListener('change', scheduleDraftSave);
    form.addEventListener('submit', () => { submitting = true; if (draftEnabled && draftKey) storage.remove(draftKey); });
    const saveBeforeUnload = () => { if (!submitting) saveDraft(); };
    window.addEventListener('beforeunload', saveBeforeUnload);
    const pageContent = form.closest('.page-content');
    const releaseEditor = (event) => {
      if (event.detail?.content !== pageContent) return;
      saveBeforeUnload();
      window.removeEventListener('beforeunload', saveBeforeUnload);
      document.removeEventListener('app:page-evicted', releaseEditor);
    };
    document.addEventListener('app:page-evicted', releaseEditor);
    discardButton?.addEventListener('click', async () => {
      if (!await openAppDialog(
        'Todos os dados deste rascunho local serão removidos deste navegador. Registros já salvos no sistema não serão afetados.',
        {title: 'Descartar rascunho?', acceptLabel: 'Descartar rascunho', danger: true},
      )) return;
      storage.remove(draftKey);
      window.location.reload();
    });
    if (draftEnabled && serverPosted) saveDraft();
  }

  function initLoginSubmission() {
    const form = $('[data-login-form]');
    if (!form) return;
    const button = $('[data-login-submit]', form);
    const label = $('[data-login-label]', form);
    if (!button || !label) return;
    const idleLabel = label.textContent;
    let submitting = false;

    form.addEventListener('submit', (event) => {
      if (event.defaultPrevented) return;
      if (submitting) {
        event.preventDefault();
        return;
      }
      submitting = true;
      form.setAttribute('aria-busy', 'true');
      button.disabled = true;
      label.textContent = 'Entrando…';
      // Keep the native POST immediate; no timer, overlay or extra request.
    });
    window.addEventListener('pageshow', () => {
      submitting = false;
      form.removeAttribute('aria-busy');
      button.disabled = false;
      label.textContent = idleLabel;
    });
  }

  function initImportSubmission(root = document) {
    $$('form[data-import-form]', root).forEach((form) => {
      const button = $('[data-import-submit]', form);
      form.addEventListener('submit', () => {
        form.classList.add('is-processing');
        form.setAttribute('aria-busy', 'true');
        if (button) {
          button.disabled = true;
          button.textContent = 'Validando e importando…';
        }
      });
    });
  }

  function initPageScope(root = document) {
    if (root instanceof HTMLElement && root.dataset.pageInitialized === 'true') return;
    if (root instanceof HTMLElement) root.dataset.pageInitialized = 'true';
    initFeedback(root);
    initLiveFilters(root);
    initVoiceSearch(root);
    initDashboardSearch(root);
    initDashboardFeeds(root);
    initScatterTooltip(root);
    initHeatmapScrollSync(root);
    initAutocompletes(root);
    initSearchableSelects(root);
    initMultiSelectFilters(root);
    initMeasurementEditor(root);
    initImportSubmission(root);
    initUserAccessForms(root);
  }

  initAppDialog();
  initTheme();
  initPrecisionClock();
  initFullscreen();
  initSidebar();
  initSessionHeartbeat();
  initNavCounters();
  initSystemAssistant();
  initSmoothNavigation();
  initLoginSubmission();
  initPageScope($('.page-content') || document);
})();
