// Build the same-origin pdfTeX worker. Keep the large TeX Live archives out of Git.
import { createHash } from 'node:crypto';
import { createReadStream, existsSync, mkdirSync, readFileSync, copyFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { basename } from 'node:path';
import lz4 from 'lz4js';

const version = '1.4.1';
const sha256 = '4f63731fe4ec9238d877846074ab424350add6f6e956944def389e6752d2c78b';
const cache = 'node_modules/.busytex';
const archive = cache + '/assets.tar.gz';
const url = 'https://github.com/TeXlyre/texlyre-busytex/releases/download/assets-v' + version + '/busytex-assets.tar.gz';
const source = cache + '/busytex/';
const dest = 'public/busytex/';
mkdirSync(cache, { recursive: true });
mkdirSync(dest, { recursive: true });

async function verified() {
  if (!existsSync(archive)) return false;
  const hash = createHash('sha256');
  for await (const chunk of createReadStream(archive)) hash.update(chunk);
  return hash.digest('hex') === sha256;
}
if (!(await verified())) {
  execFileSync('curl', ['-fsSL', '--retry', '2', '-o', archive, url], { stdio: 'inherit' });
  if (!(await verified())) throw new Error('BusyTeX archive checksum mismatch');
}
const runtime = ['busytex_worker.js', 'busytex_pipeline.js', 'busytex_biber.js',
  'busytex.js', 'busytex.wasm', 'texlive-basic.js', 'texlive-basic.data'];
const files = [...runtime, 'texlive-extra.js', 'texlive-extra.data', 'texlive-recommended.js', 'texlive-recommended.data'];
execFileSync('tar', ['-xzf', archive, '-C', cache, ...files.map(f => 'busytex/' + f)]);
for (const name of runtime) copyFileSync(source + name, dest + name);

// Extract only the extra styles needed by common resume templates. Emscripten's
// pinned LZ4 packs store independently compressed blocks of 2048 bytes.
const wanted = new Set(['enumitem.sty', 'titlesec.sty', 'fullpage.sty',
  'changepage.sty', 'parskip.sty', 'ifthen.sty', 'ragged2e.sty',
  'tabularx.sty', 'multirow.sty', 'lastpage.sty', 'setspace.sty']);
wanted.add('cm-super-ts1.enc');
wanted.add('lastpage2e.sty');
for (const size of ['0700','0800','0900','1000','1095','1200','1440']) {
  wanted.add('sfrm' + size + '.pfb');
}
const styles = [];
for (const pack of ['basic', 'recommended', 'extra']) {
  const prefix = source + 'texlive-' + pack;
  const js = readFileSync(prefix + '.js', 'utf8');
  const metadata = JSON.parse(js.match(/loadPackage\((\{"files":.+\})\);/)[1]);
  const selected = metadata.files.filter(f => wanted.delete(basename(f.filename)));
  if (pack === 'basic' || !selected.length) continue;
  const chunks = JSON.parse(js.match(/var compressedData = (\{.+\})/)[1]);
  const data = readFileSync(prefix + '.data');
  const size = 2048;
  for (const { filename, start, end } of selected) {
    const first = Math.floor(start / size);
    const buffer = Buffer.alloc((Math.ceil(end / size) - first) * size);
    for (let i = first; i * size < end; i++) {
      const offset = chunks.offsets[i];
      const block = data.subarray(offset, offset + chunks.sizes[i]);
      const target = (i - first) * size;
      if (chunks.successes[i]) lz4.decompressBlock(block, buffer, 0, block.length, target);
      else block.copy(buffer, target);
    }
    const content = buffer.toString('base64', start % size, end - first * size);
    styles.push({ path: basename(filename), content });
  }
}
writeFileSync(dest + 'styles.json', JSON.stringify(styles));
