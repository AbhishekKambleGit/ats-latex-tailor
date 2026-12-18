import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PDFDocument } from 'pdf-lib';
import { verify } from '../src/compile.js';

for (const count of [1, 2]) {
  test('verifies and downloads a ' + count + '-page PDF', async () => {
    const pdf = await PDFDocument.create();
    for (let i = 0; i < count; i++) pdf.addPage();
    const bytes = await pdf.save();
    const proof = await verify(bytes);
    try {
      assert.equal(proof.pages, count);
      assert.equal(proof.one_page, count === 1);
      assert.deepEqual(new Uint8Array(await (await fetch(proof.url)).arrayBuffer()), bytes);
    } finally {
      URL.revokeObjectURL(proof.url);
    }
  });
}
test('rejects malformed output', async () => {
  await assert.rejects(verify(new Uint8Array([1,2,3])));
});
