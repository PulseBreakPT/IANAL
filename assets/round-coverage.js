const codes = {"Premier League":"pl","Liga Portugal":"pt.1","Bundesliga":"bl1","2. Bundesliga":"bl2",
  "Eredivisie":"nl.1","MLS":"mls","UEFA Champions League":"ucl","UEFA Europa League":"uel"};
export const leagueCode = name => codes[name] || "scope-"+name.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]+/g,"-");
const unit = n => Number.isInteger(n) && n>=0 && n<=1000;
const safeLink = value => { try {return new URL(value).protocol==="https:";} catch {return false;} };

export function mergeRound(archive, round) {
  if (!round || round.competitions?.length!==30 || round.games?.length!==81) return archive;
  const coverage = round.competitions.filter(c=>typeof c.name==="string"&&typeof c.status==="string"&&safeLink(c.calendar)&&Number.isInteger(c.forecasts)&&c.forecasts>=0);
  const scope = new Map(coverage.map(c=>[c.name,c]));
  if (scope.size!==30) return archive;
  const catalog = new Map(archive.games.map(g=>[g.id,g]));
  const edition = new Map();
  const counts = new Map();
  for (const g of round.games) {
    const p=g.p, old=catalog.get(g.catalog_id);
    if (!scope.has(g.league) || typeof g.catalog_id!=="string" || edition.has(g.catalog_id) ||
        typeof g.home!=="string" || typeof g.away!=="string" || !safeLink(g.source) ||
        !(Date.parse(g.kickoff)>Date.parse(g.issued_at)) || !p ||
        !Array.isArray(p["1x2"]) || p["1x2"].length!==3 ||
        ![...p["1x2"],p.over_2_5,p.btts].every(unit) || p["1x2"].reduce((a,b)=>a+b,0)!==1000 ||
        (old && (old.teams[0]!==g.home || old.teams[1]!==g.away))) return archive;
    const scores=(g.top_scores || []).filter(s=>Number.isInteger(s.home)&&s.home>=0&&Number.isInteger(s.away)&&s.away>=0&&unit(s.probability_milli));
    const game={id:g.catalog_id, league:leagueCode(g.league), competitionLabel:g.league, teams:[g.home,g.away],
      kickoff_source_utc:g.kickoff, "1x2_milli":p["1x2"], over_2_5_milli:p.over_2_5, btts_milli:p.btts,
      selection:null, reasons:[g.kind], roundForecast:{issuedAt:g.issued_at,kind:g.kind,source:g.source,scores}};
    edition.set(game.id,game);
    counts.set(g.league,(counts.get(g.league)||0)+1);
    catalog.set(game.id,old ? {...old, hasRoundForecast:true} : game);
  }
  if (coverage.some(c=>(counts.get(c.name)||0)!==c.forecasts)) return archive;
  const sort=(a,b)=>Date.parse(a.kickoff_source_utc)-Date.parse(b.kickoff_source_utc)||a.id.localeCompare(b.id);
  return {...archive,games:[...catalog.values()].sort(sort),roundGames:[...edition.values()].sort(sort),
    coverage,roundIssuedAt:round.issued_at};
}
