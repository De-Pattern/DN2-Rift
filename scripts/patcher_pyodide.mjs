/* A patcher bundle built as a user's browser builds it: the page's own worker file, in the page's own Pyodide, under node. Only fetch, importScripts
 * and postMessage are stood in for.
 *   node scripts/patcher_pyodide.mjs WORKER.js PYODIDE_DIR BUNDLE_DIR VERSION DN2.syx DT2.syx MD.syx MNM.syx
 * PYODIDE_DIR: the npm package pyodide of the version the worker names (checked). Exit 0 only if the file's sha256 is the one in builds.json. */
import fs from "node:fs"; import path from "node:path"; import vm from "node:vm"; import { createHash } from "node:crypto"; import { pathToFileURL } from "node:url";
const [worker, dir, bundles, version, ...stock] = process.argv.slice(2);
const src = fs.readFileSync(worker, "utf8"), named = src.match(/pyodide\/v([0-9.]+)\/full/)[1];
const have = JSON.parse(fs.readFileSync(path.join(dir, "package.json"))).version;
if (named !== have) { console.log(`the worker runs Pyodide ${named}, this is ${have}`); process.exit(1); }
const row = JSON.parse(fs.readFileSync(path.join(bundles, "builds.json"))).find((r) => r.version === version);
if (!row) { console.log("not in builds.json: " + version); process.exit(1); }
const { loadPyodide } = await import(pathToFileURL(path.resolve(dir, "pyodide.mjs")));
globalThis.self = globalThis; globalThis.importScripts = () => {};
globalThis.loadPyodide = () => loadPyodide({ indexURL: path.resolve(dir) + "/" });
const real = globalThis.fetch;
globalThis.fetch = async (u, o) => (String(u).endsWith(row.zip) ? new Response(fs.readFileSync(path.join(bundles, row.zip))) : real(u, o));
const done = new Promise((ok) => { globalThis.postMessage = (m) => { if (m.log) console.log("  " + m.log); else if (m.done || m.error) ok(m); }; });   // (Pyodide posts messages of its own)
vm.runInThisContext(src, { filename: worker });
const files = Object.fromEntries(["dn2", "dt2", "md", "mnm"].map((k, i) => [k, { name: k, bytes: new Uint8Array(fs.readFileSync(stock[i])) }]));
const t0 = Date.now();
globalThis.onmessage({ data: { zipUrl: "patcher/rift/" + row.zip, zipSha: row.zip_sha256, inputs: row.inputs, files } });
const m = await done, s = Math.round((Date.now() - t0) / 1000);
if (m.error) { console.log(`FAIL after ${s} s: ${m.error}`); process.exit(1); }
const got = createHash("sha256").update(m.done).digest("hex");
console.log(`${got === row.sha256 ? "PASS" : "FAIL"} ${version} in Pyodide ${have}, ${s} s: ${got}`);
process.exit(got === row.sha256 ? 0 : 1);
