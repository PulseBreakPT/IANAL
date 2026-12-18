const source = 'https://raw.githubusercontent.com/PulseBreakPT/IANAL/ianal-previsoes/rolling.json';
const lisbon = 'Europe/Lisbon';
const clock = new Intl.DateTimeFormat('pt-PT', { timeZone: lisbon, dateStyle: 'medium', timeStyle: 'short' });
const shortClock = new Intl.DateTimeFormat('pt-PT', { timeZone: lisbon, hour: '2-digit', minute: '2-digit' });
const calendar = new Intl.DateTimeFormat('pt-PT', { timeZone: 'UTC', dateStyle: 'full' });
const pct = new Intl.NumberFormat('pt-PT', { style: 'percent', maximumFractionDigits: 1 });
const decimals = new Intl.NumberFormat('pt-PT', { maximumFractionDigits: 3 });
const localDay = new Intl.DateTimeFormat('en-CA', { timeZone: lisbon, year: 'numeric', month: '2-digit', day: '2-digit' });
const statusName = { scheduled: 'Agendado', started: 'Iniciado', finished: 'Terminado', postponed: 'Adiado' };
const $ = (id) => document.getElementById(id);
const buttons = ['today', 'tomorrow', 'day-2', 'day-3'].map($);
const labels = ['Hoje', 'Amanhã', 'Daqui a 2 dias', 'Daqui a 3 dias'];
const miniDate = new Intl.DateTimeFormat('pt-PT', { timeZone: 'UTC', day: '2-digit', month: '2-digit' });
let chosen = 0;
let saved = null;
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const instant = (x) => typeof x === 'string' && Number.isFinite(Date.parse(x));
const dayKey = (date) => {
  const p = Object.fromEntries(localDay.formatToParts(date).map(({ type, value }) => [type, value]));
  return p.year + '-' + p.month + '-' + p.day;
};
const isoDay = (x) => typeof x === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(x) && instant(x);
const milli = (x) => Number.isInteger(x) && x >= 0 && x <= 1000;
const decimal = (x) => typeof x === 'number' && Number.isFinite(x) && x >= 0;
function external(label, value) {
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password) return document.createTextNode(label);
    const link = el('a', label);
    link.href = url.href;
    link.rel = 'noopener noreferrer';
    return link;
  } catch {
    return document.createTextNode(label);
  }
}
function dateTime(value, format) {
  if (!instant(value)) return el('span', 'Hora por confirmar');
  const node = el('time', format.format(new Date(value)));
  node.dateTime = value;
  return node;
}
function matchDetails(value) {
  if (!value || typeof value !== 'object') return null;
  const rows = [];
  if (Array.isArray(value.expected_goals) && value.expected_goals.length === 2 && value.expected_goals.every(decimal)) {
    rows.push('Golos esperados pelo modelo (casa – fora): ' + value.expected_goals.map((v) => decimals.format(v)).join(' – '));
  }
  const scores = Array.isArray(value.top_scores) ? value.top_scores.filter((x) => x &&
    Number.isInteger(x.home) && x.home >= 0 && Number.isInteger(x.away) && x.away >= 0 &&
    milli(x.probability_milli)).slice(0, 3) : [];
  if (scores.length) rows.push('Resultados exatos mais prováveis: ' + scores.map((x) =>
    x.home + '–' + x.away + ' (' + pct.format(x.probability_milli / 1000) + ')').join(' · '));
  const totals = [[value.over_1_5_milli, 'Mais de 1,5 golos'], [value.over_3_5_milli, 'Mais de 3,5 golos']];
  const extraTotals = totals.filter(([x]) => milli(x)).map(([x, label]) => label + ': ' + pct.format(x / 1000));
  if (extraTotals.length) rows.push(extraTotals.join(' · '));
  if (Array.isArray(value.double_chance_milli) && value.double_chance_milli.length === 3 && value.double_chance_milli.every(milli)) {
    rows.push('Dupla hipótese: ' + ['1X', '12', 'X2'].map((label, i) =>
      label + ' ' + pct.format(value.double_chance_milli[i] / 1000)).join(' · '));
  }
  if (typeof value.data_quality === 'string' && value.data_quality.trim()) {
    rows.push('Qualidade dos dados: ' + value.data_quality + '.');
  }
  const scores5 = Array.isArray(value.top5_scores) ? value.top5_scores.filter((x) => x &&
    Number.isInteger(x.home) && x.home >= 0 && Number.isInteger(x.away) && x.away >= 0 &&
    milli(x.probability_milli)).slice(0, 5) : [];
  if (scores5.length) rows.push('Cinco resultados exatos mais prováveis: ' + scores5.map((x) =>
    x.home + '–' + x.away + ' (' + pct.format(x.probability_milli / 1000) + ')').join(' · '));
  const mass = [[value.top3_mass_milli, '3 resultados'], [value.top5_mass_milli, '5 resultados']]
    .filter(([x]) => milli(x)).map(([x, label]) => label + ': ' + pct.format(x / 1000));
  if (mass.length) rows.push('Probabilidade acumulada: ' + mass.join(' · '));
  if (Array.isArray(value.draw_scores_milli) && value.draw_scores_milli.length === 4 && value.draw_scores_milli.every(milli)) {
    rows.push('Probabilidade de empate por resultado: ' + ['0–0', '1–1', '2–2', 'Outros empates'].map((label, i) =>
      label + ' ' + pct.format(value.draw_scores_milli[i] / 1000)).join(' · '));
  }
  const diagnostics = [];
  if (decimal(value.normalized_entropy) && value.normalized_entropy <= 1) {
    diagnostics.push('Incerteza 1X2 (entropia normalizada, 0 a 1): ' + decimals.format(value.normalized_entropy));
  }
  if (milli(value.sensitivity_milli)) {
    diagnostics.push('Maior variação do desfecho favorito do modelo: ' + decimals.format(value.sensitivity_milli / 10) + ' pontos percentuais');
  }
  if (Number.isInteger(value.tipping_scenarios) && Number.isInteger(value.scenario_count) &&
      value.scenario_count > 0 && value.tipping_scenarios >= 0 && value.tipping_scenarios <= value.scenario_count) {
    diagnostics.push('O desfecho mais provável mudou em ' + value.tipping_scenarios + ' de ' + value.scenario_count + ' cenários testados');
  }
  if (diagnostics.length) {
    rows.push(...diagnostics, 'Cenários hipotéticos e medidas não calibradas; não incluem odds nem medem a probabilidade de acerto.');
  }
  if (!rows.length) return null;
  const d = el('details', undefined, 'rolling-details');
  d.append(el('summary', 'Detalhes da previsão'), ...rows.map((row) => el('p', row)));
  return d;
}
function gameCard(game) {
  const card = el('article', undefined, 'rolling-game');
  const status = Object.hasOwn(statusName, game.status) ? statusName[game.status] : 'Estado por confirmar';
  const meta = el('p', undefined, 'muted');
  meta.append(dateTime(game.kickoff, shortClock), ' · ', game.competition, ' · ', status);
  card.append(meta, el('h3', game.home + ' – ' + game.away));
  if (Array.isArray(game.result) && game.result.length === 2 && game.result.every((x) => Number.isInteger(x) && x >= 0)) {
    card.append(el('p', 'Resultado: ' + game.result.join(' – ')));
  }
  const p = game.probabilities;
  const x = p?.['1x2'];
  if (instant(game.issued_at) && instant(game.kickoff) && Date.parse(game.issued_at) < Date.parse(game.kickoff)
      && Array.isArray(x) && x.length === 3 && x.every(milli) && x.reduce((a, b) => a + b, 0) === 1000
      && milli(p.over_2_5) && milli(p.btts)) {
    const markets = el('dl', undefined, 'rolling-market');
    ['Casa', 'Empate', 'Fora'].forEach((label, i) => {
      const row = el('div');
      row.append(el('dt', label), el('dd', pct.format(x[i] / 1000)));
      markets.append(row);
    });
    const issue = el('small', undefined, 'muted');
    issue.append('Previsão: ', dateTime(game.issued_at, clock));
    card.append(markets, el('p', 'Mais de 2,5 golos: ' + pct.format(p.over_2_5 / 1000) + ' · Ambas marcam: ' + pct.format(p.btts / 1000)), issue);
    const detail = matchDetails(game.details);
    if (detail) card.append(detail);
  } else {
    card.append(el('p', 'Sem previsão' + (game.reason ? ' · ' + game.reason : '.')));
  }
  const cite = el('p');
  cite.append('Fonte: ', external(game.source_label || 'Calendário', game.source_url));
  card.append(cite);
  return card;
}
function render() {
  const now = new Date();
  const currentDay = dayKey(now);
  const dateAt = (offset) => {
    const d = new Date(currentDay + 'T12:00:00Z');
    d.setUTCDate(d.getUTCDate() + offset);
    return d;
  };
  const key = dateAt(chosen).toISOString().slice(0, 10);
  const day = saved.days.find((item) => item.date === key);
  for (const [i, button] of buttons.entries()) {
    const date = dateAt(i);
    button.textContent = labels[i] + ' · ' + miniDate.format(date);
    button.setAttribute('aria-label', labels[i] + ', ' + calendar.format(date));
    button.setAttribute('aria-pressed', String(i === chosen));
    button.classList.toggle('outline', i !== chosen);
  }
  const date = calendar.format(new Date(key + 'T12:00:00Z'));
  const games = (day?.games || []).slice(0, 50);
  $('day-count').textContent = date + ' · ' + (games.length === 1 ? '1 jogo' : games.length + ' jogos') + ' (máximo 50)';
  $('game-list').replaceChildren(...(games.length ? games.map(gameCard) : [el('p', day ? 'Não há jogos confirmados nas fontes consultadas para esta data.' : 'A edição mais recente não cobre esta data. Aguarda a próxima atualização.', 'muted')]));
  const stale = now - new Date(saved.generated_at) > 90 * 60 * 1000;
  $('feed-stale').hidden = !stale;
  $('feed-stale').textContent = stale ? 'Dados desatualizados: a última edição tem mais de 90 minutos. Horários e resultados podem ter mudado.' : '';
}
function validate(payload) {
  if (payload?.version !== 1 || !instant(payload.generated_at) || !Array.isArray(payload.days)
      || payload.days.length > 4 || new Set(payload.days.map((d) => d?.date)).size !== payload.days.length
      || !payload.days.every((d) => isoDay(d.date) && Array.isArray(d.games) && d.games.every((g) =>
        g && ['id', 'home', 'away', 'competition'].every((key) => typeof g[key] === 'string' && g[key])))) {
    throw new Error('Edição incompatível');
  }
  return payload;
}
function compareModels(score) {
  const box = $('scorecard');
  document.getElementById('scorecard-comparison')?.remove();
  const benchmark = el('details', undefined, 'rolling-details');
  benchmark.id = 'scorecard-comparison';
  benchmark.append(el('summary', 'Comparar modelos nos mesmos jogos'));
  let count = 0;
  for (const [key, label] of [['elo', 'Elo'], ['dixon_coles', 'Dixon–Coles']]) {
    const row = score?.challengers?.[key];
    if (!row || !Number.isInteger(row.resolved) || row.resolved < 1) continue;
    const parts = [label + ': ' + row.resolved + (row.resolved === 1 ? ' jogo em comum' : ' jogos em comum')];
    if (decimal(row.accuracy) && row.accuracy <= 1) parts.push('acerto 1X2 ' + pct.format(row.accuracy));
    if (decimal(row.log_loss)) parts.push('log loss ' + decimals.format(row.log_loss) +
      (decimal(row.baseline_log_loss) ? ' (Poisson: ' + decimals.format(row.baseline_log_loss) + ')' : ''));
    if (decimal(row.brier)) parts.push('Brier ' + decimals.format(row.brier) +
      (decimal(row.baseline_brier) ? ' (Poisson: ' + decimals.format(row.baseline_brier) + ')' : ''));
    benchmark.append(el('p', parts.join(' · ') + '.'));
    count++;
  }
  if (count) {
    benchmark.append(el('p', 'Valores menores de log loss e Brier são melhores. Amostras pequenas não demonstram uma melhoria estável.', 'muted'));
    box.after(benchmark);
  }
}
function detail() {
  const score = saved.scorecard;
  if (score && Number.isInteger(score.resolved) && score.resolved > 0) {
    const bits = [score.resolved + ' jogos avaliados'];
    if (decimal(score.accuracy) && score.accuracy <= 1) bits.push('acerto 1X2: ' + pct.format(score.accuracy));
    if (decimal(score.log_loss)) bits.push('log loss: ' + decimals.format(score.log_loss));
    if (decimal(score.brier)) bits.push('Brier: ' + decimals.format(score.brier));
    $('scorecard').textContent = bits.join(' · ') + '.';
  } else {
    $('scorecard').textContent = 'Ainda não há resultados suficientes nesta edição para avaliar o modelo.';
  }
  compareModels(score);
  $('sources').replaceChildren(...(Array.isArray(saved.sources) ? saved.sources : []).filter((row) => row && typeof row.label === 'string').map((row) => {
    const item = el('li');
    item.append(external(row.label, row.url), row.state === 'ok' ? ' · Consultada' : ' · Indisponível nesta ronda');
    if (instant(row.fetched_at)) item.append(' · ', dateTime(row.fetched_at, clock));
    return item;
  }));
}
async function refresh() {
  try {
    const response = await fetch(source, { cache: 'no-store', signal: AbortSignal.timeout(12000) });
    if (!response.ok) throw new Error('Fonte indisponível');
    saved = validate(await response.json());
    $('feed-status').replaceChildren('Última atualização: ', dateTime(saved.generated_at, clock), ' (Lisboa).');
    $('day-selector').hidden = false;
    detail();
    render();
  } catch {
    if (saved) {
      $('feed-status').replaceChildren('Não foi possível verificar uma nova edição. Última atualização: ', dateTime(saved.generated_at, clock), ' (Lisboa).');
      render();
    } else {
      $('feed-status').textContent = 'O calendário ainda não está disponível. Consulta o arquivo ou volta mais tarde.';
    }
  }
}
buttons.forEach((button, i) => button.addEventListener('click', () => { chosen = i; render(); }));
refresh();
setInterval(refresh, 5 * 60 * 1000);
