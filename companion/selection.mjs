// Runs in the isolated main-frame context. Never pass case data into this function.
export function selectedPassage(expectedUrl, deadline) {
  if (location.href !== expectedUrl || !Number.isFinite(deadline) || Date.now() >= deadline) return null;
  const selection = window.getSelection();
  if (!selection || selection.rangeCount !== 1 || selection.isCollapsed) return null;
  const range = selection.getRangeAt(0);
  const root = range.commonAncestorContainer;
  const parent = root.nodeType === Node.ELEMENT_NODE ? root : root.parentElement;
  const excluded = 'input,textarea,select,button,form,[contenteditable],[hidden],[aria-hidden="true"],script,style';
  if (!parent || parent.closest(excluded) || document.activeElement?.closest(excluded)) return null;
  for (const element of parent.querySelectorAll(excluded)) {
    if (range.intersectsNode(element)) return null;
  }
  const excerpt = selection.toString();
  if (!excerpt.trim() || excerpt.length > 8000 || !document.title.trim() || document.title.length > 300) return null;
  return {url: location.href, title: document.title, excerpt};
}

export function parsePermit(raw) {
  const permit = JSON.parse(raw);
  const fields = ['case_id','destination','expires_at','purpose','reader_id','state','url'];
  if (!permit || Object.keys(permit).sort().join('|') !== fields.join('|') ||
      fields.some(key => typeof permit[key] !== 'string' || !permit[key].trim()) ||
      permit.destination !== 'local-only' || permit.state !== 'active' ||
      !/^[a-f0-9]{32}$/.test(permit.reader_id) || !/^[a-f0-9]{32}$/.test(permit.case_id)) {
    throw new Error('Invalid request');
  }
  const url = new URL(permit.url);
  if (url.protocol !== 'https:' || url.href !== permit.url || url.username || url.password ||
      url.port || url.hostname.split('.').includes('google') || !url.hostname.includes('.') ||
      !/^https:\/\/[a-z0-9.-]+\/[a-zA-Z0-9._~/-]*$/.test(permit.url) || url.pathname.includes('//')) {
    throw new Error('Unsupported address');
  }
  checkTime(permit);
  return permit;
}

export function checkTime(permit) {
  const remaining = Date.parse(permit.expires_at) - Date.now();
  if (!(remaining > 0 && remaining <= 600000)) throw new Error('Inactive request');
  return remaining;
}

export async function inspect(permit, api, previous = null) {
  checkTime(permit);
  const tabs = await api.tabs.query({active: true, currentWindow: true});
  if (tabs.length !== 1 || tabs[0].url !== permit.url || !Number.isInteger(tabs[0].id)) {
    throw new Error('Wrong tab');
  }
  const tabId = tabs[0].id;
  if (previous && previous.tab_id !== tabId) throw new Error('Tab changed');
  const target = previous ? {tabId, documentIds: [previous.document_id]} : {tabId};
  checkTime(permit);
  const frames = await api.scripting.executeScript({
    target, func: selectedPassage, args: [permit.url, Date.parse(permit.expires_at)]
  });
  const frame = frames[0];
  if (frames.length !== 1 || frame.frameId !== 0 || !frame.documentId ||
      (previous && previous.document_id !== frame.documentId) ||
      !frame.result || frame.result.url !== permit.url) throw new Error('Page unavailable');
  const active = await api.tabs.query({active: true, currentWindow: true});
  if (active.length !== 1 || active[0].id !== tabId || active[0].url !== permit.url) {
    throw new Error('Tab changed');
  }
  checkTime(permit);
  return {tab_id: tabId, document_id: frame.documentId, url: permit.url,
          title: frame.result.title, excerpt: frame.result.excerpt};
}
