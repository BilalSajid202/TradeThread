const { createWorker, OEM } = require("tesseract.js");
const { langPath } = require("@tesseract.js-data/eng");
const { isAbsolute } = require("node:path");
async function run() {
  if (!langPath || !isAbsolute(langPath))
    throw Error("Missing local OCR model");
  const image = require("node:fs").readFileSync(0);
  const worker = await createWorker("eng", OEM.LSTM_ONLY, {
    langPath: langPath,
    gzip: true,
    cacheMethod: "none",
  });
  try {
    const { data } = await worker.recognize(
      image,
      {},
      { blocks: true, text: true },
    );
    const boxes = [];
    for (const block of data.blocks || [])
      for (const para of block.paragraphs)
        for (const line of para.lines)
          for (const word of line.words) {
            const { x0, y0, x1, y1 } = word.bbox;
            boxes.push([word.text, x0, y0, x1 - x0, y1 - y0]);
          }
    process.stdout.write(JSON.stringify([data.text.trim(), boxes]));
  } finally {
    await worker.terminate();
  }
}
run().catch(() => {
  process.exitCode = 1;
});
