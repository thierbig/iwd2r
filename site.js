{
const $ = id => document.getElementById(id);

// The comparison.
const cmp = $('cmp'), line = $('line');
line.addEventListener('input', () => cmp.style.setProperty('--x', line.value + '%'));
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
  const files = [['Windows', find('windows-x64')], ['Linux', find('linux-x64')]].filter(f => f[1]);
  if (!files.length) return show('Download iwd2r', [button('See the downloads on GitHub', PAGE)], '');
  if (/Linux/.test(navigator.userAgent) && !/Android/.test(navigator.userAgent)) files.reverse();
  const mb = f => Math.max(1, Math.round(f[1].size / 1e6)) + ' MB';
  show('Download iwd2r ' + r.tag_name.replace(/^v/, ''),
    files.map((f, i) => button(`${i ? 'For' : 'Download for'} ${f[0]} (${mb(f)})`, f[1].browser_download_url, i)),
    `Released ${new Date(r.published_at).toLocaleDateString('en', {year: 'numeric', month: 'long', day: 'numeric'})}. For 64-bit systems. You need your own copy of Icewind Dale II.`);
};
fetch('https://api.github.com/repos/thierbig/iwd2r/releases/latest').then(async a => {
  if (a.ok) released(await a.json());
  else if (a.status !== 404) show('Download iwd2r', [button('See the downloads on GitHub', PAGE)], 'For Windows and Linux. You need your own copy of Icewind Dale II.');
}).catch(() => {});
}
