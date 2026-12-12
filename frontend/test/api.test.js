import {test} from 'node:test';
import assert from 'node:assert/strict';
import {request} from '../src/api.js';

test('analysis uses the local API and preserves source text', async t => {
  const payload = {tex:'resume',jd:'role'};
  t.mock.method(globalThis,'fetch', async (url, options) => {
    assert.equal(url,'http://127.0.0.1:8000/api/analyze');
    assert.equal(options.method,'POST');
    assert.deepEqual(JSON.parse(options.body),payload);
    return Response.json({score:42});
  });
  assert.deepEqual(await request('analyze','POST',payload), {score:42});
});

test('deletion accepts an empty response', async t => {
  t.mock.method(globalThis,'fetch', async () => new Response(null,{status:204}));
  assert.equal(await request('applications/1','DELETE'),null);
});

test('server diagnostic is available for display', async t => {
  t.mock.method(globalThis,'fetch', async () => Response.json({detail:'Enter resume content.'},{status:422}));
  await assert.rejects(request('analyze','POST',{}),/Enter resume content/);
});
