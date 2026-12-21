const source = 'https://raw.githubusercontent.com/PulseBreakPT/IANAL/ianal-previsoes/rolling.json';
const contextSource = new URL('./contexto.json', import.meta.url);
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
let context = new Map();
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
function detailSection(title, content, caption) {
  const section = el('section', undefined, 'forecast-section');
  section.append(el('h4', title), content);
  if (caption) section.append(el('p', caption, 'forecast-caption'));
  return section;
}
function metricGrid(rows) {
  const list = el('dl', undefined, 'forecast-metrics');
  for (const [label, value] of rows) {
    const item = el('div', undefined, 'forecast-metric');
    item.append(el('dt', label), el('dd', value));
    list.append(item);
  }
  return list;
}
function formattedMarkets(rows) {
  return rows.filter(([p]) => milli(p)).map(([p, label]) => [label, pct.format(p / 1000)]);
}
function exactScores(list, limit) {
  const seen = new Set();
  return (Array.isArray(list) ? list : []).filter((x) => {
    if (!x || !Number.isInteger(x.home) || x.home < 0 || !Number.isInteger(x.away) || x.away < 0
        || !milli(x.probability_milli)) return false;
    const key = x.home + '–' + x.away;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  }).slice(0, limit);
}
function matchDetails(value, markets) {
  if (!value || typeof value !== 'object') return null;
  const panel = el('div', undefined, 'forecast-sections');
  const scores5 = exactScores(value.top5_scores, 5);
  const scores = scores5.length ? scores5 : exactScores(value.top_scores, 3);
  if (scores.length) {
    const list = el('ol', undefined, 'forecast-scores');
    scores.forEach((v, index) => {
      const row = el('li', undefined, 'forecast-score');
      const place = el('span', String(index + 1), 'forecast-score-rank');
      place.setAttribute('aria-hidden', 'true');
      const track = el('span', undefined, 'forecast-score-track');
      track.setAttribute('aria-hidden', 'true');
      const fill = el('span');
      fill.style.width = (v.probability_milli / 10) + '%';
      track.append(fill);
      row.append(place, el('strong', v.home + '–' + v.away), track,
        el('span', pct.format(v.probability_milli / 1000), 'forecast-score-value'));
      list.append(row);
    });
    const mass = formattedMarkets([[value.top3_mass_milli, 'Primeiros 3'], [value.top5_mass_milli, 'Primeiros 5']]);
    const block = el('div', undefined, 'forecast-score-body');
    block.append(list);
    if (mass.length) block.append(el('p', 'Probabilidade acumulada', 'forecast-caption'), metricGrid(mass));
    panel.append(detailSection('Resultados exatos', block, 'Casa primeiro. A probabilidade de um marcador exato não é a probabilidade de vencer.'));
  }
  if (Array.isArray(value.expected_goals) && value.expected_goals.length === 2 && value.expected_goals.every(decimal)) {
    const [home, away] = value.expected_goals;
    panel.append(detailSection('Golos esperados', metricGrid([
      ['Casa', decimals.format(home)], ['Fora', decimals.format(away)], ['Total', decimals.format(home + away)]
    ]), 'Estimativa do modelo, não xG observado.'));
  }
  const totals = formattedMarkets([[value.over_1_5_milli, 'Mais de 1,5'],
    [markets.over_2_5, 'Mais de 2,5'], [value.over_3_5_milli, 'Mais de 3,5'], [markets.btts, 'Ambas marcam']]);
  if (totals.length) panel.append(detailSection('Totais de golos', metricGrid(totals)));
  const chance = value.double_chance_milli;
  if (Array.isArray(chance) && chance.length === 3 && chance.every(milli)) {
    panel.append(detailSection('Dupla hipótese', metricGrid(formattedMarkets([
      [chance[0], '1X · Casa ou empate'], [chance[1], '12 · Sem empate'], [chance[2], 'X2 · Empate ou fora']]))));
  }
  const draws = value.draw_scores_milli;
  if (Array.isArray(draws) && draws.length === 4 && draws.every(milli)) {
    panel.append(detailSection('Empates por marcador', metricGrid(formattedMarkets(
      draws.map((x, i) => [x, ['0–0', '1–1', '2–2', 'Outros'][i]])))));
  }
  const diagnostics = [];
  if (decimal(value.normalized_entropy) && value.normalized_entropy <= 1) {
    diagnostics.push(['Equilíbrio 1X2', decimals.format(value.normalized_entropy) + ' / 1']);
  }
  if (milli(value.sensitivity_milli)) {
    diagnostics.push(['Maior variação do favorito', decimals.format(value.sensitivity_milli / 10) + ' p.p.']);
  }
  if (Number.isInteger(value.tipping_scenarios) && Number.isInteger(value.scenario_count) &&
      value.scenario_count > 0 && value.tipping_scenarios >= 0 && value.tipping_scenarios <= value.scenario_count) {
    diagnostics.push(['Cenários que mudam o favorito', value.tipping_scenarios + ' / ' + value.scenario_count]);
  }
  if (diagnostics.length) panel.append(detailSection('Estabilidade da previsão', metricGrid(diagnostics),
    'Cenários hipotéticos. Estes indicadores não são uma taxa de acerto.'));
  if (typeof value.data_quality === 'string' && value.data_quality.trim()) {
    panel.append(detailSection('Qualidade dos dados', el('p', value.data_quality, 'forecast-caption')));
  }
  if (!panel.childElementCount) return null;
  const d = el('details', undefined, 'rolling-details forecast-disclosure');
  const summary = el('summary');
  const label = el('span', 'Detalhes da previsão');
  const chevron = el('span', undefined, 'forecast-chevron');
  chevron.setAttribute('aria-hidden', 'true');
  summary.append(label, chevron);
  d.append(summary, panel);
  return d;
}
function editorialContext(game, now) {
  const match = context.get(game.id);
  if (!match || game.status !== 'scheduled' || !instant(game.kickoff) ||
      !instant(match.kickoff) || !instant(match.reviewed_at)) return null;
  const kickoff = Date.parse(game.kickoff);
  if (kickoff !== Date.parse(match.kickoff) || now >= kickoff || Date.parse(match.reviewed_at) > now ||
      Date.parse(match.reviewed_at) >= kickoff || now - Date.parse(match.reviewed_at) > 24 * 60 * 60 * 1000) return null;
  const evidence = [['O que pesa a favor', 'evidence'], ['O que contraria', 'counterEvidence'],
                    ['O que falta confirmar', 'watch']];
  if (!evidence.every(([, field]) => typeof match[field] === 'string' && match[field].trim() && match[field].length <= 320)
      || !Array.isArray(match.sources) || !match.sources.length || match.sources.length > 3) return null;
  const sources = el('ul', undefined, 'forecast-context-sources');
  for (const source of match.sources) {
    if (!source || typeof source.label !== 'string' || typeof source.url !== 'string' || !source.label.trim()) return null;
    const link = external(source.label, source.url);
    if (link.nodeType !== 1) return null;
    const line = el('li');
    line.append(link);
    sources.append(line);
  }
  const block = el('section', undefined, 'forecast-context');
  block.append(el('h4', 'Contexto pré-jogo'), el('p', 'Análise editorial. Não altera as probabilidades do modelo.', 'forecast-caption'));
  const list = el('dl');
  for (const [label, field] of evidence) list.append(el('dt', label), el('dd', match[field]));
  const checked = el('p', undefined, 'forecast-caption');
  checked.append('Verificado em ', dateTime(match.reviewed_at, clock), ' (Lisboa).');
  block.append(list, checked, sources);
  return block;
}
async function loadEditorial() {
  try {
    const response = await fetch(contextSource, {cache:'no-store', signal: AbortSignal.timeout(4500)});
    if (!response.ok) return;
    const payload = await response.json();
    if (payload?.version !== 1 || !Array.isArray(payload.matches) || payload.matches.length > 200) return;
    const updated = new Map();
    for (const entry of payload.matches) {
      if (!entry || typeof entry.id !== 'string' || updated.has(entry.id)) return;
      updated.set(entry.id, entry);
    }
    context = updated;
    if (saved) render();
  } catch {
    // An editorial source must never prevent access to the rolling forecast.
  }
}
function gameCard(game, now) {
  const card = el('article', undefined, 'rolling-game');
  card.dataset.fixture = game.id;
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
    const detail = matchDetails(game.details, p);
    if (detail) card.append(detail);
  } else {
    card.append(el('p', 'Sem previsão' + (game.reason ? ' · ' + game.reason : '.')));
  }
  const editorial = editorialContext(game, now);
  if (editorial) card.append(editorial);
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
  }
  const date = calendar.format(new Date(key + 'T12:00:00Z'));
  const games = (day?.games || []).slice(0, 50);
  const confirmed = games.filter((game) => instant(game.kickoff))
    .sort((a, b) => Date.parse(a.kickoff) - Date.parse(b.kickoff));
  const indicative = games.filter((game) => !instant(game.kickoff));
  const count = confirmed.length;
  $('day-count').textContent = date + ' · ' + (count === 1 ? '1 jogo com hora publicada' : count + ' jogos com hora publicada');
  const list = $('game-list');
  const opened = new Set([...list.querySelectorAll('.forecast-disclosure[open]')]
    .map((d) => d.closest('[data-fixture]').dataset.fixture));
  const previousCalendar = list.querySelector('.rolling-indicative');
  const keepCalendarOpen = previousCalendar?.dataset.date === key && previousCalendar.open;
  const restoreCalendarFocus = previousCalendar?.dataset.date === key && document.activeElement === previousCalendar.querySelector('summary');
  const renderCard = (g) => {
    const card = gameCard(g, now);
    const detail = card.querySelector('.forecast-disclosure');
    if (detail && opened.has(g.id)) detail.open = true;
    return card;
  };
  const rendered = confirmed.map(renderCard);
  if (!rendered.length) rendered.push(el('p', day ? 'A edição não tem jogos com hora publicada para esta data.' : 'A edição mais recente não cobre esta data. Aguarda a próxima atualização.', 'muted'));
  if (indicative.length) {
    const disclosure = el('details', '', 'rolling-indicative');
    disclosure.dataset.date = key;
    disclosure.open = keepCalendarOpen;
    disclosure.append(el('summary', 'Calendário indicativo · ' + indicative.length),
      el('p', 'Sem hora publicada. O dia é indicativo e pode mudar; estes jogos não entram no total acima.', 'muted'));
    const provisionalList = el('div', '', 'rolling-list');
    provisionalList.append(...indicative.map(renderCard));
    disclosure.append(provisionalList);
    rendered.push(disclosure);
  }
  list.replaceChildren(...rendered);
  if (restoreCalendarFocus) list.querySelector('.rolling-indicative > summary')?.focus({ preventScroll: true });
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
loadEditorial();
setInterval(() => { refresh(); loadEditorial(); }, 5 * 60 * 1000);
