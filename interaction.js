const cells = [...document.querySelectorAll('.heat button')];
function select(cell) {
  document.querySelector('#slot').textContent = cell.title;
  cells.forEach(b => b.setAttribute('aria-pressed', String(b === cell)));
}
cells.forEach(b => {
  for (const event of ['click','focus','mouseenter']) b.addEventListener(event, () => select(b));
});
select(cells.reduce((a,b) => +a.title.match(/(\d+) sent/)[1] >= +b.title.match(/(\d+) sent/)[1] ? a : b));
