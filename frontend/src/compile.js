import { PDFDocument } from 'pdf-lib';
import { BusyTexRunner, PdfLatex } from 'texlyre-busytex';

const base = '/busytex';

export async function verify(bytes) {
  const pdf = await PDFDocument.load(bytes);
  const pages = pdf.getPageCount();
  if (!pages) throw new Error('The document produced no pages. Add resume content.');
  return {
    pages, one_page: pages === 1,
    diagnostic: pages === 1 ? 'Verified one page.' : 'Expected one page, found ' + pages + '.',
    url: URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }))
  };
}

export async function compile(tex, progress) {
  const runner = new BusyTexRunner({
    busytexBasePath: base,
    preloadDataPackages: [base + '/texlive-basic.js'],
    onDownloadProgress: ({percent}) => progress('Loading LaTeX… ' + Math.round(percent) + '%')
  });
  try {
    const response = await fetch(base + '/styles.json');
    if (!response.ok) throw new Error('Could not load the resume packages. Please retry.');
    const additionalFiles = (await response.json()).map(({path, content}) => ({
      path, content: Uint8Array.from(atob(content), c => c.charCodeAt(0))
    }));
    await runner.initialize(true);
    progress('Compiling and checking the PDF…');
    const result = await new PdfLatex(runner).compile({
      input: tex, additionalFiles, verbose: 'info', shellEscape: false, bibtex: false, rerun: true
    });
    if (!result.success || !result.pdf?.length) {
      const details = result.logs?.at(-1);
      const log = [details?.log, details?.stdout, result.log].join('\n');
      const error = log.match(/^.*(?:LaTeX Error:|Undefined control sequence|Package .* Error:|^!|:\d+: ).+$/m)?.[0]?.slice(0, 250)
        || details?.stdout?.slice(-350);
      throw new Error(error || 'LaTeX produced no PDF. Check the template and document content.');
    }
    return await verify(result.pdf);
  } finally {
    runner.terminate();
  }
}
