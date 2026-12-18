/* Fn收藏夹同步 · 插件面板（v1.0.0）
   连接、同步策略、运行状态、历史备份、其他设备拉取全部收在这一个面板里，
   不再打开独立的设置页；所有控件一屏可见，没有下拉菜单。 */

import {
  getConfig, normalizeServerUrl, endpointLabel, isConfigured, hasExplicitPort,
  countBookmarks, getSyncTree
} from './shared.js';

const $ = id => document.getElementById(id);
$('version').textContent = 'v' + chrome.runtime.getManifest().version;

let cfg = null;
let snapId = 0;
let pullDevice = '';          // '' = 全部设备
let snapshotsLoaded = false;
let devicesLoaded = false;
let strategyTouchedAt = 0;    // 防止启动期 refresh() 覆盖刚改的策略

/* 用户正在编辑的连接字段不被后台刷新覆盖 */
const dirty = { conn: false };
['serverUrl', 'serverUrlAlt', 'username', 'password', 'deviceName'].forEach(id => {
  $(id).addEventListener('input', () => { dirty.conn = true; });
});

function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}

function fmt(iso) {
  if (!iso) return '尚未同步';
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  const p = n => (n < 10 ? '0' : '') + n;
  const today = new Date();
  const sameDay = d.toDateString() === today.toDateString();
  return (sameDay ? '今天 ' : (d.getMonth() + 1) + '/' + d.getDate() + ' ') +
    p(d.getHours()) + ':' + p(d.getMinutes());
}

function send(msg) {
  return new Promise(resolve => {
    chrome.runtime.sendMessage(msg, r => resolve(r || { ok: false, error: '无响应' }));
  });
}

function notice(text, bad) {
  const el = $('notice');
  el.textContent = text || '';
  el.className = 'notice' + (bad ? ' bad' : '') + (text ? '' : ' hidden');
  if (text) {
    clearTimeout(el._t);
    el._t = setTimeout(() => { el.className = 'notice hidden'; }, bad ? 20000 : 4000);
  }
}

function setState(kind, text) {
  $('stateBadge').className = 'state ' + kind;
  $('stateText').textContent = text;
}

function showOk(text) {
  $('okBox').textContent = text;
  $('okBox').classList.remove('hidden');
  $('errorBox').classList.add('hidden');
}

function showError(text) {
  $('errorBox').textContent = text;
  $('errorBox').classList.remove('hidden');
  $('okBox').classList.add('hidden');
}

/* ------------------------------------------------------------------ */
/* 同步策略                                                            */
/* ------------------------------------------------------------------ */

function strategyState(text, kind) {
  const el = $('strategyState');
  el.textContent = text;
  el.className = 'save-state' + (kind ? ' ' + kind : '');
}

function collectStrategy() {
  return {
    autoSync: $('autoSync').checked,
    intervalMinutes: Number($('interval').value) || 15,
    syncOnChange: $('syncOnChange').checked,
    pullEnabled: $('pullEnabled').checked
  };
}

function markInterval(min) {
  const v = String(min);
  $('interval').value = v;
  document.querySelectorAll('#intervalSeg button').forEach(b => {
    b.classList.toggle('active', b.dataset.min === v);
  });
}

async function saveStrategy(auto) {
  const data = collectStrategy();
  strategyState('正在保存…');
  const r = await send({ type: 'SAVE_STRATEGY', ...data });
  if (!r.ok) {
    strategyState('保存失败：' + r.error, 'bad');
    return false;
  }
  cfg = { ...(cfg || {}), ...data };
  strategyState(auto ? '✓ 已自动保存' : '✓ 策略已保存', 'ok');
  return true;
}

['autoSync', 'syncOnChange', 'pullEnabled'].forEach(id => {
  $(id).addEventListener('change', () => {
    strategyTouchedAt = Date.now();
    saveStrategy(true);
  });
});

$('intervalSeg').addEventListener('click', e => {
  const b = e.target.closest('button[data-min]');
  if (!b) return;
  if (b.classList.contains('active')) return;
  markInterval(b.dataset.min);
  strategyTouchedAt = Date.now();
  saveStrategy(true);
});

/* ------------------------------------------------------------------ */
/* 连接配置                                                            */
/* ------------------------------------------------------------------ */

function fill(c) {
  cfg = c;
  if (!dirty.conn) {
    $('serverUrl').value = c.serverUrl || '';
    $('serverUrlAlt').value = c.serverUrlAlt || '';
    $('username').value = c.username || '';
    $('password').value = c.password || '';
    $('deviceName').value = c.deviceName || '';
    $('deviceHint').textContent = c.deviceKey
      ? '指纹 ' + c.deviceKey.slice(0, 8) + ' · 重装也认回'
      : '与本浏览器绑定';
  }
  if (Date.now() - strategyTouchedAt > 3000) {
    $('autoSync').checked = !!c.autoSync;
    $('syncOnChange').checked = !!c.syncOnChange;
    $('pullEnabled').checked = !!c.pullEnabled;
    markInterval(c.intervalMinutes || 15);
  }
}

function collectConnection() {
  return {
    serverUrl: normalizeServerUrl($('serverUrl').value),
    serverUrlAlt: normalizeServerUrl($('serverUrlAlt').value),
    serverUrls: (cfg && Array.isArray(cfg.serverUrls)) ? cfg.serverUrls : [],
    username: $('username').value.trim(),
    password: $('password').value,
    deviceName: $('deviceName').value.trim()
  };
}

$('togglePassword').addEventListener('click', () => {
  const el = $('password');
  el.type = el.type === 'password' ? 'text' : 'password';
  $('togglePassword').textContent = el.type === 'password' ? '显示' : '隐藏';
});

$('testBtn').addEventListener('click', async () => {
  const data = collectConnection();
  const btn = $('testBtn');
  btn.disabled = true;
  btn.textContent = '测试中…';
  const r = await send({ type: 'TEST_CONNECTION', config: data });
  btn.disabled = false;
  btn.textContent = '测试连接';
  notice(r.ok
    ? '连接成功 · ' + (r.channelLabel || '主地址') +
      (r.usedBase ? '（' + r.usedBase + '）' : '') +
      ' · 账号 ' + (r.user || data.username) + ' · 服务端 v' + (r.version || '')
    : '连接失败：\n' + r.error, !r.ok);
  if (r.ok) await render();
});

$('saveBtn').addEventListener('click', async () => {
  const data = collectConnection();
  if (!data.serverUrl && !data.serverUrlAlt) {
    return notice('请至少填一个地址：内网（含 8765 端口）或外网域名', true);
  }
  if (!data.username) return notice('请填写应用账号', true);
  if (!data.password) return notice('请填写密码', true);
  const btn = $('saveBtn');
  btn.disabled = true;
  btn.textContent = '保存中…';
  const r = await send({ type: 'SAVE_CONFIG', config: data });
  if (!r.ok) {
    btn.disabled = false;
    btn.textContent = '保存并同步';
    return notice('保存失败：' + r.error, true);
  }
  dirty.conn = false;
  await render();
  btn.textContent = '同步中…';
  const s = await send({ type: 'SYNC_NOW', reason: 'manual' });
  btn.disabled = false;
  btn.textContent = '保存并同步';
  await render(true);
  if (!s.ok) return showError('同步失败：' + s.error);
  showOk('已保存并同步 ' + s.bookmarkCount + ' 条书签' +
    (s.pulled ? '，导入 ' + s.pulled + ' 条' : '') +
    (data.serverUrlAlt && !hasExplicitPort(data.serverUrlAlt)
      ? '（外网地址没写端口，已按 8765 一起探测）' : ''));
});

/* ------------------------------------------------------------------ */
/* 状态 / 历史备份 / 其他设备                                          */
/* ------------------------------------------------------------------ */

async function loadSnapshots(force) {
  if (snapshotsLoaded && !force) return;
  const box = $('snapChips');
  const r = await send({ type: 'LIST_SNAPSHOTS' });
  if (!r.ok) {
    box.innerHTML = '<span class="chip muted-chip">备份不可用</span>';
    $('restoreBtn').disabled = true;
    return;
  }
  snapshotsLoaded = true;
  const items = r.items || [];
  if (!items.length) {
    snapId = 0;
    box.innerHTML = '<span class="chip muted-chip">暂无备份</span>';
    $('restoreBtn').disabled = true;
    return;
  }
  if (!items.some(s => s.id === snapId)) snapId = items[0].id;
  box.innerHTML = items.map(s =>
    '<button type="button" class="chip' + (s.id === snapId ? ' active' : '') +
      '" data-snap="' + s.id + '" title="' + esc(s.created_at) + '">' +
      esc(fmt(s.created_at).replace('今天 ', '')) +
      '<small>' + s.count + '</small></button>').join('');
  $('restoreBtn').disabled = false;
}

async function loadPullDevices(force) {
  if (devicesLoaded && !force) return;
  const box = $('pullDevices');
  const r = await send({ type: 'LIST_DEVICES' });
  if (!r.ok) {
    box.innerHTML = '<span class="chip muted-chip">设备不可用</span>';
    return;
  }
  devicesLoaded = true;
  const items = r.items || [];
  if (pullDevice && !items.some(d => d.clientId === pullDevice)) pullDevice = '';
  box.innerHTML =
    '<button type="button" class="chip' + (pullDevice === '' ? ' active' : '') +
      '" data-device="" data-name="全部">全部</button>' +
    items.map(d =>
      '<button type="button" class="chip' + (pullDevice === d.clientId ? ' active' : '') +
        '" data-device="' + esc(d.clientId) + '" data-name="' + esc(d.name) +
        '" title="' + esc(d.name) + ' · ' + esc(d.lastSync || '未同步') + '">' +
        esc(d.name) + '<small>' + d.count + '</small></button>').join('');
  $('pullBtn').disabled = !isConfigured(cfg);
}

async function render(forceLists) {
  const res = await send({ type: 'GET_STATUS' });
  if (!res.ok) { setState('bad', '异常'); return; }
  const { status, configured, config } = res;
  cfg = config;
  fill(config);

  $('userTag').textContent = status.sessionUser || (configured ? '未登录' : '未配置');
  $('lastSync').textContent = status.lastSync ? fmt(status.lastSync) : '尚未同步';
  $('cloudCount').textContent = status.serverTotal != null ? status.serverTotal : '—';
  $('deviceCount').textContent = status.serverDevices != null ? status.serverDevices : '—';

  const ch = $('channelTag');
  if (status.activeEndpoint) {
    ch.textContent = (status.activeKind === 'alternate' ? '外网 · ' : '内网 · ') +
      status.activeEndpoint.replace(/^https?:\/\//, '');
    ch.title = endpointLabel(status.activeKind) + ' · ' + status.activeEndpoint;
  } else {
    ch.textContent = configured ? '待探测' : '—';
    ch.title = '';
  }

  $('syncBtn').disabled = !configured || !!status.syncing;
  $('webBtn').disabled = !configured;
  $('pullBtn').disabled = !configured;
  $('syncBtn').textContent = status.syncing ? '同步中…' : '立即同步';

  if (!configured) setState('idle', '未连接');
  else if (status.syncing) setState('busy', '同步中…');
  else if (status.lastError) setState('bad', '同步失败');
  else if (status.lastSync) setState('good', '已同步');
  else setState('idle', '待首次同步');

  $('errorBox').classList.toggle('hidden', !status.lastError);
  $('errorBox').textContent = status.lastError || '';

  try {
    $('localCount').textContent = countBookmarks(await getSyncTree(config.pullFolderId));
  } catch (e) {
    $('localCount').textContent = '—';
  }

  if (configured) {
    loadSnapshots(!!forceLists);
    loadPullDevices(!!forceLists);
  }
}

$('syncBtn').addEventListener('click', async () => {
  setState('busy', '同步中…');
  $('syncBtn').disabled = true;
  $('syncBtn').textContent = '同步中…';
  $('okBox').classList.add('hidden');
  const r = await send({ type: 'SYNC_NOW', reason: 'manual' });
  if (r.ok === false) {
    await render();
    return showError('同步失败：' + r.error);
  }
  if (r.skipped) return;
  await render(true);
  showOk('已上传 ' + r.bookmarkCount + ' 条书签' + (r.pulled ? '，导入 ' + r.pulled + ' 条' : ''));
});

$('refreshBtn').addEventListener('click', async () => {
  dirty.conn = false;
  await render(true);
  notice('已刷新');
});

$('snapChips').addEventListener('click', e => {
  const b = e.target.closest('.chip[data-snap]');
  if (!b) return;
  snapId = Number(b.dataset.snap);
  $('snapChips').querySelectorAll('.chip').forEach(x =>
    x.classList.toggle('active', Number(x.dataset.snap) === snapId));
});

$('restoreBtn').addEventListener('click', async () => {
  if (!snapId) return showError('请先选一份历史备份');
  const btn = $('restoreBtn');
  btn.disabled = true;
  btn.textContent = '还原中…';
  const r = await send({ type: 'RESTORE_SNAPSHOT', id: snapId });
  btn.disabled = false;
  btn.textContent = '拉回';
  if (!r.ok) return showError('还原失败：' + r.error);
  await render(true);
  showOk(r.imported
    ? '已还原 ' + r.imported + ' 条到「' + r.folder + '」' +
      (r.skipped ? '，跳过 ' + r.skipped + ' 条已存在' : '')
    : '这份备份里的网址都已存在');
});

$('pullDevices').addEventListener('click', e => {
  const b = e.target.closest('.chip[data-device]');
  if (!b) return;
  pullDevice = b.dataset.device || '';
  $('pullDevices').querySelectorAll('.chip').forEach(x =>
    x.classList.toggle('active', (x.dataset.device || '') === pullDevice));
});

$('pullBtn').addEventListener('click', async () => {
  const active = $('pullDevices').querySelector('.chip.active');
  const label = pullDevice ? (active ? (active.dataset.name || '所选设备') : '所选设备') : '全部设备';
  const btn = $('pullBtn');
  btn.disabled = true;
  btn.textContent = '拉取中…';
  const r = await send({ type: 'PULL_NOW', clientId: pullDevice });
  btn.disabled = false;
  btn.textContent = '拉取';
  if (!r.ok) return showError('拉取失败：' + r.error);
  await render(true);
  showOk(r.pulled
    ? '已从「' + label + '」导入 ' + r.pulled + ' 条书签'
    : '「' + label + '」没有新书签');
});

$('resetBtn').addEventListener('click', async () => {
  if (!confirm('重置后本机将被当成一台全新设备，旧设备的备份仍保留在 NAS 上，确定继续？')) return;
  await send({ type: 'RESET_CLIENT_ID' });
  await render(true);
  notice('已重置为新设备');
});

$('webBtn').addEventListener('click', async () => {
  const c = cfg || await getConfig();
  const url = normalizeServerUrl(c.activeEndpoint || c.serverUrl || c.serverUrlAlt);
  if (url) chrome.tabs.create({ url });
});

document.addEventListener('visibilitychange', () => {
  if (!document.hidden) render();
});

render();
