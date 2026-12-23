(() => {
  'use strict';

  const ICONS = {
    overview: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>',
    monthly: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 3v4M16 3v4M3 10h18M7 15h3M14 15h3M7 18h3"/></svg>',
    charge: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2 4.5 13.5H11L10 22l8.5-11.5H12L13 2Z"/></svg>',
    data: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/></svg>',
    settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h9M17 7h3M4 17h3M11 17h9M4 12h3M11 12h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="7" cy="17" r="2"/></svg>',
    menu: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    refresh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11a8 8 0 0 0-14.8-4.4L4 8M4 4v4h4M4 13a8 8 0 0 0 14.8 4.4L20 16M20 20v-4h-4"/></svg>',
    edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m4 20 4.2-1 10.5-10.5a2.1 2.1 0 0 0-3-3L5.2 16 4 20Z"/><path d="m14.5 6.5 3 3"/></svg>',
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="m8 12 2.6 2.7L16 9"/></svg>',
    alert: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 4.2 2.6 17.5A2 2 0 0 0 4.3 20h15.4a2 2 0 0 0 1.7-2.5L13.7 4.2a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 16h.01"/></svg>',
    close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="m6 6 12 12M18 6 6 18"/></svg>',
    upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V4M7 9l5-5 5 5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg>',
    download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v12M7 11l5 5 5-5M4 20h16"/></svg>',
    key: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="15" r="4"/><path d="m11 12 8-8M16 7l3 3M14 9l2 2"/></svg>',
    shield: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 5 6v5c0 4.3 2.8 7.7 7 10 4.2-2.3 7-5.7 7-10V6l-7-3Z"/><path d="m9 12 2 2 4-4"/></svg>',
    car: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m5 11 1.6-4.5A2 2 0 0 1 8.5 5h7a2 2 0 0 1 1.9 1.5L19 11"/><path d="M4 11h16a2 2 0 0 1 2 2v4h-2M2 17v-4a2 2 0 0 1 2-2M6 17h12"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/></svg>',
    road: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 21 8 3M20 21 16 3M12 4v3M12 11v3M12 18v3"/></svg>',
    battery: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="7" width="16" height="10" rx="3"/><path d="M21 10v4M7 11v2M11 10v4"/></svg>',
    bolt: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2 4.5 13.5H11L10 22l8.5-11.5H12L13 2Z"/></svg>',
    logout: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h3M15 8l4 4-4 4M19 12H9"/></svg>',
    trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M6 7l1 13h10l1-13M10 11v5M14 11v5"/></svg>',
    clock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    file: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9l-6-6Z"/><path d="M14 3v6h6M8 14h8M8 17h5"/></svg>',
    arrow: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M14 7l5 5-5 5"/></svg>',
    link: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.5.5l2-2a5 5 0 0 0-7-7l-1.1 1.1M14 11a5 5 0 0 0-7.5-.5l-2 2a5 5 0 0 0 7 7l1.1-1.1"/></svg>',
  };

  const VIEW_META = {
    overview: { title: '总览', eyebrow: 'DASHBOARD' },
    monthly: { title: '月度账本', eyebrow: 'MONTHLY LEDGER' },
    charges: { title: '充电记录', eyebrow: 'CHARGING LOG' },
    data: { title: '数据源', eyebrow: 'DATA & SYNC' },
    settings: { title: '设置', eyebrow: 'VEHICLE & ACCOUNT' },
  };

  const state = {
    overview: null,
    settings: null,
    dataSource: null,
    view: 'overview',
    selectedMonth: null,
    authTab: 'password',
    syncing: false,
    socRefreshing: false,
    syncRun: null,
    syncRunId: null,
    syncTimer: null,
    smsChallenge: null,
    initialized: false,
  };

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  function icon(name, cls = '') {
    const inner = ICONS[name] || ICONS.info;
    return cls ? `<span class="${cls}">${inner}</span>` : inner;
  }

  function escapeHtml(value) {
    // Use regex replacements rather than replaceAll so older Android WebViews
    // (e.g. Chrome 83 shipped with some Android 11 images) can still render.
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function num(value, digits = 1) {
    if (value === null || value === undefined || value === '' || Number.isNaN(Number(value))) return '—';
    return Number(value).toLocaleString('zh-CN', {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    });
  }

  function rawNum(value, fallback = 0) {
    const parsed = Number(String(value == null ? '' : value).replace(/,/g, '').trim());
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function fmtTime(value) {
    if (!value) return '—';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toLocaleString('zh-CN', {
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', hour12: false,
    });
  }

  function fmtShortTime(value) {
    if (!value) return '—';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toLocaleString('zh-CN', {
      month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false,
    });
  }

  function sourceLabel(source) {
    return ({
      api: '接口合计', manual: '手动校准', soc_x_capacity: 'SOC × 容量',
      api_soc_x_capacity: '接口 SOC × 容量',
      direct: '直接录入', aggregate: '官方累计', monthly_sum: '月度合计',
      none: '未取得', csv: 'CSV 导入',
    })[source] || source || '—';
  }

  function platformLabel(platform) {
    return ({ new: '新平台（L / i / X）', legacy: 'M 系（理想 ONE 等）', auto: '自动判断' })[platform] || platform;
  }

  function emptyState(title, text, action = '') {
    return `<div class="empty-state">
      <div class="empty-icon">${icon('data')}</div>
      <strong>${escapeHtml(title)}</strong>
      <p>${escapeHtml(text)}</p>
      ${action}
    </div>`;
  }

  async function api(path, options = {}) {
    const init = { method: options.method || 'GET', headers: {} };
    if (options.formData) {
      init.body = options.formData;
    } else if (options.body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(options.body);
    }
    let response;
    try {
      response = await fetch(path, init);
    } catch (error) {
      const wrapped = new Error('无法连接本地服务，请确认终端中的程序仍在运行');
      wrapped.code = 'network';
      throw wrapped;
    }
    let data = null;
    try { data = await response.json(); } catch (_) { /* non-JSON */ }
    if (!response.ok || (data && data.ok === false)) {
      const error = new Error((data && (data.error || data.message)) || `请求失败（HTTP ${response.status}）`);
      error.code = data && data.code;
      throw error;
    }
    return data || {};
  }

  // ------------------------------------------------------------------ toast
  function toast(message, type = 'ok') {
    const stack = $('#toastStack');
    if (!stack) return;
    const el = document.createElement('div');
    el.className = `toast${type === 'error' ? ' is-error' : ''}`;
    el.innerHTML = `${icon(type === 'error' ? 'alert' : 'check')}<span>${escapeHtml(message)}</span>`;
    stack.appendChild(el);
    window.setTimeout(() => {
      el.classList.add('is-out');
      window.setTimeout(() => el.remove(), 240);
    }, type === 'error' ? 5200 : 3600);
  }

  function setBusy(button, busy, label) {
    if (!button) return;
    if (busy) {
      if (!button.dataset.originalHtml) button.dataset.originalHtml = button.innerHTML;
      button.disabled = true;
      button.classList.add('is-loading');
      button.innerHTML = `${icon('refresh', 'btn-icon')}<span>${escapeHtml(label || '处理中…')}</span>`;
    } else {
      button.disabled = false;
      button.classList.remove('is-loading');
      if (button.dataset.originalHtml) {
        button.innerHTML = button.dataset.originalHtml;
        delete button.dataset.originalHtml;
      }
    }
  }

  async function withBusy(button, task, label) {
    setBusy(button, true, label);
    try {
      return await task();
    } finally {
      setBusy(button, false);
    }
  }

  // ------------------------------------------------------------------ modals
  function openModal(html, extraClass = '') {
    const root = $('#modalRoot');
    root.innerHTML = `<div class="modal-backdrop" data-modal-backdrop>
      <div class="modal ${extraClass}" role="dialog" aria-modal="true">${html}</div>
    </div>`;
    document.body.style.overflow = 'hidden';
    const close = $('[data-action="close-modal"]', root);
    if (close) window.setTimeout(() => close.focus(), 20);
  }

  function closeModal() {
    const sms = state.smsChallenge;
    if (sms && sms.id) {
      window.clearTimeout(sms.timer);
      state.smsChallenge = null;
      // Fire-and-forget cleanup: the server drops the in-memory password.
      fetch('/api/auth/sms/cancel', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ challenge_id: sms.id }),
        keepalive: true,
      }).catch(() => {});
    }
    $('#modalRoot').innerHTML = '';
    document.body.style.overflow = '';
    state.pendingConfirm = null;
  }

  function modalHead(title, subtitle = '') {
    return `<div class="modal-head">
      <div><h3>${escapeHtml(title)}</h3>${subtitle ? `<p>${escapeHtml(subtitle)}</p>` : ''}</div>
      <button class="modal-close" type="button" data-action="close-modal" aria-label="关闭">${icon('close')}</button>
    </div>`;
  }

  function confirmModal({ title, message, confirmText = '确认', danger = false, onConfirm }) {
    state.pendingConfirm = onConfirm;
    openModal(`${modalHead(title, message)}
      <div class="modal-actions">
        <button class="btn" type="button" data-action="close-modal">取消</button>
        <button class="btn ${danger ? 'btn-danger' : 'btn-primary'}" type="button" data-action="confirm-modal">${escapeHtml(confirmText)}</button>
      </div>`, 'modal-sm');
  }

  // ------------------------------------------------------------------ topbar / sync
  function updateTopbar() {
    const overview = state.overview;
    const pill = $('#connectionPill');
    const text = $('#connectionText');
    const syncButton = $('#syncButton');
    const syncText = $('#syncButtonText');
    if (!pill || !text) return;

    pill.classList.remove('is-online', 'is-demo', 'is-working');
    if (state.syncing) {
      pill.classList.add('is-working');
      text.textContent = `同步中 ${state.syncRun && Number.isFinite(Number(state.syncRun.progress)) ? `${state.syncRun.progress}%` : '…'}`;
    } else if (overview && overview.mode === 'demo') {
      pill.classList.add('is-demo');
      text.textContent = '演示数据';
    } else if (overview && overview.connection && overview.connection.ready) {
      pill.classList.add('is-online');
      text.textContent = `已连接 · ${overview.connection.account_label || '理想账号'}`;
    } else {
      text.textContent = '未连接';
    }
    if (syncButton) {
      syncButton.disabled = state.syncing;
      syncButton.classList.toggle('is-loading', state.syncing);
      syncButton.title = overview && overview.mode === 'demo' ? '演示模式不支持同步，请先填写真实 VIN' : '从理想 App 接口同步里程与充电记录';
    }
    if (syncText) {
      const demo = overview && overview.mode === 'demo';
      syncText.textContent = state.syncing
        ? `同步中 ${state.syncRun && state.syncRun.progress != null ? `${state.syncRun.progress}%` : '…'}`
        : (demo ? '退出演示后同步' : '同步车辆数据');
    }
    updateSyncProgress(state.syncRun);
  }

  function syncProgressInner(run) {
    if (!state.syncing || !run) return '';
    const pct = Math.max(0, Math.min(100, Number(run.progress) || 0));
    return `<div class="row-between"><strong class="small">正在同步车辆数据</strong><span class="small muted">${pct}%</span></div>
      <div class="progress-track"><span style="width:${pct}%"></span></div>
      <div class="progress-row"><span>${escapeHtml(run.step || '准备同步…')}</span><span>请保持程序运行</span></div>`;
  }

  function updateSyncProgress(run) {
    const box = $('#syncProgress');
    const fill = $('#syncProgressFill');
    if (box && fill) {
      box.hidden = !state.syncing;
      const pct = Math.max(0, Math.min(100, Number(run && run.progress) || 0));
      fill.style.width = `${state.syncing ? pct : 0}%`;
    }
    const slot = $('#dataSyncProgress');
    if (slot) {
      slot.innerHTML = state.syncing ? `<div class="data-progress-card card">${syncProgressInner(run)}</div>` : '';
    }
  }

  function schedulePoll(delay = 900) {
    window.clearTimeout(state.syncTimer);
    state.syncTimer = window.setTimeout(() => pollSync(), delay);
  }

  async function pollSync() {
    try {
      const data = await api(`/api/sync/status${state.syncRunId ? `?id=${encodeURIComponent(state.syncRunId)}` : ''}`);
      const run = data.run;
      state.syncRun = run;
      const running = Boolean(data.running) || (run && run.status === 'running');
      if (running) {
        state.syncing = true;
        if (run && run.id) state.syncRunId = run.id;
        updateTopbar();
        schedulePoll(800);
        return;
      }
      const wasSyncing = state.syncing;
      state.syncing = false;
      state.syncRunId = null;
      updateTopbar();
      if (wasSyncing && run) {
        if (run.status === 'success') toast('同步完成，账本已更新');
        else if (run.status === 'error') toast(`同步失败：${run.message || '未知错误'}`, 'error');
        await loadOverview();
        if (state.view === 'data') await loadDataSource();
        if (state.view === 'settings') await loadSettings();
      }
    } catch (_) {
      if (state.syncing) schedulePoll(2500);
    }
  }

  async function initSyncState() {
    try {
      const data = await api('/api/sync/status');
      if (data.run && data.run.status === 'running') {
        state.syncing = true;
        state.syncRun = data.run;
        state.syncRunId = data.run.id;
        updateTopbar();
        schedulePoll(600);
      } else {
        state.syncRun = data.run || null;
        updateTopbar();
      }
    } catch (_) { updateTopbar(); }
  }

  async function startSync() {
    if (state.syncing) return;
    const ov = state.overview;
    if (!ov) {
      toast('正在读取车辆状态，请稍后再试', 'error');
      return;
    }
    if (ov.mode === 'demo') {
      toast('当前是演示数据，请先在设置中填写真实 VIN');
      await navigate('settings');
      return;
    }
    if (!ov.vehicle || !ov.vehicle.vin_masked) {
      toast('请先填写 17 位车辆 VIN', 'error');
      await navigate('settings');
      return;
    }
    if (!ov.connection || !ov.connection.ready) {
      toast('请先登录理想账号，或导入访问令牌', 'error');
      await navigate('settings');
      return;
    }
    // mode==='empty' only means no rows have been synced yet; it must not block
    // the first sync when VIN and account are already configured.
    try {
      const data = await api('/api/sync', { method: 'POST' });
      state.syncing = true;
      state.syncRun = data.run || { status: 'running', progress: 0, step: '准备同步' };
      state.syncRunId = state.syncRun.id || null;
      updateTopbar();
      toast('已开始同步，可离开本页继续使用');
      schedulePoll(500);
    } catch (error) {
      toast(error.message, 'error');
      if (['auth_required', 'missing_vin', 'reauth_required'].includes(error.code)) await navigate('settings');
    }
  }

  async function refreshSoc({ silent = false } = {}) {
    const ov = state.overview;
    if (!ov || ov.mode === 'demo' || !ov.connection || !ov.connection.ready
        || !ov.vehicle || !ov.vehicle.vin_masked) {
      if (!silent) toast('请先连接真实车辆与账号', 'error');
      return;
    }
    if (state.socRefreshing) return;
    state.socRefreshing = true;
    const button = $('[data-action="refresh-soc"]');
    if (button) { button.disabled = true; button.textContent = '读取中…'; }
    try {
      const data = await api('/api/battery/refresh', { method: 'POST' });
      if (data.ok && data.overview) {
        state.overview = data.overview;
        updateTopbar();
        if (state.view === 'settings') {
          const active = document.activeElement;
          const editing = active && active.closest && active.closest('#batteryForm');
          if (!editing) await loadSettings();
        } else {
          renderCurrent();
        }
        if (!silent) {
          toast(`已从车辆接口读取 SOC ${num(data.soc_pct, 0)}%`);
        }
      } else if (!silent) {
        toast(data.error || 'SOC 读取失败', 'error');
      }
    } catch (error) {
      if (!silent) toast(error.message, 'error');
    } finally {
      state.socRefreshing = false;
      const current = $('[data-action="refresh-soc"]');
      if (current) { current.disabled = false; current.textContent = '刷新 SOC'; }
    }
  }

  // ------------------------------------------------------------------ data load / navigation
  async function loadOverview() {
    const data = await api('/api/overview');
    state.overview = data;
    if (!state.selectedMonth && data.monthly && data.monthly.length) {
      state.selectedMonth = data.monthly[data.monthly.length - 1].label;
    }
    if (state.selectedMonth && data.monthly && !data.monthly.some((m) => m.label === state.selectedMonth)) {
      state.selectedMonth = data.monthly.length ? data.monthly[data.monthly.length - 1].label : null;
    }
    updateTopbar();
    if (['overview', 'monthly', 'charges'].includes(state.view)) renderCurrent();
  }

  async function loadSettings() {
    const data = await api('/api/settings');
    state.settings = data;
    if (state.view === 'settings') renderSettings();
  }

  async function loadDataSource() {
    const data = await api('/api/data-source');
    state.dataSource = data;
    if (state.view === 'data') renderData();
  }

  async function navigate(view) {
    if (!VIEW_META[view]) view = 'overview';
    state.view = view;
    history.replaceState(null, '', `#${view}`);
    $$('.nav-item').forEach((item) => item.classList.toggle('is-active', item.dataset.view === view));
    $$('[data-view-panel]').forEach((panel) => { panel.hidden = panel.dataset.viewPanel !== view; });
    $('#pageTitle').textContent = VIEW_META[view].title;
    $('#pageEyebrow').textContent = VIEW_META[view].eyebrow;
    closeSidebar();
    try {
      if (view === 'settings') {
        if (!state.overview) await loadOverview();
        await loadSettings();
      } else if (view === 'data') {
        if (!state.overview) await loadOverview();
        await loadDataSource();
      } else {
        if (!state.overview) await loadOverview();
        renderCurrent();
      }
      // Scroll to the document top, not to #mainContent: the sticky topbar
      // would otherwise cover the first ~70px of the new view on mobile.
      // Temporarily disable CSS smooth scrolling so touch/WebView switches
      // land at the top immediately instead of animating for over a second.
      const root = document.documentElement;
      const previousScrollBehavior = root.style.scrollBehavior;
      root.style.scrollBehavior = 'auto';
      window.scrollTo(0, 0);
      root.style.scrollBehavior = previousScrollBehavior;
    } catch (error) {
      toast(error.message, 'error');
    }
  }

  function renderCurrent() {
    if (state.view === 'overview') renderOverview();
    else if (state.view === 'monthly') renderMonthly();
    else if (state.view === 'charges') renderCharges();
  }

  function openSidebar() {
    $('#sidebar').classList.add('is-open');
    $('#sidebarScrim').classList.add('is-open');
  }
  function closeSidebar() {
    $('#sidebar').classList.remove('is-open');
    $('#sidebarScrim').classList.remove('is-open');
  }

  // ------------------------------------------------------------------ chart helpers
  function niceCeil(value) {
    if (!Number.isFinite(value) || value <= 0) return 1;
    const exponent = Math.floor(Math.log10(value));
    const fraction = value / 10 ** exponent;
    let nice;
    if (fraction <= 1) nice = 1;
    else if (fraction <= 2) nice = 2;
    else if (fraction <= 2.5) nice = 2.5;
    else if (fraction <= 5) nice = 5;
    else nice = 10;
    return nice * 10 ** exponent;
  }

  function linePath(points) {
    if (!points.length) return '';
    return points.map((point, index) => `${index === 0 ? 'M' : 'L'}${point[0].toFixed(1)},${point[1].toFixed(1)}`).join(' ');
  }

  function renderMonthlyComboChart(rows) {
    if (!rows || !rows.length) return '';
    const chartRows = rows.slice(-12);
    const width = 860, height = 306;
    const margin = { left: 48, right: 52, top: 18, bottom: 34 };
    const plotW = width - margin.left - margin.right;
    const plotH = height - margin.top - margin.bottom;
    const maxCharge = niceCeil(Math.max(...chartRows.map((r) => Number(r.charge_kwh) || 0), 1));
    const maxKm = niceCeil(Math.max(...chartRows.map((r) => Number(r.mileage_km) || 0), 1));
    const band = plotW / chartRows.length;
    const barW = Math.min(28, band * 0.40);
    const x = (i) => margin.left + band * (i + 0.5);
    const yL = (v) => margin.top + plotH - (Number(v) || 0) / maxCharge * plotH;
    const yR = (v) => margin.top + plotH - (Number(v) || 0) / maxKm * plotH;

    let svg = `<defs>
      <linearGradient id="chargeBarGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#b9eb3a"/><stop offset="100%" stop-color="#84b91c"/>
      </linearGradient>
    </defs>`;
    for (let i = 0; i <= 4; i += 1) {
      const y = margin.top + plotH - (plotH / 4) * i;
      const leftVal = Math.round((maxCharge / 4) * i);
      const rightVal = Math.round((maxKm / 4) * i);
      svg += `<line class="chart-grid" x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}"/>`;
      svg += `<text class="chart-axis" x="${margin.left - 8}" y="${y + 4}" text-anchor="end">${leftVal}</text>`;
      svg += `<text class="chart-axis" x="${width - margin.right + 8}" y="${y + 4}" text-anchor="start">${rightVal}</text>`;
    }
    const points = [];
    chartRows.forEach((row, i) => {
      const cx = x(i);
      const charge = Number(row.charge_kwh) || 0;
      const km = Number(row.mileage_km) || 0;
      const top = yL(charge);
      const barH = Math.max(0, margin.top + plotH - top);
      svg += `<g><title>${escapeHtml(row.label)}：充电 ${num(charge, 1)} kWh，里程 ${num(km, 1)} km</title>
        <rect class="chart-bar-charge" x="${cx - barW / 2}" y="${top}" width="${barW}" height="${barH}" rx="6"/>
      </g>`;
      points.push([cx, yR(km)]);
      svg += `<text class="chart-axis" x="${cx}" y="${height - 11}" text-anchor="middle">${row.month}月</text>`;
    });
    svg += `<path class="chart-line-km" d="${linePath(points)}"/>`;
    points.forEach((point, i) => {
      const row = chartRows[i];
      svg += `<g><title>${escapeHtml(row.label)} 里程 ${num(row.mileage_km, 1)} km</title>
        <circle class="chart-dot-km" cx="${point[0]}" cy="${point[1]}" r="3.6"/></g>`;
    });
    return `<svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="各月充电量与行驶里程">${svg}</svg>`;
  }

  function renderDailyComboChart(days) {
    if (!days || !days.length) return '';
    const rows = days.slice();
    const width = 860, height = 300;
    const margin = { left: 46, right: 50, top: 20, bottom: 34 };
    const plotW = width - margin.left - margin.right;
    const plotH = height - margin.top - margin.bottom;
    const maxKm = niceCeil(Math.max(...rows.map((r) => Number(r.mileage_km) || 0), 1));
    const maxEnergy = niceCeil(Math.max(...rows.map((r) => Number(r.elec_kwh) || 0), 1));
    const band = plotW / rows.length;
    const barW = Math.max(3, Math.min(20, band * 0.62));
    const x = (i) => margin.left + band * (i + 0.5);
    const yL = (v) => margin.top + plotH - (Number(v) || 0) / maxKm * plotH;
    const yR = (v) => margin.top + plotH - (Number(v) || 0) / maxEnergy * plotH;
    const labelStep = Math.max(1, Math.ceil(rows.length / 8));

    let svg = '';
    for (let i = 0; i <= 4; i += 1) {
      const y = margin.top + plotH - (plotH / 4) * i;
      svg += `<line class="chart-grid" x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}"/>`;
      svg += `<text class="chart-axis" x="${margin.left - 8}" y="${y + 4}" text-anchor="end">${Math.round((maxKm / 4) * i)}</text>`;
      svg += `<text class="chart-axis" x="${width - margin.right + 8}" y="${y + 4}" text-anchor="start">${Math.round((maxEnergy / 4) * i)}</text>`;
    }
    const points = [];
    let lastOutlier = null;
    rows.forEach((row, i) => {
      const cx = x(i);
      const km = Number(row.mileage_km) || 0;
      const energy = Number(row.elec_kwh) || 0;
      const top = yL(km);
      const barH = Math.max(0, margin.top + plotH - top);
      const outlier = Boolean(row.is_outlier);
      svg += `<rect class="${outlier ? 'chart-bar-outlier' : 'chart-bar-km'} chart-bar" x="${cx - barW / 2}" y="${top}" width="${barW}" height="${barH}" rx="${Math.min(4, barW / 2)}" aria-hidden="true"/>`;
      points.push([cx, yR(energy)]);
      if (i % labelStep === 0 || i === rows.length - 1) {
        svg += `<text class="chart-day-label" x="${cx}" y="${height - 11}" text-anchor="middle">${row.day}</text>`;
      }
      if (outlier) lastOutlier = { x: cx, y: yR(energy), energy, date: row.date };
    });
    svg += `<path class="chart-line-energy" d="${linePath(points)}" aria-hidden="true"/>`;
    if (lastOutlier) {
      svg += `<circle class="chart-dot-outlier" cx="${lastOutlier.x}" cy="${lastOutlier.y}" r="5" aria-hidden="true"/>`;
      const labelX = Math.min(width - margin.right - 4, Math.max(margin.left + 4, lastOutlier.x));
      svg += `<text x="${labelX}" y="${Math.max(14, lastOutlier.y - 12)}" text-anchor="${lastOutlier.x > width - 150 ? 'end' : 'middle'}" fill="#c4513b" font-size="10.5" font-weight="700" aria-hidden="true">${num(lastOutlier.energy, 1)} kWh</text>`;
    }
    // Full-height hit bands let the tooltip work over the bar, the energy line,
    // and the empty space between days without relying on tiny SVG marks.
    rows.forEach((row, i) => {
      const km = Number(row.mileage_km) || 0;
      const energy = Number(row.elec_kwh) || 0;
      const outlier = Boolean(row.is_outlier);
      const label = `${row.date}：里程 ${num(km, 1)} km，官方驱动电耗 ${num(energy, 1)} kWh${outlier ? `，离群日：${row.outlier_reason || '离群值'}` : ''}`;
      const bandX = margin.left + band * i;
      svg += `<g class="chart-hover-group">
        <rect class="chart-hover-band" x="${bandX}" y="${margin.top}" width="${band}" height="${plotH}" rx="5"/>
        <rect class="chart-hit" x="${bandX}" y="${margin.top}" width="${band}" height="${plotH}" tabindex="0" role="img" aria-label="${escapeHtml(label)}" data-date="${escapeHtml(row.date)}" data-km="${km}" data-energy="${energy}" data-outlier="${outlier ? '1' : '0'}" data-outlier-reason="${escapeHtml(row.outlier_reason || '')}"/>
      </g>`;
    });
    return `<svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="group" aria-label="每日行驶里程与官方驱动电耗，悬停或聚焦查看单日数值">${svg}</svg>`;
  }

  function createChartTooltip() {
    const tip = document.createElement('div');
    tip.className = 'chart-tooltip';
    tip.setAttribute('role', 'tooltip');
    tip.hidden = true;
    return tip;
  }

  function fillChartTooltip(tip, hit) {
    const km = Number(hit.dataset.km) || 0;
    const energy = Number(hit.dataset.energy) || 0;
    const outlier = hit.dataset.outlier === '1';
    while (tip.firstChild) tip.removeChild(tip.firstChild);

    const head = document.createElement('div');
    head.className = 'chart-tooltip-head';
    const date = document.createElement('strong');
    date.textContent = hit.dataset.date || '';
    head.appendChild(date);
    if (outlier) {
      const badge = document.createElement('span');
      badge.className = 'chart-tooltip-badge';
      badge.textContent = '离群日';
      head.appendChild(badge);
    }
    tip.appendChild(head);

    const rows = document.createElement('div');
    rows.className = 'chart-tooltip-rows';
    [
      ['里程', `${num(km, 1)} km`],
      ['官方驱动电耗', `${num(energy, 1)} kWh`],
      ['驱动电耗', km > 0 ? `${num(energy / km * 100, 1)} kWh/100km` : '—'],
    ].forEach(([label, value]) => {
      const row = document.createElement('div');
      row.className = 'chart-tooltip-row';
      const name = document.createElement('span');
      name.className = 'chart-tooltip-label';
      name.textContent = label;
      const val = document.createElement('strong');
      val.className = 'chart-tooltip-value';
      val.textContent = value;
      row.append(name, val);
      rows.appendChild(row);
    });
    tip.appendChild(rows);

    if (outlier) {
      const reason = document.createElement('div');
      reason.className = 'chart-tooltip-reason';
      reason.textContent = `已标记未剔除：${hit.dataset.outlierReason || '离群值'}`;
      tip.appendChild(reason);
    }
    tip._hit = hit;
  }

  function positionChartTooltip(tip, wrap, clientX, clientY) {
    const wrapRect = wrap.getBoundingClientRect();
    const tipRect = tip.getBoundingClientRect();
    const gap = 14;
    let left = clientX - wrapRect.left + gap;
    let top = clientY - wrapRect.top - tipRect.height / 2;
    if (left + tipRect.width > wrap.clientWidth - 8) {
      left = clientX - wrapRect.left - tipRect.width - gap;
    }
    left = Math.max(8, Math.min(left, Math.max(8, wrap.clientWidth - tipRect.width - 8)));
    top = Math.max(8, Math.min(top, Math.max(8, wrap.clientHeight - tipRect.height - 8)));
    tip.style.left = `${Math.round(left)}px`;
    tip.style.top = `${Math.round(top)}px`;
  }

  function showChartTooltip(hit, clientX, clientY) {
    const wrap = hit.closest('.chart-wrap');
    if (!wrap) return;
    let tip = wrap.querySelector('.chart-tooltip');
    if (!tip) {
      tip = createChartTooltip();
      wrap.appendChild(tip);
    }
    if (tip._hit !== hit) fillChartTooltip(tip, hit);
    tip.hidden = false;
    positionChartTooltip(tip, wrap, clientX, clientY);
  }

  function hideChartTooltips() {
    $$('.chart-tooltip').forEach((tip) => { tip.hidden = true; });
  }

  // ------------------------------------------------------------------ overview view
  function onboardingHTML(o = null) {
    const ready = Boolean(o && o.connection && o.connection.ready && o.vehicle && o.vehicle.vin_masked);
    const vinPresent = Boolean(o && o.vehicle && o.vehicle.vin_masked);
    const account = ready ? (o.connection.account_label || '理想账号') : '';
    const vin = vinPresent ? o.vehicle.vin_masked : '';
    const mode = ready ? 'ready' : (vinPresent ? 'login' : 'empty');
    return `<div class="onboarding">
      <div class="onboarding-copy">
        <span class="onboarding-kicker">${icon(mode === 'empty' ? 'bolt' : 'check')} ${mode === 'ready' ? '已连接 · 等待首次同步' : (mode === 'login' ? '车辆已填写 · 等待登录' : '真实车辆 · 真实账单')}</span>
        <h2>${mode === 'ready'
          ? '车辆已就绪，<br><em>还没同步数据。</em>'
          : (mode === 'login' ? '车辆已填写，<br><em>登录后开始同步。</em>' : '把真实的电，<br><em>算清楚。</em>')}</h2>
        <p>${mode === 'ready'
          ? `账号 ${escapeHtml(account)} 与车辆 ${escapeHtml(vin)} 已连接。点击「立即同步」，拉取官方充电记录、累计里程、每日数据与当前 SOC，账本就会开始计算。`
          : (mode === 'login'
            ? `车辆 ${escapeHtml(vin)} 的 VIN 已保存在本机，但账号尚未连接或登录已过期。请重新登录理想账号（新设备可能需要短信验证），然后同步车辆数据。`
            : '连接理想汽车账号，同步官方累计充电量与里程；同步时会自动读取当前 SOC，接口不可用时仍可手动填写。按你指定的公式算出一辆车的真实综合能耗。')}</p>
        <div class="onboarding-actions">
          ${mode === 'ready'
            ? `<button class="btn btn-primary" type="button" data-action="sync-now">${icon('refresh')} 立即同步车辆数据</button>
               <button class="btn" type="button" data-action="go-settings">${icon('settings')} 检查设置</button>`
            : (mode === 'login'
              ? `<button class="btn btn-primary" type="button" data-action="go-settings">${icon('key')} 登录理想账号</button>`
              : `<button class="btn btn-primary" type="button" data-action="go-settings">${icon('link')} 连接我的车辆</button>
                 <button class="btn" type="button" data-action="load-demo">${icon('arrow')} 先看演示数据</button>`)}
        </div>
        <div class="onboarding-steps">
          ${mode === 'ready'
            ? `<span class="onboarding-step"><b>1</b> 同步官方记录</span>
               <span class="onboarding-step"><b>2</b> 自动读取 SOC</span>
               <span class="onboarding-step"><b>3</b> 计算真实能耗</span>`
            : (mode === 'login'
              ? `<span class="onboarding-step"><b>1</b> 登录 / 短信验证</span>
                 <span class="onboarding-step"><b>2</b> 同步官方记录</span>
                 <span class="onboarding-step"><b>3</b> 计算真实能耗</span>`
              : `<span class="onboarding-step"><b>1</b> 登录账号</span>
                 <span class="onboarding-step"><b>2</b> 填写电池容量</span>
                 <span class="onboarding-step"><b>3</b> 同步并计算</span>`)}
        </div>
      </div>
      <div class="onboarding-visual">
        <svg class="onboarding-car" viewBox="0 0 520 240" fill="none" aria-hidden="true">
          <defs>
            <linearGradient id="carBody" x1="90" y1="70" x2="420" y2="195" gradientUnits="userSpaceOnUse">
              <stop stop-color="#295745"/><stop offset="1" stop-color="#132c24"/>
            </linearGradient>
            <linearGradient id="carGlass" x1="205" y1="58" x2="365" y2="130" gradientUnits="userSpaceOnUse">
              <stop stop-color="#dcebd3"/><stop offset="1" stop-color="#9bbdab"/>
            </linearGradient>
          </defs>
          <ellipse cx="260" cy="208" rx="195" ry="14" fill="#17352b" opacity=".12"/>
          <path d="M58 166c6-38 31-62 78-71l49-52c17-17 37-25 71-25h84c38 0 62 12 90 38l38 37c37 7 61 25 67 53l3 25c1 13-9 23-25 23H82c-20 0-30-11-24-28Z" fill="url(#carBody)"/>
          <path d="M188 94c11-19 26-27 51-27h58c23 0 37 7 54 23l25 24-202 4 14-24Z" fill="url(#carGlass)"/>
          <path d="M270 67v47M187 101l82-2" stroke="#17352b" stroke-width="4" stroke-linecap="round" opacity=".75"/>
          <path d="M86 145c38-9 79-11 125-10M334 140c30-2 60 2 86 11" stroke="#b9eb3a" stroke-width="2" opacity=".55" stroke-linecap="round"/>
          <path d="M449 155c4 3 7 8 8 14" stroke="#f6c44b" stroke-width="4" stroke-linecap="round"/>
          <circle cx="151" cy="185" r="25" fill="#0d1e18"/><circle cx="151" cy="185" r="12" fill="#d9dfd7"/><circle cx="151" cy="185" r="4" fill="#6f7a72"/>
          <circle cx="385" cy="185" r="25" fill="#0d1e18"/><circle cx="385" cy="185" r="12" fill="#d9dfd7"/><circle cx="385" cy="185" r="4" fill="#6f7a72"/>
          <path d="M247 128h28M243 139h36" stroke="#fff" stroke-opacity=".28" stroke-width="3" stroke-linecap="round"/>
          <circle cx="105" cy="112" r="18" fill="#b9eb3a"/><path d="m109 101-7 11h7l-4 12 10-14h-7l1-9Z" fill="#17352b"/>
        </svg>
        <div class="onboarding-formula-card">
          <span>本软件采用的能耗公式</span>
          <strong>(总充电量 − 车辆剩余电量) ÷ 总公里数</strong>
          <p>结果同时显示为 kWh/km 与更常用的 kWh/100km；不剔除任何原始异常值。</p>
        </div>
      </div>
    </div>`;
  }

  function buildInsights(o) {
    const items = [];
    const metric = o.metrics;
    const official = o.official || {};
    if (metric.valid && official.avg_drive_kwh_100km != null) {
      const diff = metric.kwh_per_100km - official.avg_drive_kwh_100km;
      const dir = diff >= 0 ? '高' : '低';
      items.push({
        title: `你的公式结果比官方驱动电耗${dir} ${num(Math.abs(diff), 2)} kWh/100km`,
        text: `公式综合能耗 ${num(metric.kwh_per_100km, 2)}，官方逐月驱动耗电加权 ${num(official.avg_drive_kwh_100km, 2)}。两者统计口径不同，仅作对照，不用官方数值替换你的公式。`,
      });
    }
    if (o.components.charge_months > 0) {
      items.push({
        title: `累计充电量来自 ${o.components.charge_months} 个月、${o.components.charge_times} 次充电`,
        text: '已合并直流快充、交流慢充、5C 超充、理想超充 4 种类型；没有“全部”参数，也没有漏掉超充类型。',
      });
    }
    if (o.outlier_count > 0) {
      items.push({
        title: `${o.outlier_count} 个离群日被标记，但原值完整保留`,
        text: '离群日只做视觉提示，不自动剔除、不静默修正；每日值以 0.1 kWh 页面精度展示，月度合计优先。',
        warn: true,
      });
    } else if (o.daily.length) {
      items.push({
        title: '每日数据未发现明显离群点',
        text: '系统仍会保留所有原始每日值；如 5/2 这类异常日出现，会自动标记而不会从账本中删除。',
      });
    }
    if (o.period.first_month) {
      items.push({
        title: `当前账本覆盖 ${o.period.first_month} 至 ${o.period.last_month}`,
        text: `共 ${o.period.month_count} 个月、${o.period.day_count} 天每日记录，累计里程来源为「${sourceLabel(o.metrics.sources.km)}」。`,
      });
    }
    return items.slice(0, 4);
  }

  function renderOverview() {
    const panel = $('#view-overview');
    const o = state.overview;
    if (!o) { panel.innerHTML = emptyState('正在读取账本…', '请稍候'); return; }
    if (o.mode === 'empty') {
      panel.innerHTML = onboardingHTML(o);
      return;
    }
    const v = o.vehicle;
    const m = o.metrics;
    const b = o.battery;
    const conn = o.connection;
    const metricValid = Boolean(m.valid);
    const remainingPct = b.capacity_kwh > 0 && b.remaining_kwh != null
      ? Math.max(0, Math.min(100, b.remaining_kwh / b.capacity_kwh * 100))
      : Math.max(0, Math.min(100, b.soc_pct || 0));
    const formula = `<span class="formula-chip">你的公式</span><span>(<b>${num(m.total_charge_kwh, 1)}</b> − <b>${num(m.remaining_kwh, 1)}</b>) ÷ <b>${num(m.total_km, 1)}</b> × 100</span>`;

    const demoBanner = o.mode === 'demo' ? `<div class="demo-banner">
      <p><strong>演示数据</strong> · 按接口笔记中的 2026 年口径构造，用来展示完整账单，不代表你的车辆。</p>
      <div class="demo-banner-actions"><button class="btn btn-small" type="button" data-action="go-settings">填写真实车辆</button></div>
    </div>` : '';

    const syncProblem = o.data_quality.last_sync_status === 'error' && o.data_quality.last_sync_message
      ? `<div class="notice notice-danger mt-12">${icon('alert')}<div><strong>上次同步失败</strong><br>${escapeHtml(o.data_quality.last_sync_message)}</div></div>` : '';

    const hero = metricValid ? `<article class="hero-card">
      <div class="hero-top">
        <div class="hero-label"><span class="hero-label-dot"></span>全周期真实综合能耗</div>
        <span class="chip chip-dark">${icon('shield')} 官方数据 × 你的口径</span>
      </div>
      <div class="hero-number-row">
        <div class="hero-number">${num(m.kwh_per_100km, 2)}</div>
        <div class="hero-unit"><strong>kWh / 100km</strong>${num(m.kwh_per_km, 3)} kWh/km</div>
      </div>
      <div class="hero-formula">${formula}</div>
      <div class="hero-foot">
        <div class="hero-meta">
          <div class="hero-meta-item"><span>净消耗电量</span><strong>${num(m.net_energy_kwh, 1)} kWh</strong></div>
          <div class="hero-meta-item"><span>官方驱动电耗</span><strong>${o.official.avg_drive_kwh_100km != null ? `${num(o.official.avg_drive_kwh_100km, 2)} kWh/100km` : '—'}</strong></div>
          <div class="hero-meta-item"><span>覆盖</span><strong>${escapeHtml(o.period.first_month || '—')} — ${escapeHtml(o.period.last_month || '—')}</strong></div>
        </div>
        <div class="hero-foot-note">${b.mode === 'soc' ? (b.soc_source === 'api' ? '剩余电量 = 接口 SOC × 电池容量' : '剩余电量 = 当前 SOC × 电池容量') : '剩余电量由你直接录入'}</div>
      </div>
    </article>` : `<article class="hero-card">
      <div class="hero-top">
        <div class="hero-label"><span class="hero-label-dot"></span>全周期真实综合能耗</div>
        <span class="chip chip-dark">等待补全数据</span>
      </div>
      <div class="hero-number-row"><div class="hero-number">—</div><div class="hero-unit"><strong>kWh / 100km</strong>待计算</div></div>
      <div class="hero-invalid">
        <strong>还差一点数据</strong>
        ${escapeHtml(m.error || '请补全车辆剩余电量与累计里程。')}
        <div><button class="btn btn-white btn-small" type="button" data-action="go-settings">${icon('settings')} 去设置</button></div>
      </div>
      <div class="hero-foot"><div class="hero-meta"><div class="hero-meta-item"><span>累计充电量</span><strong>${num(m.total_charge_kwh, 1)} kWh</strong></div><div class="hero-meta-item"><span>车辆剩余</span><strong>${num(m.remaining_kwh, 1)} kWh</strong></div><div class="hero-meta-item"><span>累计里程</span><strong>${num(m.total_km, 1)} km</strong></div></div></div>
    </article>`;

    const side = `<aside class="side-stack">
      <article class="card battery-card">
        <div class="battery-head">
          <h3>当前电池状态</h3>
          <span class="source-tag">${b.mode === 'soc' ? (b.soc_source === 'api' ? '接口 SOC × 容量' : 'SOC × 容量') : '直接录入'}</span>
        </div>
        <div class="battery-body">
          <div class="battery-ring" style="--pct:${remainingPct.toFixed(1)}">
            <div class="battery-ring-copy"><strong>${num(remainingPct, 0)}<small>%</small></strong><span>电量</span></div>
          </div>
          <div class="battery-copy">
            <div class="big">${b.remaining_kwh != null ? num(b.remaining_kwh, 1) : '—'} <small>kWh</small></div>
            <p>${b.capacity_kwh > 0 ? `电池容量 ${num(b.capacity_kwh, 1)} kWh` : '尚未填写电池容量'}<br>${b.mode === 'soc' && b.soc_source === 'api' ? '打开页面或同步时会从车辆接口读取最新 SOC。' : '剩余电量是公式里的减项，需随用车更新。'}</p>
          </div>
        </div>
        <div class="battery-foot">
          <span>${b.mode === 'soc' && b.soc_source === 'api' && (b.soc_observed_at || b.updated_at) ? `车辆上报 ${fmtShortTime(b.soc_observed_at || b.updated_at)}` : (b.updated_at ? `更新于 ${fmtShortTime(b.updated_at)}` : '尚未更新电量')}</span>
          <span class="battery-foot-actions">
            <button class="link-btn" type="button" data-action="refresh-soc">刷新 SOC</button>
            <button class="link-btn" type="button" data-action="edit-battery">${b.mode === 'soc' && b.soc_source === 'api' ? '手动覆盖 →' : '更新电量 →'}</button>
          </span>
        </div>
      </article>
      <article class="card side-mini">
        <span class="side-mini-icon">${icon('road')}</span>
        <div><strong>${o.period.month_count} 个月 · ${o.period.day_count} 天每日记录</strong><span>${o.data_quality.last_sync_at ? `最近同步 ${fmtShortTime(o.data_quality.last_sync_at)}` : '尚未同步云端数据'}</span></div>
      </article>
    </aside>`;

    const components = `<div class="component-grid">
      <article class="card metric-card">
        <div class="metric-card-top"><span class="metric-name"><span class="metric-icon">${icon('bolt')}</span>累计充电量</span><span class="source-tag">${sourceLabel(m.sources.charge)}</span></div>
        <div class="metric-value">${num(m.total_charge_kwh, 1)}<small>kWh</small></div>
        <div class="metric-sub">${m.sources.charge === 'manual' ? `手动校准；接口原始合计 ${num(o.components.api_charge_kwh, 1)} kWh` : `${o.components.charge_times} 次充电 · ${o.components.charge_months} 个月 · 含 4 类充电`}</div>
      </article>
      <article class="card metric-card">
        <div class="metric-card-top"><span class="metric-name"><span class="metric-icon">${icon('battery')}</span>车辆剩余电量</span><span class="source-tag">${sourceLabel(m.sources.remaining)}</span></div>
        <div class="metric-value">${num(m.remaining_kwh, 1)}<small>kWh</small></div>
        <div class="metric-sub">${b.mode === 'soc' ? `${num(b.soc_pct, 0)}%${b.soc_source === 'api' ? ' 接口读取' : ''} × ${num(b.capacity_kwh, 1)} kWh 折算` : '直接填写的当前剩余电量'}</div>
      </article>
      <article class="card metric-card">
        <div class="metric-card-top"><span class="metric-name"><span class="metric-icon">${icon('road')}</span>累计里程</span><span class="source-tag">${sourceLabel(m.sources.km)}</span></div>
        <div class="metric-value">${num(m.total_km, 1)}<small>km</small></div>
        <div class="metric-sub">${m.sources.km === 'manual' ? `手动校准；接口累计 ${num(o.components.aggregate_km ?? o.components.api_monthly_km, 1)} km` : m.sources.km === 'aggregate' ? `官方全量累计 · ${o.components.aggregate_days != null ? `陪伴 ${o.components.aggregate_days} 天` : '里程接口'}` : `按 ${o.components.mileage_months} 个月里程求和`}</div>
      </article>
    </div>`;

    const recentRows = [...o.monthly].reverse().slice(0, 6);
    const recentTable = recentRows.length ? `<div class="table-scroll"><table class="data-table">
      <thead><tr><th>月份</th><th>里程 km</th><th>充电 kWh</th><th title="本月充电量 ÷ 本月里程 × 100">百公里充电量</th><th></th></tr></thead>
      <tbody>${recentRows.map((row) => `<tr>
        <td class="month-label">${escapeHtml(row.label)}</td>
        <td>${num(row.mileage_km, 1)}</td>
        <td>${num(row.charge_kwh, 1)}</td>
        <td class="em">${row.charge_per_100km != null ? `${num(row.charge_per_100km, 2)} kWh/100km` : '—'}</td>
        <td><button class="table-link" type="button" data-action="open-month" data-month="${escapeHtml(row.label)}">拆解 →</button></td>
      </tr>`).join('')}</tbody>
    </table></div>` : emptyState('还没有月度数据', '同步一次，或先看演示数据。');

    const insights = buildInsights(o);
    const monthlyChart = renderMonthlyComboChart(o.monthly);
    const chartCard = `<section class="card chart-card">
      <div class="section-head">
        <div><h3>充电与里程，逐月对齐</h3><p>左轴为充电量 kWh，右轴为月行驶里程 km；只取最近 12 个月</p></div>
        <div class="chart-legend"><span class="legend-item"><i class="legend-swatch"></i>充电量</span><span class="legend-item"><i class="legend-swatch line"></i>行驶里程</span></div>
      </div>
      ${monthlyChart ? `<div class="chart-wrap">${monthlyChart}</div>` : `<div class="chart-empty">同步后这里会出现逐月充电量与里程对比。</div>`}
    </section>`;

    const tableCard = `<section class="card table-card">
      <div class="section-head">
        <div><h3>最近月份</h3><p>月度合计优先；每行都可以拆到每日</p></div>
        <button class="btn-link" type="button" data-action="go-monthly">查看全部 ${o.monthly.length} 个月 →</button>
      </div>
      ${recentTable}
    </section>`;

    const insightCard = `<section class="card insight-card">
      <div class="section-head"><div><h3>账本解读</h3><p>把数字放回它真实的统计口径里</p></div></div>
      <div class="insight-list">${insights.map((item, index) => `<div class="insight-item${item.warn ? ' is-warn' : ''}">
        <span class="insight-index">${String(index + 1).padStart(2, '0')}</span>
        <div><strong>${escapeHtml(item.title)}</strong><p>${escapeHtml(item.text)}</p></div>
      </div>`).join('')}</div>
    </section>`;

    panel.innerHTML = `${demoBanner}
      ${syncProblem}
      <div class="hero-grid">${hero}${side}</div>
      ${components}
      ${chartCard}
      <div class="lower-grid">${tableCard}${insightCard}</div>`;
  }

  // ------------------------------------------------------------------ monthly view
  function renderMonthly() {
    const panel = $('#view-monthly');
    const o = state.overview;
    if (!o || o.mode === 'empty') {
      panel.innerHTML = `${emptyState('还没有可拆解的月度账本', '先连接车辆并同步，数据会按月份、按天排好。', '<button class="btn btn-primary" type="button" data-action="go-settings">去连接车辆</button>')}`;
      return;
    }
    const rows = o.monthly || [];
    if (!rows.length) {
      panel.innerHTML = emptyState('接口没有返回月度里程', '请检查平台分支（M 系 / 新平台）与 VIN，然后重新同步。', '<button class="btn" type="button" data-action="sync-now">重新同步</button>');
      return;
    }
    if (!state.selectedMonth || !rows.some((row) => row.label === state.selectedMonth)) {
      state.selectedMonth = rows[rows.length - 1].label;
    }
    const selected = rows.find((row) => row.label === state.selectedMonth) || rows[rows.length - 1];
    const options = [...rows].reverse().map((row) => `<option value="${row.label}" ${row.label === selected.label ? 'selected' : ''}>${row.label}</option>`).join('');
    const tableRows = [...rows].reverse().map((row) => {
      const total = row.dc_kwh + row.ac_kwh + row.sc_kwh + row.hpc_kwh;
      return `<tr>
        <td class="month-label">${escapeHtml(row.label)}</td>
        <td>${num(row.mileage_km, 1)}</td>
        <td>${row.charge_kwh ? num(row.charge_kwh, 1) : '—'}</td>
        <td>${row.charge_times || '—'}</td>
        <td>${row.drive_kwh ? num(row.drive_kwh, 1) : '—'}</td>
        <td>${row.drive_per_100km != null ? `${num(row.drive_per_100km, 1)}` : '—'}</td>
        <td class="em">${row.charge_per_100km != null ? `${num(row.charge_per_100km, 2)} kWh/100km` : '—'}</td>
        <td>${total > 0 ? `<span class="type-mini-bar" title="直流 / 交流 / 5C / 理想超充"><span class="seg-dc" style="width:${(row.dc_kwh / total * 100).toFixed(1)}%"></span><span class="seg-ac" style="width:${(row.ac_kwh / total * 100).toFixed(1)}%"></span><span class="seg-sc" style="width:${(row.sc_kwh / total * 100).toFixed(1)}%"></span><span class="seg-hpc" style="width:${(row.hpc_kwh / total * 100).toFixed(1)}%"></span></span>` : '—'}</td>
        <td><button class="table-link" type="button" data-action="select-month" data-month="${escapeHtml(row.label)}">查看每日 →</button></td>
      </tr>`;
    }).join('');

    panel.innerHTML = `<div class="page-lead">
        <div><h2>月度账本</h2><p>月度里程、充电量、官方驱动耗电分开呈现。能耗公式的“总公里数”优先使用官方全量累计；若只同步到月度数据，会明确标注改用月度合计。</p></div>
        <div class="lead-actions"><a class="btn" href="/api/export/monthly.csv">${icon('download')} 导出 CSV</a></div>
      </div>
      <div class="component-grid">
        <article class="card metric-card"><div class="metric-card-top"><span class="metric-name"><span class="metric-icon">${icon('monthly')}</span>账本月份</span></div><div class="metric-value">${rows.length}<small>个月</small></div><div class="metric-sub">${escapeHtml(rows[0].label)} — ${escapeHtml(rows[rows.length - 1].label)}</div></article>
        <article class="card metric-card"><div class="metric-card-top"><span class="metric-name"><span class="metric-icon">${icon('road')}</span>月度里程合计</span></div><div class="metric-value">${num(rows.reduce((sum, row) => sum + row.mileage_km, 0), 1)}<small>km</small></div><div class="metric-sub">月度数之和，不等同于车辆全生命周期里程</div></article>
        <article class="card metric-card"><div class="metric-card-top"><span class="metric-name"><span class="metric-icon">${icon('bolt')}</span>月度充电合计</span></div><div class="metric-value">${num(rows.reduce((sum, row) => sum + row.charge_kwh, 0), 1)}<small>kWh</small></div><div class="metric-sub">4 类充电逐月合并后的合计</div></article>
      </div>
      <section class="card month-detail-card">
        <div class="month-detail-head">
          <div><h3>逐日拆解</h3><p>柱状为每日里程 km，折线为<strong>官方驱动电耗</strong> kWh（不含空调、车机、哨兵/待机等非驱动用电）；悬停或点按图表查看单日数值，红点表示被标记的离群日（原值保留）</p></div>
          <div class="row"><label class="small muted" for="monthSelect">选择月份</label><select class="select-compact" id="monthSelect">${options}</select></div>
        </div>
        <div id="monthDetail"></div>
      </section>
      <section class="card table-card mt-16">
        <div class="section-head"><div><h3>全部月份</h3><p>官方驱动电耗来自车辆数据；百公里充电量按月度充电量折算</p></div><span class="source-tag">4 类充电结构</span></div>
        <div class="table-scroll"><table class="data-table">
          <thead><tr><th>月份</th><th>里程 km</th><th>充电 kWh</th><th>次数</th><th>驱动 kWh</th><th>驱动电耗</th><th title="本月充电量 ÷ 本月里程 × 100">百公里充电量</th><th>充电结构</th><th></th></tr></thead>
          <tbody>${tableRows}</tbody>
        </table></div>
        <div class="notice mt-12">${icon('info')}<div><strong>百公里充电量</strong> = 本月充电量 ÷ 本月里程 × 100。它把当月充入电池的电（含充电损耗）分摊到里程上，统计口径不同于官方驱动电耗，也不是连续采样测得的每日实耗。</div></div>
      </section>`;
    renderMonthDetail(selected);
  }

  function renderMonthDetail(row) {
    const box = $('#monthDetail');
    if (!box || !row) return;
    const o = state.overview;
    const days = (o.daily || []).filter((day) => String(day.date).slice(0, 7) === row.label);
    const outliers = days.filter((day) => day.is_outlier);
    const maxDay = days.reduce((best, day) => (Number(day.elec_kwh) > Number(best?.elec_kwh || -1) ? day : best), null);
    box.innerHTML = `<div class="day-stats">
        <div class="day-stat"><span>本月里程</span><strong>${num(row.mileage_km, 1)} km</strong></div>
        <div class="day-stat"><span>本月充电</span><strong>${row.charge_kwh ? `${num(row.charge_kwh, 1)} kWh` : '—'}</strong></div>
        <div class="day-stat"><span>官方驱动耗电</span><strong>${row.drive_kwh ? `${num(row.drive_kwh, 1)} kWh` : '—'}</strong></div>
        <div class="day-stat"><span>每日记录</span><strong>${days.length} 天</strong></div>
        <div class="day-stat"><span>离群日</span><strong>${outliers.length} 天</strong></div>
      </div>
      ${days.length ? `<div class="chart-wrap">${renderDailyComboChart(days)}</div>` : `<div class="chart-empty">这个月没有返回每日明细，只保存了月度汇总。</div>`}
      ${outliers.length ? `<div class="notice notice-warn mt-12">${icon('alert')}<div><strong>已标记但未剔除：</strong>${outliers.map((day) => `${escapeHtml(day.date)}（${num(day.elec_kwh, 1)} kWh）`).join('、')}。${maxDay ? `本月单日最高驱动电耗为 ${num(maxDay.elec_kwh, 1)} kWh。` : ''}</div></div>` : `${days.length ? `<div class="notice mt-12">${icon('info')}<div>本月每日驱动电耗合计 ${num(days.reduce((sum, day) => sum + day.elec_kwh, 0), 1)} kWh；月度驱动电耗以接口月度合计 ${num(row.drive_kwh, 1)} kWh 为准。</div></div>` : ''}`}`;
  }

  // ------------------------------------------------------------------ charges view
  function renderCharges() {
    const panel = $('#view-charges');
    const o = state.overview;
    if (!o || o.mode === 'empty') {
      panel.innerHTML = emptyState('还没有充电记录', '连接车辆并同步后，4 类充电的月度次数与电量都会出现在这里。', '<button class="btn btn-primary" type="button" data-action="go-settings">去连接车辆</button>');
      return;
    }
    const months = [...(o.monthly || [])].reverse();
    if (!months.length) {
      panel.innerHTML = emptyState('还没有充电账本', '同步一次即可拉取每月充电次数与电量。', '<button class="btn" type="button" data-action="sync-now">同步车辆数据</button>');
      return;
    }
    const totals = { dc: 0, ac: 0, sc: 0, hpc: 0, times: 0, kwh: 0 };
    const typeMeta = [
      { key: 'dc', name: '直流快充', color: 'var(--orange)', cls: 'seg-dc' },
      { key: 'ac', name: '交流慢充', color: '#78b881', cls: 'seg-ac' },
      { key: 'sc', name: '5C 超充', color: 'var(--blue)', cls: 'seg-sc' },
      { key: 'hpc', name: '理想超充', color: 'var(--purple)', cls: 'seg-hpc' },
    ];
    months.forEach((row) => {
      typeMeta.forEach((type) => { totals[type.key] += Number(row[`${type.key}_kwh`] || 0); });
      totals.kwh += Number(row.charge_kwh || 0);
      totals.times += Number(row.charge_times || 0);
    });
    const typeCards = typeMeta.map((type) => {
      const kwh = totals[type.key];
      const times = months.reduce((sum, row) => sum + Number(row[`${type.key}_times`] || 0), 0);
      return `<article class="card charge-stat">
        <div class="label"><i style="background:${type.color}"></i>${type.name}</div>
        <div class="value">${num(kwh, 1)}<small>kWh</small></div>
        <div class="sub">${times} 次 · 占充电量 ${totals.kwh > 0 ? num(kwh / totals.kwh * 100, 1) : '0.0'}%</div>
      </article>`;
    }).join('');
    const breakdown = typeMeta.map((type) => `<div class="breakdown-row">
      <span class="name"><i style="background:${type.color}"></i>${type.name}</span>
      <span class="track"><span class="${type.cls}" style="width:${totals.kwh > 0 ? (totals[type.key] / totals.kwh * 100).toFixed(1) : 0}%"></span></span>
      <span class="val"><b>${num(totals[type.key], 1)}</b> kWh</span>
    </div>`).join('');
    const tableRows = months.map((row) => `<tr>
      <td class="month-label">${escapeHtml(row.label)}</td>
      <td class="num-strong">${num(row.charge_kwh, 1)}</td>
      <td>${row.charge_times}</td>
      <td>${row.dc_kwh ? num(row.dc_kwh, 1) : '—'}</td>
      <td>${row.ac_kwh ? num(row.ac_kwh, 1) : '—'}</td>
      <td>${row.sc_kwh ? num(row.sc_kwh, 1) : '—'}</td>
      <td>${row.hpc_kwh ? num(row.hpc_kwh, 1) : '—'}</td>
      <td><button class="table-link" type="button" data-action="charge-details" data-year="${row.year}" data-month="${row.month}">明细 →</button></td>
    </tr>`).join('');

    panel.innerHTML = `<div class="page-lead">
        <div><h2>充电记录</h2><p>累计充电量取官方月度统计中 4 种充电类型的合计。点击任一月可查看单次充电明细；“理想超充”包含 5C 超充与 4C/5C 超充。</p></div>
        <div class="lead-actions"><span class="chip chip-accent">${icon('shield')} 月度合计口径</span></div>
      </div>
      <div class="charge-summary-grid">${typeCards}</div>
      <div class="page-grid">
        <section class="card table-card">
          <div class="section-head"><div><h3>逐月充电</h3><p>${totals.times} 次充电 · 合计 ${num(totals.kwh, 1)} kWh</p></div><span class="source-tag">4 类合并</span></div>
          <div class="table-scroll"><table class="data-table">
            <thead><tr><th>月份</th><th>合计 kWh</th><th>次数</th><th>直流</th><th>交流</th><th>5C</th><th>理想超充</th><th></th></tr></thead>
            <tbody>${tableRows}</tbody>
          </table></div>
        </section>
        <aside class="stack">
          <section class="card insight-card">
            <div class="section-head"><div><h3>充电结构</h3><p>按电量占比</p></div></div>
            <div class="breakdown-bars">${breakdown}</div>
            <div class="divider"></div>
            <div class="kv-list">
              <div class="kv-item"><span>累计充电量</span><strong>${num(totals.kwh, 1)} kWh</strong></div>
              <div class="kv-item"><span>累计充电次数</span><strong>${totals.times} 次</strong></div>
              <div class="kv-item"><span>平均单次充电</span><strong>${totals.times > 0 ? `${num(totals.kwh / totals.times, 1)} kWh` : '—'}</strong></div>
            </div>
            <div class="notice mt-12">${icon('info')}<div>月度统计必须逐类型请求，不存在 chargingType=0 的“全部”；本程序始终合并 1/2/3/4 四类。</div></div>
          </section>
        </aside>
      </div>`;
  }

  async function openChargeDetails(year, month) {
    openModal(`${modalHead(`${year} 年 ${month} 月充电明细`, '正在读取全部充电类型的单次记录…')}
      <div class="empty-state"><div class="empty-icon">${icon('refresh')}</div><strong>读取中…</strong><p>一次合并直流、交流、5C 与理想超充。</p></div>`);
    try {
      const data = await api('/api/charge-details', { method: 'POST', body: { year, month } });
      const summary = data.summary;
      const sessions = data.sessions || [];
      const total = sessions.reduce((sum, row) => sum + Number(row.kwh || 0), 0);
      const list = sessions.length ? `<div class="session-list">${sessions.map((row) => {
        const typeClass = `t${Number(row.charging_type) || 0}`;
        return `<div class="session-row">
          <div><div class="session-date">${escapeHtml(fmtShortTime(row.start_time))}</div><div class="session-detail">${escapeHtml(row.charging_type_name || '充电')}</div></div>
          <span class="session-type ${typeClass}">${escapeHtml(row.charging_type_name || '未知类型')}</span>
          <span class="session-kwh">${num(row.kwh, 2)} kWh</span>
        </div>`;
      }).join('')}</div>` : `<div class="empty-state"><div class="empty-icon">${icon('file')}</div><strong>这个月没有单次明细</strong><p>接口只返回了月度合计，或这个月没有充电记录。</p></div>`;
      openModal(`${modalHead(`${year} 年 ${month} 月充电明细`, summary ? `月度合计 ${num(summary.kwh, 1)} kWh · ${summary.times} 次` : '按充电类型合并后的单次记录')}
        ${summary ? `<div class="notice">${icon('info')}<div>月度统计：直流 ${num(summary.dc_kwh, 1)} · 交流 ${num(summary.ac_kwh, 1)} · 5C ${num(summary.sc_kwh, 1)} · 理想超充 ${num(summary.hpc_kwh, 1)} kWh</div></div>` : ''}
        ${list}
        ${sessions.length ? `<div class="row-between mt-16"><span class="small muted">明细合计</span><strong>${num(total, 2)} kWh</strong></div>` : ''}
        <div class="modal-actions"><button class="btn" type="button" data-action="close-modal">关闭</button></div>`, 'modal-lg');
    } catch (error) {
      openModal(`${modalHead(`${year} 年 ${month} 月充电明细`)}
        <div class="notice notice-danger">${icon('alert')}<div><strong>读取失败</strong><br>${escapeHtml(error.message)}</div></div>
        <div class="modal-actions"><button class="btn" type="button" data-action="close-modal">关闭</button></div>`, 'modal-sm');
    }
  }

  // ------------------------------------------------------------------ data source view
  function renderData() {
    const panel = $('#view-data');
    const data = state.dataSource;
    if (!data) { panel.innerHTML = emptyState('正在读取数据源状态…', '请稍候'); return; }
    const q = data.data_quality;
    const conn = data.connection;
    const aggregate = data.aggregate || {};
    const snapshots = data.snapshots || [];
    const connected = conn.ready;
    const demo = q.mode === 'demo';
    const snapshotRows = snapshots.length ? snapshots.map((row) => `<tr>
      <td style="text-align:left"><span class="mono">${escapeHtml(row.endpoint)}</span></td>
      <td>${num((Number(row.bytes) || 0) / 1024, 1)} KB</td>
      <td>${fmtTime(row.fetched_at)}</td>
    </tr>`).join('') : `<tr><td colspan="3" style="text-align:center;color:var(--muted);padding:24px">尚无原始快照</td></tr>`;

    panel.innerHTML = `<div class="page-lead">
        <div><h2>数据源</h2><p>所有云端读取走同一个官方 App 接口域名，请求按 App 的 HMAC 规则逐次签名。原始响应保存在本机数据库，字段变化时方便核对。</p></div>
        <div class="lead-actions"><button class="btn" type="button" data-action="reload-data">${icon('refresh')} 刷新状态</button><a class="btn" href="/api/export/monthly.csv">${icon('download')} 导出月度 CSV</a></div>
      </div>
      ${demo ? `<div class="demo-banner"><p><strong>当前是演示数据</strong> · 没有从云端读取真实车辆。</p><div class="demo-banner-actions"><button class="btn btn-small" type="button" data-action="go-settings">去设置真实车辆</button></div></div>` : ''}
      <div class="page-grid">
        <div class="stack">
          <section class="card form-card">
            <div class="section-head"><div><h3>账号与签名身份</h3><p>token 与签名身份一起加密保存在本机</p></div><span class="source-tag">${connected ? '已就绪' : '未连接'}</span></div>
            <div class="connected-box ${connected ? '' : 'is-off'}">
              <span class="connected-icon">${icon(connected ? 'shield' : 'key')}</span>
              <div><strong>${connected ? '访问令牌已就绪' : '尚未连接账号'}</strong><p>${connected ? `${escapeHtml(conn.account_label || '理想账号')} · 设备 ${escapeHtml(conn.xdev_hint || '—')} · ${conn.has_refresh ? '支持自动续期' : '无 refresh_token'}` : '可以在设置里用手机号登录（新设备含短信验证），或直接导入已有的 access_token。'}</p></div>
              <button class="btn btn-small" type="button" data-action="go-settings">管理连接</button>
            </div>
            <div class="kv-list">
              <div class="kv-item"><span>接口域名</span><strong class="mono">api-app.lixiang.com</strong></div>
              <div class="kv-item"><span>签名版本</span><strong class="mono">${escapeHtml(conn.app_version || '—')}</strong></div>
              <div class="kv-item"><span>请求方式</span><strong>GET · 每次动态 timestamp / nonce / HMAC</strong></div>
              <div class="kv-item"><span>数据保存</span><strong>本机应用数据目录（SQLite）</strong></div>
            </div>
          </section>
          <div id="dataSyncProgress">${state.syncing ? `<div class="data-progress-card card">${syncProgressInner(state.syncRun)}</div>` : ''}</div>
          <section class="card form-card">
            <div class="section-head"><div><h3>同步状态</h3><p>${q.last_sync_at ? `最近同步 ${fmtTime(q.last_sync_at)}` : '尚未执行过真实同步'}</p></div><button class="btn btn-sync btn-small" type="button" data-action="sync-now" ${state.syncing ? 'disabled' : ''}>${icon('refresh')} 立即同步</button></div>
            ${q.last_sync_message ? `<div class="notice ${q.last_sync_status === 'error' ? 'notice-danger' : ''}">${icon(q.last_sync_status === 'error' ? 'alert' : 'check')}<div><strong>${q.last_sync_status === 'error' ? '上次同步失败' : '上次同步结果'}</strong><br>${escapeHtml(q.last_sync_message)}</div></div>` : `<div class="notice">${icon('info')}<div>同步会依次读取 4 种充电类型的月度统计、累计里程、月度列表与每月每日明细；只有全部成功后才一次性替换本地数据。</div></div>`}
            <div class="kv-list mt-16">
              <div class="kv-item"><span>原始快照</span><strong>${data.snapshot_count} 份</strong></div>
              <div class="kv-item"><span>平台分支</span><strong>${escapeHtml(platformLabel(settingsPlatform()))}</strong></div>
              <div class="kv-item"><span>数据模式</span><strong>${demo ? '演示数据' : (q.mode === 'live' ? '真实 / 导入数据' : '空')}</strong></div>
            </div>
          </section>
          <section class="card form-card">
            <div class="section-head"><div><h3>导入每日 CSV</h3><p>接口不可用时，把 App 导出的每日数据放到这里</p></div></div>
            <form id="importForm" enctype="multipart/form-data">
              <label class="dropzone" for="importFile">
                <span class="drop-icon">${icon('upload')}</span>
                <strong id="importFileName">选择 CSV 文件</strong>
                <span>需要 date/日期、mileage/里程；可选 elecEnergy/电耗、fuelConsumption/油耗</span>
                <input id="importFile" name="file" type="file" accept=".csv,text/csv">
              </label>
              <div class="form-actions"><span class="note">支持 UTF-8 / GB18030；导入只补充每日值与缺失月份，不覆盖已有官方月合计。</span><button class="btn btn-primary" type="submit" id="importSubmit">${icon('upload')} 导入 CSV</button></div>
            </form>
          </section>
        </div>
        <div class="stack">
          <section class="card form-card">
            <div class="section-head"><div><h3>累计里程缓存</h3><p>来自 travel/all/aggregate 或 M 系 total</p></div><span class="source-tag">${aggregate.total_km ? '已缓存' : '待同步'}</span></div>
            <div class="kv-list">
              <div class="kv-item"><span>累计里程</span><strong>${aggregate.total_km != null ? `${num(aggregate.total_km, 1)} km` : '未取得，回退月度数'}</strong></div>
              <div class="kv-item"><span>陪伴天数</span><strong>${aggregate.days != null ? `${aggregate.days} 天` : '—'}</strong></div>
              <div class="kv-item"><span>耗电行驶</span><strong>${aggregate.elec_mileage_km != null ? `${num(aggregate.elec_mileage_km, 1)} km` : '—'}</strong></div>
              <div class="kv-item"><span>辅助驾驶里程</span><strong>${aggregate.ad_mileage_km != null ? `${num(aggregate.ad_mileage_km, 1)} km` : '—'}</strong></div>
              <div class="kv-item"><span>平台</span><strong>${escapeHtml(platformLabel(aggregate.platform || '—'))}</strong></div>
              <div class="kv-item"><span>取得时间</span><strong>${fmtTime(aggregate.fetched_at)}</strong></div>
            </div>
          </section>
          <section class="card table-card">
            <div class="section-head"><div><h3>接口快照</h3><p>仅保留最近 160 份原始 JSON</p></div><span class="source-tag">${data.snapshot_count} 份</span></div>
            <div class="table-scroll"><table class="data-table" style="min-width:480px">
              <thead><tr><th style="text-align:left">端点</th><th>大小</th><th>取得时间</th></tr></thead>
              <tbody>${snapshotRows}</tbody>
            </table></div>
          </section>
          <div class="notice">${icon('info')}<div>接口是非官方逆向结果，App 版本升级后字段或签名可能变化。失败时本程序不会覆盖现有账本；可在设置里调整 App 版本号或更换令牌。</div></div>
        </div>
      </div>`;
  }

  function settingsPlatform() {
    return (state.overview && state.overview.vehicle && state.overview.vehicle.platform)
      || (state.settings && state.settings.settings && state.settings.settings.platform) || 'new';
  }

  // ------------------------------------------------------------------ battery fields / preview
  function batteryFields(prefix, values) {
    const capacity = values.capacity || '';
    const soc = values.soc || '';
    const remaining = values.remaining || '';
    const mode = values.mode || 'soc';
    return `<div class="form-grid">
      <div class="field span-2">
        <label for="${prefix}Cap">电池额定容量</label>
        <div class="input-group"><input class="input" id="${prefix}Cap" name="battery_capacity_kwh" type="number" min="0" max="1000" step="0.1" value="${capacity}" placeholder="例如 80 或 100"><span class="suffix">kWh</span></div>
        <span class="hint">按车辆配置/铭牌上的电池包电量填写；建议使用可用容量。</span>
      </div>
      <div class="field span-2" data-when="soc">
        <label for="${prefix}Soc">当前剩余电量 SOC（同步时自动读取）</label>
        <div class="input-group"><input class="input" id="${prefix}Soc" name="soc_pct" type="number" min="0" max="100" step="0.1" value="${soc}" placeholder="例如 80"><span class="suffix">%</span></div>
        <span class="hint">打开页面或同步时会从车辆接口读取；接口不可用时，也可在这里手动覆盖。</span>
      </div>
      <div class="field span-2" data-when="direct">
        <label for="${prefix}Remain">当前车辆剩余电量</label>
        <div class="input-group"><input class="input" id="${prefix}Remain" name="remaining_kwh" type="number" min="0" max="2000" step="0.1" value="${remaining}" placeholder="例如 64.0"><span class="suffix">kWh</span></div>
        <span class="hint">如果电池 BMS 或充电 App 直接显示剩余 kWh，可跳过 SOC 换算。</span>
      </div>
    </div>
    <div class="calc-preview"><span>按当前输入折算的剩余电量</span><strong id="${prefix}Preview">—</strong></div>`;
  }

  function updateBatteryPreview(group) {
    const form = group.closest('form');
    if (!form) return;
    const mode = group.dataset.mode || 'soc';
    const capacity = rawNum(form.querySelector('[name="battery_capacity_kwh"]')?.value, 0);
    const soc = rawNum(form.querySelector('[name="soc_pct"]')?.value, 0);
    const remaining = rawNum(form.querySelector('[name="remaining_kwh"]')?.value, 0);
    const preview = form.querySelector('[id$="Preview"]');
    if (!preview) return;
    const value = mode === 'soc' ? capacity * soc / 100 : remaining;
    preview.innerHTML = `${num(value, 2)}<small>kWh</small>`;
  }

  function applyBatteryMode(group, mode) {
    group.dataset.mode = mode;
    $$('[data-battery-mode]', group).forEach((button) => button.classList.toggle('is-active', button.dataset.batteryMode === mode));
    const form = group.closest('form');
    if (!form) return;
    $$('[data-when]', form).forEach((el) => { el.hidden = el.dataset.when !== mode; });
    updateBatteryPreview(group);
  }

  // ------------------------------------------------------------------ settings view
  function renderSettings() {
    const panel = $('#view-settings');
    const data = state.settings;
    if (!data) { panel.innerHTML = emptyState('正在读取设置…', '请稍候'); return; }
    const s = data.settings;
    const conn = data.connection;
    const q = data.data_quality;
    const connected = conn.ready;
    const batteryMode = s.remaining_mode || 'soc';
    const capacity = s.battery_capacity_kwh || '';
    const soc = s.soc_pct || '';
    const remaining = s.remaining_kwh || '';
    const authTab = state.authTab || 'password';
    const storedIdentity = s.login_identity || '';
    const loginIdentity = storedIdentity || 'livis';
    const tokenIdentity = storedIdentity || 'lixiang';
    const identityLabel = conn.login_identity === 'livis' ? '理想同学（独立登录位）' : '理想汽车（主 App 登录位）';
    const socStatus = s.soc_source === 'api'
      ? `SOC 自动读取${s.soc_observed_at ? ` · 车辆上报 ${fmtTime(s.soc_observed_at)}` : (s.soc_updated_at ? ` · ${fmtTime(s.soc_updated_at)}` : '')}`
      : (s.battery_updated_at ? `上次更新 ${fmtTime(s.battery_updated_at)}` : '尚未更新电量');

    panel.innerHTML = `<div class="page-lead">
        <div><h2>车辆与账号设置</h2><p>先确定这是一辆什么车，再决定剩余电量怎么来。VIN 是云端数据的主键，换车后旧数据不会混到新车上。</p></div>
        <div class="lead-actions"><span class="chip ${connected ? 'chip-accent' : ''}">${connected ? '账号已连接' : '账号未连接'}</span></div>
      </div>
      <div class="settings-grid">
        <section class="card form-card">
          <div class="section-head"><div><h3>车辆信息</h3><p>决定调用哪一组里程接口</p></div><span class="source-tag">VEHICLE</span></div>
          <form id="vehicleForm">
            <div class="form-grid">
              <div class="field span-2">
                <label for="vinInput">车架号 VIN</label>
                <input class="input mono" id="vinInput" name="vin" maxlength="17" autocomplete="off" spellcheck="false" value="${escapeHtml(s.vin || '')}" placeholder="17 位车架号，例如 HLX…">
                <span class="hint">更换 VIN 会清空当前里程/充电数据，避免两辆车混账。演示 VIN 可直接替换为真实 VIN。</span>
              </div>
              <div class="field span-2">
                <label for="platformSelect">车型平台</label>
                <select class="select" id="platformSelect" name="platform">
                  <option value="new" ${s.platform === 'new' ? 'selected' : ''}>新平台 · i6 / L / i / X（travel 接口）</option>
                  <option value="legacy" ${s.platform === 'legacy' ? 'selected' : ''}>M 系 · 理想 ONE 等（energy-cost 接口）</option>
                  <option value="auto" ${s.platform === 'auto' ? 'selected' : ''}>自动判断（新平台失败时尝试 M 系）</option>
                </select>
                <span class="hint">文档中的 i6 走新平台；X 系误调 M 系会得到 100035 服务不可用。</span>
              </div>
              <div class="field span-2">
                <label for="appVersionInput">签名 App 版本</label>
                <input class="input mono" id="appVersionInput" name="app_version" value="${escapeHtml(s.app_version || '')}" placeholder="8.25.4-10463" autocomplete="off">
                <span class="hint">默认值来自开源参考实现并通过签名校验；只有接口升级后才需要调整。签名内容中的版本段与请求头必须完全一致。</span>
              </div>
            </div>
            <div class="form-actions"><span class="note">VIN 与平台只保存在本机。</span><button class="btn btn-primary" type="submit">${icon('check')} 保存车辆信息</button></div>
          </form>
        </section>

        <section class="card form-card">
          <div class="section-head"><div><h3>剩余电量口径</h3><p>公式里的减项：同步自动读取 SOC × 容量，或直接填写 kWh</p></div><span class="source-tag">BATTERY</span></div>
          <form id="batteryForm" data-battery-mode-group data-mode="${batteryMode}">
            <div class="segmented" data-battery-mode-group data-mode="${batteryMode}">
              <button type="button" class="${batteryMode === 'soc' ? 'is-active' : ''}" data-battery-mode="soc">SOC × 电池容量</button>
              <button type="button" class="${batteryMode === 'direct' ? 'is-active' : ''}" data-battery-mode="direct">直接填写剩余 kWh</button>
            </div>
            <div class="mt-16">${batteryFields('settingsBattery', { capacity, soc, remaining, mode: batteryMode })}</div>
            <div class="notice mt-12">${icon('info')}<div>打开页面或同步时会自动从车辆接口读取 SOC，并按 <strong>剩余电量 = SOC% × 容量</strong> 折算；只有接口不可用时才需要手动填写，手动值会在下次自动读取时被最新 SOC 覆盖。自动读取需要手机号+密码登录会话，仅导入令牌时不支持。</div></div>
            <div class="form-actions"><span class="note">${socStatus}</span><button class="btn btn-primary" type="submit">${icon('check')} 保存电量口径</button></div>
          </form>
        </section>

        <section class="card form-card">
          <div class="section-head"><div><h3>累计值校准</h3><p>接口数据缺失时的最后手段；留空表示使用接口值</p></div><span class="source-tag">CALIBRATION</span></div>
          <form id="calibrationForm">
            <div class="form-grid">
              <div class="field span-2">
                <label for="manualChargeInput">手动校准「总充电量」</label>
                <div class="input-group"><input class="input" id="manualChargeInput" name="manual_total_charge_kwh" type="number" min="0" step="0.01" value="${escapeHtml(s.manual_total_charge_kwh ?? '')}" placeholder="留空 = 使用接口累计 ${num(state.overview?.components.api_charge_kwh, 1)} kWh"><span class="suffix">kWh</span></div>
                <span class="hint">一旦填写，首页的累计充电量改用这个数值；接口原始值仍会展示在副标题里。</span>
              </div>
              <div class="field span-2">
                <label for="manualKmInput">手动校准「总公里数」</label>
                <div class="input-group"><input class="input" id="manualKmInput" name="manual_total_km" type="number" min="0" step="0.1" value="${escapeHtml(s.manual_total_km ?? '')}" placeholder="留空 = 使用官方累计 ${num(state.overview?.components.aggregate_km ?? state.overview?.components.api_monthly_km, 1)} km"><span class="suffix">km</span></div>
                <span class="hint">官方全量累计接口缺失时，程序会回退到月度里程之和，并在首页标注数据来源。</span>
              </div>
            </div>
            <div class="form-actions"><span class="note">公式保持不变：(总充电量 − 剩余电量) ÷ 总公里数。</span><button class="btn btn-primary" type="submit">${icon('check')} 保存校准值</button></div>
          </form>
        </section>

        <section class="card form-card">
          <div class="section-head"><div><h3>账号连接</h3><p>官方 App 的登录态 + x-chj 签名身份</p></div><span class="source-tag">ACCOUNT</span></div>
          <div class="connected-box ${connected ? '' : 'is-off'}">
            <span class="connected-icon">${icon(connected ? 'shield' : 'key')}</span>
            <div><strong>${connected ? `已连接 · ${escapeHtml(conn.account_label || '理想账号')} · ${identityLabel}` : '尚未连接'}</strong><p>${connected ? `设备 ${escapeHtml(conn.xdev_hint || '—')} · 签名 key ${escapeHtml(conn.key_id_hint || '—')} · ${conn.has_refresh ? 'refresh_token 可用' : '无 refresh_token'}` : '推荐用手机号登录一次（新设备会引导短信验证）；或从现有工具导入 access_token。'}</p></div>
            ${connected ? `<button class="btn btn-small" type="button" data-action="logout">${icon('logout')} 退出</button>` : ''}
          </div>
          <div class="auth-tabs" data-auth-tabs>
            <button type="button" class="${authTab === 'password' ? 'is-active' : ''}" data-auth-tab="password">手机号 / 短信验证</button>
            <button type="button" class="${authTab === 'token' ? 'is-active' : ''}" data-auth-tab="token">令牌导入</button>
          </div>
          <div class="auth-pane" data-auth-pane="password" ${authTab === 'password' ? '' : 'hidden'}>
            <form id="passwordForm">
              <div class="form-grid">
                <div class="field span-2">
                  <label for="loginIdentity">登录身份</label>
                  <select class="select" id="loginIdentity" name="login_identity">
                    <option value="livis" ${loginIdentity === 'livis' ? 'selected' : ''}>理想同学 · 独立登录位（推荐）</option>
                    <option value="lixiang" ${loginIdentity === 'lixiang' ? 'selected' : ''}>理想汽车 · 主 App 登录位</option>
                  </select>
                  <span class="hint">选「理想同学」使用单独 OAuth client 和独立的理想同学验证页，不占用手机「理想汽车」App 的登录位。首次在新设备登录仍需完成一次官方短信验证；同一设备后续复用信任，通常无需重复验证。</span>
                </div>
                <div class="field"><label for="loginPhone">手机号</label><input class="input" id="loginPhone" name="phone" inputmode="tel" autocomplete="tel" placeholder="+86 138…"></div>
                <div class="field"><label for="loginPassword">密码</label><input class="input" id="loginPassword" name="password" type="password" autocomplete="current-password" placeholder="账号密码"></div>
              </div>
              <div class="notice mt-12">${icon('shield')}<div>手机号和密码用于 PAKE 登录，<strong>不会写入本地数据库</strong>。新设备若触发短信风控，会弹出引导：在理想官方页面完成滑块与短信验证后，软件自动用同一 device_id 继续登录。短信验证码只在官方页面输入。</div></div>
              <div class="form-actions"><span class="note">密码仅在验证期间临时存放在内存中（最长 15 分钟），成功、取消或到期即清除。想与手机 App 同时在线，请选择「理想同学」登录位。</span><button class="btn btn-primary" type="submit" id="passwordSubmit">${icon('key')} 登录 / 继续短信验证</button></div>
            </form>
          </div>
          <div class="auth-pane" data-auth-pane="token" ${authTab === 'token' ? '' : 'hidden'}>
            <form id="tokenForm">
              <div class="field"><label for="accessTokenInput">access_token</label><textarea class="input mono" id="accessTokenInput" name="access_token" rows="2" placeholder="主 Bearer，也是 travel / 充电接口的 x-chj-token"></textarea></div>
              <div class="field mt-12"><label for="refreshTokenInput">refresh_token <span class="hint">可选，用于自动续期</span></label><input class="input mono" id="refreshTokenInput" name="refresh_token" autocomplete="off" placeholder="留空则不自动续期"></div>
              <div class="field mt-12"><label for="xdevInput">device_id / xdev <span class="hint">与令牌绑定设备一致时最稳</span></label><input class="input mono" id="xdevInput" name="xdev" autocomplete="off" placeholder="32 位设备标识，留空则使用已有设备或新建设备"></div>
              <div class="field mt-12"><label for="tokenIdentity">令牌所属登录身份</label><select class="select" id="tokenIdentity" name="login_identity"><option value="lixiang" ${tokenIdentity === 'lixiang' ? 'selected' : ''}>理想汽车（主 App）</option><option value="livis" ${tokenIdentity === 'livis' ? 'selected' : ''}>理想同学（LISA- 令牌）</option></select><span class="hint">自动派生签名身份时使用；已有 hac_key/key_id 时原样保存。</span></div>
              <details class="advanced">
                <summary>已有 x-chj 签名身份？手动填写 hac_key 与 key_id</summary>
                <div class="form-grid">
                  <div class="field span-2"><label for="hacKeyInput">hac_key</label><input class="input mono" id="hacKeyInput" name="hac_key" autocomplete="off" placeholder="64 位 hex 或 base64，留空自动派生"></div>
                  <div class="field span-2"><label for="keyIdInput">key_id</label><input class="input mono" id="keyIdInput" name="key_id" autocomplete="off" placeholder="服务端下发的 keyId，留空自动派生"></div>
                </div>
              </details>
              <div class="form-actions"><span class="note">令牌导入会先调用 keySuite 派生本设备签名身份；不填写 hac_key/key_id 时至少需要有效的 access_token。</span><button class="btn btn-primary" type="submit" id="tokenSubmit">${icon('shield')} 保存令牌</button></div>
            </form>
          </div>
        </section>

        <section class="card form-card">
          <div class="section-head"><div><h3>隐私与维护</h3><p>本地数据、登录态与重置</p></div><span class="source-tag">LOCAL</span></div>
          <div class="kv-list">
            <div class="kv-item"><span>保存位置</span><strong>本机应用数据目录（li_energy.sqlite3）</strong></div>
            <div class="kv-item"><span>凭据保护</span><strong>Fernet 加密；密钥保存在同一数据目录</strong></div>
            <div class="kv-item"><span>当前数据模式</span><strong>${q.mode === 'demo' ? '演示数据' : (q.mode === 'live' ? '真实 / 导入数据' : '空')}</strong></div>
            <div class="kv-item"><span>最近同步</span><strong>${fmtTime(q.last_sync_at)}</strong></div>
          </div>
          <div class="notice mt-16">${icon('info')}<div>这不是官方软件，接口来自公开逆向资料，可能随 App 版本失效。请只用于本人账号与本人车辆，保持低频同步。</div></div>
          <div class="form-actions">
            <a class="btn" href="/api/export/monthly.csv">${icon('download')} 导出月度 CSV</a>
            <button class="btn btn-danger" type="button" data-action="reset-all">${icon('trash')} 清空全部数据与登录态</button>
          </div>
        </section>
      </div>`;
    // Balance the desktop cards into two independent columns so tall cards do
    // not leave holes in a row-aligned grid. On small screens CSS makes the
    // columns `display: contents` and orders the cards logically.
    const settingsGrid = panel.querySelector('.settings-grid');
    if (settingsGrid) {
      const settingsKeys = {
        '车辆信息': 'vehicle',
        '剩余电量口径': 'battery',
        '累计值校准': 'calibration',
        '账号连接': 'account',
        '隐私与维护': 'privacy',
      };
      const cards = Array.from(settingsGrid.children).filter((node) => node.tagName === 'SECTION');
      const cardByKey = {};
      cards.forEach((card) => {
        const heading = card.querySelector('h3');
        const key = settingsKeys[(heading?.textContent || '').trim()];
        if (!key) return;
        card.dataset.settingsCard = key;
        cardByKey[key] = card;
      });
      settingsGrid.innerHTML = '';
      [['vehicle', 'calibration', 'privacy'], ['battery', 'account']].forEach((keys) => {
        const column = document.createElement('div');
        column.className = 'settings-column';
        keys.forEach((key) => {
          if (cardByKey[key]) column.appendChild(cardByKey[key]);
        });
        settingsGrid.appendChild(column);
      });
    }
    const batteryGroup = $('#batteryForm .segmented');
    if (batteryGroup) applyBatteryMode(batteryGroup, batteryMode);
  }

  // ------------------------------------------------------------------ battery modal
  function openBatteryModal() {
    const o = state.overview;
    if (!o) return;
    const b = o.battery;
    const mode = b.mode || 'soc';
    const capacity = b.capacity_kwh || '';
    const soc = b.soc_pct || '';
    const remaining = b.remaining_kwh != null ? b.remaining_kwh : '';
    openModal(`${modalHead('手动更新当前剩余电量', '通常同步会自动读取最新 SOC；这里用于接口不可用时手动覆盖。')}
      <form id="batteryModalForm" data-battery-mode-group data-mode="${mode}">
        <div class="segmented" data-battery-mode-group data-mode="${mode}">
          <button type="button" class="${mode === 'soc' ? 'is-active' : ''}" data-battery-mode="soc">SOC × 电池容量</button>
          <button type="button" class="${mode === 'direct' ? 'is-active' : ''}" data-battery-mode="direct">直接填写剩余 kWh</button>
        </div>
        <div class="mt-16">${batteryFields('modalBattery', { capacity, soc, remaining, mode })}</div>
        <div class="modal-actions"><button class="btn" type="button" data-action="close-modal">取消</button><button class="btn btn-primary" type="submit">${icon('check')} 更新并重算</button></div>
      </form>`, 'modal-sm');
    const batteryGroup = $('#batteryModalForm .segmented');
    if (batteryGroup) applyBatteryMode(batteryGroup, mode);
  }

  // ------------------------------------------------------------------ actions
  async function handleLoadDemo() {
    const doLoad = async () => {
      try {
        const data = await api('/api/demo', { method: 'POST' });
        state.overview = data.overview;
        state.settings = null;
        state.dataSource = null;
        state.selectedMonth = null;
        closeModal();
        updateTopbar();
        toast('演示数据已载入，所有数字都可以点击查看');
        await navigate('overview');
      } catch (error) {
        toast(error.message, 'error');
      }
    };
    if (state.overview && state.overview.mode !== 'empty') {
      confirmModal({
        title: '载入演示数据？',
        message: '会覆盖当前的本地里程/充电数据，并把 VIN 改为演示车辆；账号令牌会保留。',
        confirmText: '覆盖并载入演示',
        onConfirm: doLoad,
      });
    } else {
      await doLoad();
    }
  }

  async function logout() {
    confirmModal({
      title: '退出账号连接？',
      message: '只清除本机保存的令牌和签名身份，已经同步的里程与充电数据会保留。',
      confirmText: '退出连接',
      onConfirm: async () => {
        try {
          await api('/api/auth/logout', { method: 'POST' });
          closeModal();
          toast('已退出账号连接');
          await loadOverview();
          await loadSettings();
        } catch (error) { toast(error.message, 'error'); }
      },
    });
  }

  function openResetModal() {
    confirmModal({
      title: '清空全部本地数据？',
      message: '会删除所有里程、每日数据、充电记录、接口快照、登录令牌和设置，且不可恢复。建议先导出 CSV。',
      confirmText: '全部清空',
      danger: true,
      onConfirm: async () => {
        try {
          const data = await api('/api/reset', { method: 'POST', body: { confirm: true } });
          closeModal();
          state.overview = data.overview;
          state.settings = null;
          state.dataSource = null;
          state.selectedMonth = null;
          state.syncing = false;
          state.syncRun = null;
          updateTopbar();
          toast('已清空本地数据与登录态');
          await navigate('overview');
        } catch (error) { toast(error.message, 'error'); }
      },
    });
  }

  async function submitSettingsForm(form, body, button, successText) {
    return withBusy(button, async () => {
      try {
        const data = await api('/api/settings', { method: 'POST', body });
        toast(data.message || successText);
        await loadOverview();
        await loadSettings();
      } catch (error) {
        toast(error.message, 'error');
      }
    }, '保存中…');
  }

  async function afterAuthSuccess(connection) {
    toast(`已连接：${connection.account_label || '理想账号'}`);
    await loadOverview();
    await loadSettings();
    const o = state.overview;
    if (o && o.mode !== 'demo' && o.vehicle && o.vehicle.vin_masked && o.connection && o.connection.ready) {
      await startSync();
    } else if (o && o.mode === 'demo') {
      toast('登录成功。当前仍是演示 VIN，请在车辆信息里改成真实 VIN 再同步。');
    }
  }

  // ------------------------------------------------------------------ SMS verification (official H5 assist)
  function updateSmsModalStatus(data, options = {}) {
    const box = $('#smsStatus');
    if (box) {
      const kind = data.status === 'success' ? 'is-ok'
        : (data.status === 'error' || data.status === 'expired') ? 'is-error'
          : (data.status === 'needs_retry' ? 'is-warn' : 'is-pending');
      box.className = `sms-status ${kind}`;
      box.innerHTML = `<span class="sms-dot"></span><span>${escapeHtml(data.message || '等待官方页面验证…')}</span>`;
    }
    const attempts = $('#smsAttempts');
    if (attempts) {
      attempts.textContent = data.attempts > 0 ? `已自动检测 ${data.attempts} 次` : '尚未开始检测';
    }
    const retry = $('[data-action="sms-retry"]');
    if (retry) {
      retry.disabled = Boolean(options.disabled);
      retry.classList.toggle('is-loading', Boolean(options.disabled));
    }
  }

  function openSmsModal(challenge) {
    state.smsChallenge = {
      id: challenge.id,
      timer: null,
      started: false,
      verifyUrl: challenge.verify_url || '',
    };
    const livis = challenge.login_identity === 'livis';
    const title = livis ? '理想同学登录 · 首次设备验证' : '新设备需要短信验证';
    const subtitle = livis
      ? '新设备首次登录理想同学独立位，官方仍会要求一次短信验证；验证页使用理想同学自己的登录流程。'
      : '理想账号的风控要求这台设备先完成一次安全验证。';
    const step1 = livis
      ? '点击下方「打开验证页」，用同一手机号登录理想同学官方页面。'
      : '点击下方「打开官方验证页」，用同一手机号登录理想官方页面。';
    const step2 = livis
      ? '在官方页面完成滑块验证并输入短信验证码。首次新设备需要这一次验证，完成后本机复用设备信任，通常不再重复验证。'
      : '在官方页面完成滑块验证，获取并输入短信验证码，完成官方登录。';
    openModal(`${modalHead(title, subtitle)}
      <div class="sms-steps">
        <div class="sms-step"><b>1</b><span>${step1}</span></div>
        <div class="sms-step"><b>2</b><span>${step2}</span></div>
        <div class="sms-step"><b>3</b><span>回到本窗口。软件会用同一 device_id 自动检测设备是否已受信任，成功后继续换取 token。</span></div>
      </div>
      <div class="sms-open-row">
        <a class="btn btn-primary" href="${escapeHtml(challenge.verify_url || '')}" target="_blank" rel="noopener noreferrer" data-sms-open>${icon('link')} 打开官方验证页</a>
        <a class="btn" href="${escapeHtml(challenge.alt_url || '')}" target="_blank" rel="noopener noreferrer" data-sms-open>备用地址</a>
      </div>
      <div class="sms-status is-pending" id="smsStatus">
        <span class="sms-dot"></span><span>${escapeHtml(challenge.message || '等待你在理想官方页面完成滑块与短信验证。')}</span>
      </div>
      <div class="row-between mt-12">
        <span class="small muted" id="smsAttempts">尚未开始检测</span>
        <div class="row">
          <button class="btn btn-small" type="button" data-action="sms-retry">${icon('refresh', 'btn-icon')} 我已验证，立即检测</button>
          <button class="btn btn-small btn-ghost" type="button" data-action="close-modal">取消</button>
        </div>
      </div>
      <div class="notice mt-16">${icon('shield')}<div>短信验证码只在<strong>理想官方页面</strong>输入，本软件不读取、不保存验证码。为了让同一设备完成后续 token 换取，手机号和密码会在内存中暂存，验证成功、取消或 15 分钟到期后立即清除。</div></div>`, 'modal-sm');
  }

  function scheduleSmsPoll(delay = 3500) {
    const sms = state.smsChallenge;
    if (!sms) return;
    window.clearTimeout(sms.timer);
    sms.timer = window.setTimeout(() => pollSmsChallenge(false), delay);
  }

  function startSmsPolling(force = false, delay = 0) {
    const sms = state.smsChallenge;
    if (!sms) return;
    sms.started = true;
    window.clearTimeout(sms.timer);
    if (delay > 0) {
      sms.timer = window.setTimeout(() => pollSmsChallenge(force), delay);
    } else {
      pollSmsChallenge(force);
    }
  }

  async function pollSmsChallenge(force = false) {
    const sms = state.smsChallenge;
    if (!sms) return;
    const currentId = sms.id;
    const retry = $('[data-action="sms-retry"]');
    updateSmsModalStatus({ status: 'pending', message: '正在检测设备信任状态…', attempts: 0 }, { disabled: true });
    try {
      const data = await api('/api/auth/sms/status', {
        method: 'POST',
        body: { challenge_id: currentId, force },
      });
      if (!state.smsChallenge || state.smsChallenge.id !== currentId) return;
      updateSmsModalStatus(data);
      if (data.status === 'success' && data.connection) {
        window.clearTimeout(state.smsChallenge.timer);
        state.smsChallenge = null;
        closeModal();
        await afterAuthSuccess(data.connection);
        return;
      }
      if (data.status === 'pending') {
        scheduleSmsPoll(3500);
      } else if (retry) {
        retry.disabled = false;
        retry.classList.remove('is-loading');
      }
    } catch (error) {
      if (state.smsChallenge && state.smsChallenge.id === currentId) {
        updateSmsModalStatus({ status: 'pending', message: `检测暂时失败：${error.message}`, attempts: 0 });
        scheduleSmsPoll(5000);
      }
    }
  }

  // ------------------------------------------------------------------ global events
  function handleChartPointer(event) {
    const target = event.target;
    const hit = target instanceof Element ? target.closest('.chart-hit') : null;
    if (!hit) {
      hideChartTooltips();
      return;
    }
    showChartTooltip(hit, event.clientX, event.clientY);
  }

  document.addEventListener('pointermove', handleChartPointer);
  document.addEventListener('pointerdown', handleChartPointer);
  document.addEventListener('focusin', (event) => {
    const target = event.target;
    const hit = target instanceof Element ? target.closest('.chart-hit') : null;
    if (!hit) return;
    const rect = hit.getBoundingClientRect();
    showChartTooltip(hit, rect.left + rect.width / 2, rect.top + Math.min(rect.height / 2, 120));
  });
  document.addEventListener('focusout', (event) => {
    if (event.target instanceof Element && event.target.closest('.chart-hit')) hideChartTooltips();
  });
  document.addEventListener('mouseleave', hideChartTooltips);
  window.addEventListener('blur', hideChartTooltips);
  window.addEventListener('scroll', hideChartTooltips, { passive: true });

  document.addEventListener('click', async (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;

    if (target.matches('[data-modal-backdrop]')) {
      closeModal();
      return;
    }
    const actionEl = target.closest('[data-action]');
    if (actionEl) {
      const action = actionEl.dataset.action;
      if (action === 'close-modal') { closeModal(); return; }
      if (action === 'go-settings') { await navigate('settings'); return; }
      if (action === 'go-monthly') { await navigate('monthly'); return; }
      if (action === 'load-demo') { await handleLoadDemo(); return; }
      if (action === 'edit-battery') { openBatteryModal(); return; }
      if (action === 'refresh-soc') { await refreshSoc(); return; }
      if (action === 'sync-now') { await startSync(); return; }
      if (action === 'reload-data') { await loadDataSource(); return; }
      if (action === 'open-month') {
        state.selectedMonth = actionEl.dataset.month || null;
        await navigate('monthly');
        return;
      }
      if (action === 'select-month') {
        state.selectedMonth = actionEl.dataset.month || state.selectedMonth;
        const select = $('#monthSelect');
        if (select) select.value = state.selectedMonth;
        const row = (state.overview.monthly || []).find((item) => item.label === state.selectedMonth);
        renderMonthDetail(row);
        return;
      }
      if (action === 'charge-details') {
        await openChargeDetails(Number(actionEl.dataset.year), Number(actionEl.dataset.month));
        return;
      }
      if (action === 'logout') { await logout(); return; }
      if (action === 'sms-retry') { startSmsPolling(true, 0); return; }
      if (action === 'reset-all') { openResetModal(); return; }
      if (action === 'confirm-modal') {
        const callback = state.pendingConfirm;
        state.pendingConfirm = null;
        if (typeof callback === 'function') await callback();
        return;
      }
    }

    const smsOpen = target.closest('[data-sms-open]');
    if (smsOpen) {
      // Let the link open the official page in a new tab, then start checking
      // the device-trust state with the same device id.
      startSmsPolling(false, 1200);
      return;
    }

    const authTab = target.closest('[data-auth-tab]');
    if (authTab) {
      const wrap = authTab.closest('[data-auth-tabs]');
      state.authTab = authTab.dataset.authTab;
      $$('[data-auth-tab]', wrap).forEach((button) => button.classList.toggle('is-active', button === authTab));
      const card = authTab.closest('.form-card');
      $$('[data-auth-pane]', card).forEach((pane) => { pane.hidden = pane.dataset.authPane !== state.authTab; });
      return;
    }

    const batteryButton = target.closest('[data-battery-mode]');
    if (batteryButton) {
      const group = batteryButton.closest('[data-battery-mode-group]');
      if (group) {
        event.preventDefault();
        applyBatteryMode(group, batteryButton.dataset.batteryMode);
      }
      return;
    }

    if (target.closest('#mobileMenu')) { openSidebar(); return; }
    if (target.closest('#sidebarScrim')) { closeSidebar(); return; }
    const nav = target.closest('.nav-item');
    if (nav && nav.dataset.view) { await navigate(nav.dataset.view); return; }
    if (target.closest('#syncButton')) { await startSync(); return; }
  });

  document.addEventListener('change', async (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;
    if (target.id === 'monthSelect') {
      state.selectedMonth = target.value;
      const row = (state.overview.monthly || []).find((item) => item.label === state.selectedMonth);
      renderMonthDetail(row);
      return;
    }
    if (target.id === 'importFile') {
      const file = target.files && target.files[0];
      const label = $('#importFileName');
      if (label) label.textContent = file ? `${file.name} · ${(file.size / 1024).toFixed(1)} KB` : '选择 CSV 文件';
    }
  });

  document.addEventListener('input', (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;
    if (target.matches('#batteryForm [name], #batteryModalForm [name]')) {
      const group = target.closest('[data-battery-mode-group]');
      if (group) updateBatteryPreview(group);
    }
  });

  document.addEventListener('submit', async (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    const submitter = event.submitter || form.querySelector('button[type="submit"]');
    const formId = form.id;

    if (formId === 'vehicleForm') {
      event.preventDefault();
      await submitSettingsForm(form, {
        vin: $('#vinInput').value.trim(),
        platform: $('#platformSelect').value,
        app_version: $('#appVersionInput').value.trim(),
      }, submitter, '车辆信息已保存');
      return;
    }

    if (formId === 'batteryForm') {
      event.preventDefault();
      const group = form.querySelector('[data-battery-mode-group]');
      const mode = group ? group.dataset.mode : 'soc';
      const fd = new FormData(form);
      await submitSettingsForm(form, {
        remaining_mode: mode,
        battery_capacity_kwh: fd.get('battery_capacity_kwh') || '0',
        soc_pct: fd.get('soc_pct') || '0',
        remaining_kwh: fd.get('remaining_kwh') || '0',
      }, submitter, '电量口径已保存');
      return;
    }

    if (formId === 'calibrationForm') {
      event.preventDefault();
      const fd = new FormData(form);
      await submitSettingsForm(form, {
        manual_total_charge_kwh: String(fd.get('manual_total_charge_kwh') || ''),
        manual_total_km: String(fd.get('manual_total_km') || ''),
      }, submitter, '校准值已保存');
      return;
    }

    if (formId === 'batteryModalForm') {
      event.preventDefault();
      const group = form.querySelector('[data-battery-mode-group]');
      const mode = group ? group.dataset.mode : 'soc';
      const fd = new FormData(form);
      await withBusy(submitter, async () => {
        try {
          await api('/api/settings', { method: 'POST', body: {
            remaining_mode: mode,
            battery_capacity_kwh: fd.get('battery_capacity_kwh') || '0',
            soc_pct: fd.get('soc_pct') || '0',
            remaining_kwh: fd.get('remaining_kwh') || '0',
          } });
          closeModal();
          toast('剩余电量已更新，能耗已重算');
          await loadOverview();
        } catch (error) { toast(error.message, 'error'); }
      }, '更新中…');
      return;
    }

    if (formId === 'passwordForm') {
      event.preventDefault();
      const fd = new FormData(form);
      await withBusy(submitter, async () => {
        try {
          const data = await api('/api/auth/password', { method: 'POST', body: {
            phone: String(fd.get('phone') || '').trim(),
            password: String(fd.get('password') || ''),
            login_identity: String(fd.get('login_identity') || 'lixiang'),
          } });
          form.querySelector('#loginPassword').value = '';
          if (data.sms_required && data.challenge) {
            openSmsModal(data.challenge);
            return;
          }
          await afterAuthSuccess(data.connection);
        } catch (error) {
          toast(error.message, 'error');
        }
      }, '登录中…');
      return;
    }

    if (formId === 'tokenForm') {
      event.preventDefault();
      const fd = new FormData(form);
      await withBusy(submitter, async () => {
        try {
          const data = await api('/api/auth/token', { method: 'POST', body: {
            access_token: String(fd.get('access_token') || '').trim(),
            refresh_token: String(fd.get('refresh_token') || '').trim(),
            xdev: String(fd.get('xdev') || '').trim(),
            hac_key: String(fd.get('hac_key') || '').trim(),
            key_id: String(fd.get('key_id') || '').trim(),
            login_identity: String(fd.get('login_identity') || 'lixiang'),
          } });
          await afterAuthSuccess(data.connection);
        } catch (error) { toast(error.message, 'error'); }
      }, '保存中…');
      return;
    }

    if (formId === 'importForm') {
      event.preventDefault();
      const fileInput = $('#importFile');
      const file = fileInput && fileInput.files && fileInput.files[0];
      if (!file) { toast('请先选择一个 CSV 文件', 'error'); return; }
      const fd = new FormData();
      fd.append('file', file);
      await withBusy(submitter, async () => {
        try {
          const data = await api('/api/import/daily', { method: 'POST', formData: fd });
          state.overview = data.overview;
          toast(`已导入 ${data.imported} 天每日数据`);
          updateTopbar();
          await loadDataSource();
        } catch (error) { toast(error.message, 'error'); }
      }, '导入中…');
    }
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') { closeModal(); closeSidebar(); }
  });

  // ------------------------------------------------------------------ boot
  function hydrateStaticIcons() {
    $$('[data-icon]').forEach((el) => { el.innerHTML = ICONS[el.dataset.icon] || ''; });
  }

  function supportsFlexGap() {
    const probe = document.createElement('div');
    probe.style.display = 'flex';
    probe.style.flexDirection = 'column';
    probe.style.rowGap = '1px';
    probe.appendChild(document.createElement('div'));
    probe.appendChild(document.createElement('div'));
    document.body.appendChild(probe);
    const supported = probe.scrollHeight === 1;
    probe.remove();
    return supported;
  }

  async function boot() {
    if (!supportsFlexGap()) document.documentElement.classList.add('no-flex-gap');
    hydrateStaticIcons();
    const initial = (window.location.hash || '').replace('#', '');
    state.view = VIEW_META[initial] ? initial : 'overview';
    $$('.nav-item').forEach((item) => item.classList.toggle('is-active', item.dataset.view === state.view));
    $$('[data-view-panel]').forEach((panel) => { panel.hidden = panel.dataset.viewPanel !== state.view; });
    $('#pageTitle').textContent = VIEW_META[state.view].title;
    $('#pageEyebrow').textContent = VIEW_META[state.view].eyebrow;
    $('#view-overview').innerHTML = emptyState('正在读取账本…', '本机数据与登录状态马上就好');
    try {
      await loadOverview();
      await initSyncState();
      if (state.view === 'settings') await loadSettings();
      if (state.view === 'data') await loadDataSource();
      if (!state.overview || state.overview.mode === 'empty') {
        // make the onboarding immediately usable even if the first overview call
        // returned before sync state hydration
        updateTopbar();
      }
    } catch (error) {
      $('#view-overview').innerHTML = emptyState('无法读取本地账本', error.message, '<button class="btn" type="button" data-action="reload-page">重新加载</button>');
      toast(error.message, 'error');
    }
    state.initialized = true;
    if (state.overview && state.overview.mode === 'live'
        && state.overview.connection && state.overview.connection.ready) {
      // Read the live SOC on page open as well as during a full cloud sync,
      // so an existing connection does not require the user to press anything.
      refreshSoc({ silent: true });
    }
  }

  document.addEventListener('click', (event) => {
    const target = event.target;
    if (target instanceof Element && target.closest('[data-action="reload-page"]')) window.location.reload();
  });

  window.addEventListener('hashchange', async () => {
    const next = (window.location.hash || '').replace('#', '');
    if (VIEW_META[next] && next !== state.view) await navigate(next);
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
