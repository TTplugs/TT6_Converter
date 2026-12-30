// Run the actual browser entry point with in-memory file inputs.
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const assert = require("node:assert/strict");
const dir = process.argv[2];
const dom = {};
const context = vm.createContext({
  TextEncoder, Uint8Array, document: {
    documentElement: {setAttribute() {}},
    getElementById(id) {
      return dom[id] = {classList: {remove() {}}, files: [], value: "", addEventListener() {}};
    },
  },
  localStorage: {getItem() {}, setItem() {}},
});
const execute = code => vm.runInContext(code, context);
execute(fs.readFileSync(path.join(__dirname, "../public/app.js"), "utf8"));

async function convert(file, batch) {
  dom.syxFile.files = [{name: file, arrayBuffer: () => fs.readFileSync(path.join(dir, file))}];
  dom.fxVersion.value = "1";
  dom.patchIndex.value = "0";
  dom.batchMode.checked = batch;
  await execute("convertNow()");
}
(async () => {
  await convert("single.syx", false);
  assert.equal(JSON.parse(execute("state.jsonText")).tt6_params_ordered.length, 32);
  fs.writeFileSync(path.join(dir, "single.fxp"), execute("state.fxpBytes"));
  await convert("bank.syx", true);
  fs.writeFileSync(path.join(dir, "batch.zip"), execute("state.batchZipBytes"));
  await assert.rejects(convert("bad.syx", false), /checksum/);
  await assert.rejects(convert("truncated.syx", false), /Truncated/);
})().catch(err => {console.error(err); process.exitCode = 1;});
