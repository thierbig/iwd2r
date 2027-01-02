// Visits are counted with Google Analytics, without cookies: nothing is kept in
// the browser, so a visitor who comes back counts as a new one.
const GA = 'G-FG0KLB9FNJ'; // iwd2r.com's own data stream
if (GA && location.hostname === 'iwd2r.com') {
  // Google has no setting for this, so the page itself takes no cookies.
  // What it writes is kept in memory and gone with the page.
  const jar = new Map();
  Object.defineProperty(document, 'cookie', {
    get: () => [...jar].map(([k, v]) => k + '=' + v).join('; '),
    set: text => { const [, k, v] = /^([^=]*)=([^;]*)/.exec(text) || []; if (k) jar.set(k.trim(), v); },
  });
  window.dataLayer = window.dataLayer || [];
  const gtag = function () { dataLayer.push(arguments); };
  gtag('js', new Date());
  gtag('config', GA, {allow_google_signals: false, allow_ad_personalization_signals: false});
  document.head.append(Object.assign(document.createElement('script'), {async: true, src: 'https://www.googletagmanager.com/gtag/js?id=' + GA}));
}
{
const $ = id => document.getElementById(id);

// The comparison.
const cmp = $('cmp'), line = $('line');
const place = x => { line.value = x; cmp.style.setProperty('--x', x + '%'); };
line.addEventListener('input', () => { cmp.classList.remove('flip'); delete cmp.dataset.look; place(line.value); });

// The game's own key, here on the picture: all original, all HD.
const cap = $('cap'), KEY = cap.textContent.trim().toLowerCase();
const flip = () => {
  const look = cmp.dataset.look === 'old' ? 'hd' : 'old';
  cmp.classList.add('flip'); cmp.dataset.look = look; place(look === 'old' ? 100 : 0);
};
cap.addEventListener('click', flip);
addEventListener('keydown', e => {
  if (e.key.toLowerCase() !== KEY || e.repeat || e.ctrlKey || e.altKey || e.metaKey) return;
  cap.classList.add('down'); flip();
});
addEventListener('keyup', () => cap.classList.remove('down'));
$('scenes').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  for (const o of $('scenes').querySelectorAll('button')) o.setAttribute('aria-pressed', o === b);
  const [hd, old] = cmp.querySelectorAll('img');
  hd.src = `img/${b.dataset.s}-hd.webp`; hd.alt = b.dataset.t + ', with the HD pack';
  old.src = `img/${b.dataset.s}-old.webp`; old.alt = b.dataset.t + ', with the original art';
});

// The download. GitHub is asked for the newest published release: while there is
// none, the page keeps its "on its way" text; with one, the buttons are its files.
const PAGE = 'https://github.com/thierbig/iwd2r/releases';
const button = (text, href, other) => {
  const a = document.createElement('a');
  a.className = other ? 'btn other' : 'btn'; a.href = href; a.textContent = text;
  return a;
};
const show = (title, buttons, note) => {
  $('get-title').textContent = title; $('get-buttons').replaceChildren(...buttons); $('get-note').textContent = note;
};
const released = r => {
  const find = system => r.assets.find(a => a.name.endsWith(`-${system}.zip`));
  const mac = r.assets.find(a => a.name.endsWith('-macos.dmg'));
  const files = [['Windows', find('windows-x64')], ['Linux', find('linux-x64')], ['Mac', mac]].filter(f => f[1]);
  if (!files.length) return show('Download iwd2r', [button('See the downloads on GitHub', PAGE)], '');
  // Everything before 1.0 is a beta.
  const version = r.tag_name.replace(/^v/, ''), beta = /^0\./.test(version);
  const here = /Macintosh/.test(navigator.userAgent) ? 'Mac' : /Linux/.test(navigator.userAgent) && !/Android/.test(navigator.userAgent) ? 'Linux' : 'Windows';
  files.sort((a, b) => (b[0] === here) - (a[0] === here));
  const mb = f => Math.max(1, Math.round(f[1].size / 1e6)) + ' MB';
  show(beta ? 'Try the beta, ' + version : 'Download iwd2r ' + version,
    files.map((f, i) => button(`${i ? 'For' : 'Download for'} ${f[0]} (${mb(f)})`, f[1].browser_download_url, i)),
    `Released ${new Date(r.published_at).toLocaleDateString('en', {year: 'numeric', month: 'long', day: 'numeric'})}. For 64-bit systems${mac ? ' and Macs with Apple silicon' : ''}. You need your own copy of Icewind Dale II.`
      + (beta ? ' A beta still has bugs, so save often and tell us what breaks.' : ''));
};
fetch('https://api.github.com/repos/thierbig/iwd2r/releases/latest').then(async a => {
  const r = a.ok && await a.json();
  if (r) released(r);
  else if (a.status !== 404) show('Download iwd2r', [button('See the downloads on GitHub', PAGE)], 'For Windows, Linux and the Mac. You need your own copy of Icewind Dale II.');
}).catch(() => {});
}
