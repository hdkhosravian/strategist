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

test('only the selected tab, no permit data injected and no cross-document redirects', async () => {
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
      assert.deepEqual(input, {target:{tabId:2}, func:selectedPassage});
      return [frame];
    }},
  };
  assert.equal((await inspect(permit, api)).excerpt, 'اطلاعیه');
  tab.url = 'https://other.example/';
  await assert.rejects(inspect(permit, api));
  assert.equal(count, 1);
  tab.url = permit.url;
  frame.result.url = 'https://other.example/';
  await assert.rejects(inspect(permit, api));
  frame.result.url = permit.url;
  frame.frameId = 1;
  await assert.rejects(inspect(permit, api));
});
