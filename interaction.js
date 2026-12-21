const cells = [...document.querySelectorAll('.heat button')];
function select(cell) {
  document.querySelector('#slot').textContent = cell.title;
  cells.forEach(b => b.setAttribute('aria-pressed', String(b === cell)));
}
cells.forEach(b => {
  for (const event of ['click','focus','mouseenter']) b.addEventListener(event, () => select(b));
});
select(cells.reduce((a,b) => +a.title.match(/(\d+) sent/)[1] >= +b.title.match(/(\d+) sent/)[1] ? a : b));

document.querySelectorAll('.replay').forEach(panel => {
  const thread = panel.querySelector('.thread');
  const play = panel.querySelector('.play');
  const lines = [...thread.children];
  let i = 0, timer;
  function stop() {
    clearInterval(timer);
    timer = null;
    play.textContent = i === lines.length ? 'Replay' : i ? 'Resume' : 'Play';
  }
  function next() {
    lines[i++].hidden = false;
    thread.scrollTop = thread.scrollHeight;
    if (i === lines.length) stop();
  }
  play.onclick = () => {
    if (timer) return stop();
    if (i === lines.length) i = 0;
    if (!i) lines.forEach(line => line.hidden = true);
    play.textContent = 'Pause';
    timer = setInterval(next, 900);
    next();
  };
  panel.querySelector('.all').onclick = () => {
    i = lines.length;
    stop();
    lines.forEach(line => line.hidden = false);
    thread.scrollTop = 0;
  };
  panel.addEventListener('toggle', () => {
    if (!panel.open) stop();
  });
});
document.querySelector('article a').onclick = event => {
  event.preventDefault();
  const panel = document.querySelector(event.currentTarget.hash);
  panel.parentElement.open = panel.open = true;
  panel.scrollIntoView({block:'start'});
};
