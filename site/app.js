import { loadPyodide } from './pyodide/pyodide.mjs';
import { shirt } from './drawings.js';
const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
// The pictures in the email are on this page. Here they are read from the page itself.
const PAGE = 'https://kristofferm1996.github.io/fpl-reminder/';
// Every tap gives the next one. These are the chances that FPL uses.
const HEALTH = ['fit', '75', '50', '25', 'injured', 'suspended'], chanceOf = now => now === 'fit' ? null : Number(now) || 0;
let python, about, answer; const health = {};

// The same shirts as in the app.
const shirtOf = club => 'data:image/svg+xml;utf8,' + encodeURIComponent(shirt(...(about.kits[club] ?? about.kits.Other), '#ffffff59'));
const some = (number, word) => `${number} ${word}${number === 1 ? '' : 's'}`;
const oslo = (time, options) => new Date(time).toLocaleString('en-GB', { timeZone: 'Europe/Oslo', hourCycle: 'h23', ...options });

function team() {
  $('pitch').replaceChildren(...[1, 2, 3, 4].map(line => el('div', { className: 'row' }, ...about.players.filter(p => p.element_type === line).map(p => {
    const mark = el('i'), button = el('button', {}, el('img', { src: shirtOf(p.club), alt: '' }), el('b', { textContent: p.web_name }), mark);
    const show = () => { const now = health[p.id] ?? 'fit'; const chance = chanceOf(now); button.className = `player c${chance}`; button.ariaLabel = `${p.web_name}, ${p.club}, ${Number(now) ? `${now} percent chance of playing` : now}`; mark.textContent = now === 'fit' ? '' : now === 'suspended' ? 'Banned 0\u00a0%' : `${chance}\u00a0%`; };
    button.onclick = () => { health[p.id] = HEALTH[(HEALTH.indexOf(health[p.id] ?? 'fit') + 1) % HEALTH.length]; show(); run(); }; show(); return button;
  }))));
}
const fit = () => { const page = $('letter').contentDocument?.body; if (page) $('letter').style.height = `${page.scrollHeight}px`; };
function now() {
  const { app, email: mail } = answer, who = app.players.map(p => `${p.name} ${p.chance} %`).join(', ');
  $('now').textContent = `${mail ? 'The email and the app now say' : 'No email now. The app says'}: ${app.squad_gameweek === null ? 'the team could not be read' : who || 'everyone is fit'}.`.replaceAll(' %', '\u00a0%');
}
function email() {
  const { email: mail, emails, app } = answer;
  document.querySelectorAll('#days .mail').forEach((e, i) => { e.textContent = emails[i] ? 'Email' : 'No email'; });
  $('subject').hidden = $('letter').hidden = !mail; $('nothing').hidden = Boolean(mail);
  if (!mail && !app.deadline) { $('nothing').textContent = 'No email. The season is over.'; return; }
  if (!mail) { const hours = Math.round((new Date(app.deadline) - new Date(answer.now)) / 36e5); $('nothing').textContent = `No email now. The deadline for ${app.gameweek.toLowerCase()} is ${hours < 48 ? some(hours, 'hour') : some(Math.floor(hours / 24), 'day')} away.`; return; }
  $('subject').textContent = mail.subject;
  $('letter').onload = fit;
  $('letter').srcdoc = `<base target="_blank"><style>html{overflow:hidden}body{margin:0}</style>${mail.body.replaceAll(PAGE, '')}`;
}
function phone() {
  const { app } = answer, seconds = (new Date(app.deadline) - new Date(answer.now)) / 1e3, minutes = Math.floor((new Date(app.deadline) - new Date(answer.now)) / 6e4);
  $('gameweek').textContent = app.gameweek ?? 'FPL Reminder';
  $('countdown').textContent = !app.deadline ? 'No deadline' : seconds <= 0 ? 'Deadline passed' : minutes < 1 ? 'Less than 1 min left' : minutes < 60 ? `${minutes} min left` : minutes < 2880 ? `${Math.floor(minutes / 60)} h ${minutes % 60} min left` : `${Math.floor(minutes / 1440)} days left`;
  $('deadline').textContent = !app.deadline ? '' : `Deadline ${oslo(app.deadline, { weekday: 'long' })} ${oslo(app.deadline, { day: 'numeric', month: 'long' })} ${oslo(app.deadline, { hour: '2-digit', minute: '2-digit' })}`;
  const players = app.players.map(p => el('div', { className: 'card hurt' }, el('img', { src: shirtOf(p.club), alt: '' }), el('div', {}, el('b', { textContent: p.name + (p.role === 'Starting' ? '' : ` (${p.role.toLowerCase()})`) }), el('small', { textContent: p.news })), el('em', { className: `c${p.chance}`, textContent: p.chance === null ? 'Unknown' : `${p.chance} %` })));
  if (app.message) players.unshift(el('p', { className: 'card', textContent: app.message }));
  const squad = app.squad_gameweek === null ? '' : `Your gameweek ${app.squad_gameweek} squad. `;
  let before = '';
  const games = app.fixtures.map(g => { const date = g.kickoff ? oslo(g.kickoff, { dateStyle: 'short' }) : '', day = date && date !== before ? oslo(g.kickoff, { weekday: 'short' }) : '', row = el('div', { className: 'game' }, el('span', { textContent: day }), el('span', { textContent: g.home }), el('img', { src: shirtOf(g.home), alt: '' }), el('b', { textContent: g.kickoff ? oslo(g.kickoff, { hour: '2-digit', minute: '2-digit' }) : 'TBC' }), el('img', { src: shirtOf(g.away), alt: '' }), el('span', { textContent: g.away })); before = date; return row; });
  $('news').replaceChildren(el('h3', { textContent: 'Check these players' }), el('p', { className: 'squad', textContent: `${squad}Updated ${oslo(answer.now, { hour: '2-digit', minute: '2-digit' })}.` }), ...players, el('h3', { textContent: 'Fixtures' }), games.length ? el('div', { className: 'card' }, ...games) : el('p', { className: 'card', textContent: 'The fixtures could not be read.' }));
}
function steps() {
  const which = document.querySelector('[name=which]:checked').value, opened = new Set([...document.querySelectorAll('#steps [open]')].map(e => e.dataset.name));
  $('steps').replaceChildren(...answer.steps[which].map(s => {
    const details = el('details', { className: s.status, open: opened.has(s.name) }, el('summary', { textContent: s.name })); details.dataset.name = s.name;
    details.querySelector('summary').ariaLabel = `${s.name}: ${s.status === 'Skipped' ? 'not run' : s.status.toLowerCase()}`;
    const [text, result] = [s.status === 'Skipped' ? 'This step did not run.' : s.output === 'null' ? 'This step has no result of its own.' : s.output + (s.output.length >= 1500 ? '\n…' : ''), el('pre')]; result.textContent = text; details.append(result);
    return el('li', { className: `level${s.level}` }, details);
  }));
}
function run() {
  try {
    python.globals.set('health', JSON.stringify(health));
    answer = JSON.parse(python.runPython(`playground.run(health, ${document.querySelector('[name=day]:checked').value}, ${$('lost').checked ? 'False' : 'True'})`));
    now(); email(); phone(); steps();
  } catch (error) { console.error(error); $('message').hidden = false; $('message').textContent = 'The flow stopped. Load the page again to try once more.'; }
}

const failed = () => { $('message').textContent = 'Python could not start here. Try another browser, or see the program on GitHub.'; };
const slow = setTimeout(() => { $('message').textContent = 'Still starting. The download is about 5 MB, so it can take a while on a slow connection.'; }, 15000);
try {
  python = await loadPyodide({ indexURL: './pyodide/' });
  const program = await fetch('program.zip'); if (!program.ok) throw new Error(program.status);
  python.unpackArchive(await program.arrayBuffer(), 'zip', { extractDir: '/app' });
  python.runPython("import sys; sys.path.insert(0, '/app')\nfrom demo_site import playground");
  about = JSON.parse(python.runPython('playground.start()'));
  $('days').append(...about.moments.map(([day, hour, full], i) => el('label', {}, el('input', { type: 'radio', name: 'day', value: i, checked: i === 2, onchange: run }), el('span', { title: full }, day, el('small', { textContent: hour }), el('small', { className: 'mail' })))));
  $('lost').onchange = run; document.querySelectorAll('[name=which]').forEach(e => { e.onchange = steps; });
  health[about.players.at(-2).id] = '75';
  clearTimeout(slow); $('message').hidden = true; document.querySelector('main').hidden = false; team(); run();
  addEventListener('resize', fit);
} catch (error) { clearTimeout(slow); console.error(error); failed(); }
