// Starts the built page's own Python and runs the flows, so a broken build is never published.
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const site = resolve(process.argv[2] ?? '_site');
const { loadPyodide } = await import(pathToFileURL(`${site}/pyodide/pyodide.mjs`));
const python = await loadPyodide({ indexURL: `${site}/pyodide/` });
python.unpackArchive(new Uint8Array(await readFile(`${site}/program.zip`)), 'zip', { extractDir: '/app' });
python.runPython("import sys; sys.path.insert(0, '/app')\nfrom demo_site import playground");
const { emails, app } = JSON.parse(python.runPython('playground.run("{}", 2)'));
if (emails.join() !== 'false,false,true,true,false' || app.fixtures.length === 0) throw new Error(`Unexpected answer: ${emails}`);
console.log('The demo works: two emails, both on the day of the deadline');
