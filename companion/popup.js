import {checkTime, inspect, parsePermit} from './selection.mjs';

const element = id => document.getElementById(id);
let preview, timer, generation = 0;

function reset(message = '') {
  generation++;
  clearTimeout(timer);
  preview = null;
  for (const id of ['output', 'issuer', 'locator', 'access']) element(id).value = '';
  for (const id of ['title', 'excerpt', 'scope']) element(id).textContent = '';
  element('details').hidden = element('result').hidden = true;
  element('approved').checked = false;
  element('review').disabled = element('prepare').disabled = false;
  element('status').textContent = message;
}

element('permit').oninput = () => reset();
element('clear').onclick = () => {
  element('permit').value = '';
  reset();
};

element('review').onclick = async () => {
  reset();
  const current = generation;
  element('review').disabled = true;
  try {
    const permit = parsePermit(element('permit').value);
    const selection = await inspect(permit, chrome);
    if (current !== generation) return;
    timer = setTimeout(() => reset('Request expired.'), checkTime(permit));
    preview = {permit, selection};
    element('scope').textContent = [permit.purpose, permit.url, permit.expires_at].join(' · ');
    element('title').textContent = selection.title;
    element('excerpt').textContent = selection.excerpt;
    element('details').hidden = false;
    element('review').disabled = false;
  } catch {
    if (current === generation) reset('Check the request, expiry, original tab and highlighted text.');
  }
};

for (const id of ['issuer', 'locator', 'access', 'approved']) {
  element(id).oninput = () => {
    generation++;
    element('result').hidden = true;
    element('output').value = '';
    element('prepare').disabled = false;
    if (id !== 'approved') element('approved').checked = false;
  };
}

element('prepare').onclick = async () => {
  if (!preview) return;
  const {permit, selection} = preview;
  const current = generation;
  const issuer = element('issuer').value.trim();
  const locator = element('locator').value.trim();
  const access = element('access').value;
  if (!issuer || !locator || !access || !element('approved').checked) {
    element('status').textContent = 'Complete the fields and review the selection.';
    return;
  }
  element('prepare').disabled = true;
  try {
    const latest = await inspect(permit, chrome, selection);
    if (current !== generation) return;
    if (JSON.stringify(latest) !== JSON.stringify(selection)) throw new Error('Changed selection');
    const capture = {...selection, issuer, locator, access, coverage: 'selection',
                     captured_at: new Date().toISOString()};
    element('output').value = JSON.stringify({op: 'reader', action: 'preview',
      case_id: permit.case_id, reader_id: permit.reader_id, capture}, null, 2);
    element('result').hidden = false;
    element('status').textContent = 'Ready for local review. Nothing has been sent.';
    element('output').select();
  } catch {
    if (current === generation) reset('Selection changed or request expired. Preview again.');
  }
};
