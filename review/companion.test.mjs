import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {inspect, parsePermit, selectedPassage} from '../companion/selection.mjs';

function request() {
  return {reader_id: 'a'.repeat(32), case_id: 'b'.repeat(32), purpose: 'sales',
          destination: 'local-only', state: 'active', url: 'https://notice.example.ir/public/42',
          expires_at: new Date(Date.now() + 300000).toISOString()};
}

test('no host access, storage, clipboard or background work', () => {
  const manifest = JSON.parse(readFileSync(new URL('../companion/manifest.json', import.meta.url)));
  assert.deepEqual(manifest.permissions, ['activeTab', 'scripting']);
  for (const key of ['background', 'host_permissions', 'content_scripts', 'optional_permissions']) {
    assert.equal(manifest[key], undefined);
  }
  assert.match(manifest.content_security_policy.extension_pages, /connect-src 'none'/);
});

test('reject search, credentials, query strings, revoked or expired grants', () => {
  for (const changes of [{state:'revoked'}, {destination:'cloud'}, {url:'https://google.com/search'},
    {url:'https://x.example/?id=42'}, {url:'https://name@x.example/'}, {expires_at:'yesterday'},
    {expires_at:new Date(0).toISOString()}, {extra:'command'}]) {
    assert.throws(() => parsePermit(JSON.stringify({...request(), ...changes})));
  }
});

test('only URL and deadline enter the isolated frame, with recheck pinned to the document', async () => {
  const permit = parsePermit(JSON.stringify(request()));
  let count = 0;
  const tab = {url:permit.url, id:2};
  const frame = {frameId:0, documentId:'doc-01', result:{url:permit.url, title:'خبر', excerpt:'اطلاعیه'}};
  const api = {
    tabs:{query: async filter => {
      assert.deepEqual(filter, {active:true, currentWindow:true});
      return [tab];
    }},
    scripting:{executeScript: async input => {
      count++;
      const target = count === 2 ? {tabId:2, documentIds:['doc-01']} : {tabId:2};
      assert.deepEqual(input, {target, func:selectedPassage, args:[permit.url, Date.parse(permit.expires_at)]});
      return [frame];
    }},
  };
  const selection = await inspect(permit, api);
  assert.equal(selection.excerpt, 'اطلاعیه');
  assert.deepEqual(await inspect(permit, api, selection), selection);
  tab.url = 'https://other.example/';
  await assert.rejects(inspect(permit, api));
  assert.equal(count, 2);
  tab.url = permit.url;
  frame.result.url = 'https://other.example/';
  await assert.rejects(inspect(permit, api));
  frame.result.url = permit.url;
  frame.frameId = 1;
  await assert.rejects(inspect(permit, api));
});

test('redirects and elapsed permission stop before any access to selected text', () => {
  const grant = request();
  let reads = 0;
  globalThis.window = {getSelection: () => { reads++; return null; }};
  globalThis.location = {href: 'https://notice.example.ir/other'};
  try {
    assert.equal(selectedPassage(grant.url, Date.now() + 10000), null);
    globalThis.location.href = grant.url;
    assert.equal(selectedPassage(grant.url, Date.now() - 1), null);
    assert.equal(reads, 0);
  } finally {
    delete globalThis.window;
    delete globalThis.location;
  }
});

test('reject switching tabs during a read and before a second inspection', async () => {
  const permit = request();
  let id = 1, reads = 0;
  const api = {
    tabs:{query: async () => [{url:permit.url, id}]},
    scripting:{executeScript: async () => {
      reads++;
      id++;
      return [{frameId:0, documentId:'doc-01', result:{url:permit.url, title:'test', excerpt:'sample'}}];
    }},
  };
  await assert.rejects(inspect(permit, api));
  await assert.rejects(inspect(permit, api, {tab_id:1, document_id:'doc-01'}));
  assert.equal(reads, 1);
});

test('accept journal UTC microseconds and reject invalid purpose or host labels', () => {
  const grant = request();
  grant.expires_at = grant.expires_at.replace('Z', '000+00:00');
  assert.deepEqual(parsePermit(JSON.stringify(grant)), grant);
  for (const change of [{purpose: 'a query'}, {url: 'https://-bad.example/path'},
                        {url: 'https://127.0.0.1/'}, {url: 'https://a..example/'},
                        {expires_at: new Date(Date.now() + 60000).toUTCString()}]) {
    assert.throws(() => parsePermit(JSON.stringify({...grant, ...change})));
  }
});
