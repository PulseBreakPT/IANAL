"""Testes da interface no Chrome local e no executor Ubuntu do GitHub."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import socket
import subprocess
import threading
import time
import unittest
from urllib.request import build_opener, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[1]


class StaticFiles(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/laboratorio/?fixture=prospective-registry":
            script = """
<script>
const stamp=(hours)=>new Date(Date.now()+hours*3600000).toISOString();
const p=(hours, values)=>({issued_at:stamp(hours),model:"Poisson teste",probabilities:{"1x2":values}});
const g={id:"reg-1",competition:"Liga Alpha",home:"Clube A",away:"Clube B",kickoff:stamp(-2),
  first:p(-6,[400,200,400]),latest:p(-3,[600,200,200]),result:[1,0]};
const audit={version:1,generated_at:stamp(-1),games:[g,
  {...g,id:"reg-2",competition:"Liga Beta",kickoff:stamp(2),result:null},
  {...g,id:"reg-3",latest:p(-1,[600,200,200])}]};
const rolling={version:1,generated_at:stamp(-3),days:[{games:[{probabilities:g.first.probabilities},{}]}],
  sources:[{label:"Liga Alpha · fonte teste",state:"ok",fetched_at:stamp(-3)}]};
const fetchOriginal=window.fetch;
window.fetch=(url,...args)=>{
  if(String(url).endsWith("/audit-v1.json"))return Promise.resolve(new Response(JSON.stringify(audit)));
  if(String(url).endsWith("/rolling.json"))return Promise.resolve(new Response(JSON.stringify(rolling)));
  return fetchOriginal.call(window,url,...args);
};
</script>
"""
            page = (ROOT / "laboratorio/index.html").read_text().replace("<head>", "<head>"+script).encode()
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(page)))
            self.end_headers()
            self.wfile.write(page)
            return
        if self.path != "/previsoes/hoje/?fixture=formatted-details":
            return super().do_GET()
        fixture = """
<script>
const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Europe/Lisbon', year:'numeric', month:'2-digit', day:'2-digit'
}).formatToParts(new Date()).map(x=>[x.type,x.value]));
const day=parts.year+'-'+parts.month+'-'+parts.day;
const scores=[[1,0,180],[1,1,160],[2,0,120],[0,0,90],[2,1,80]].map(([home,away,probability_milli])=>({home,away,probability_milli}));
const future=new Date(Date.now()+60*60*1000).toISOString();
const earlier=new Date(Date.now()-60*1000).toISOString();
const game={
  id:'fixture',competition:'Teste local',home:'Equipa A',away:'Equipa B',
  kickoff:future,issued_at:earlier,status:'scheduled',
  probabilities:{'1x2':[500,250,250],over_2_5:500,btts:480},
  details:{top_scores:scores.slice(0,3),top5_scores:scores,top3_mass_milli:460,top5_mass_milli:630,
    expected_goals:[1.25,1.3],over_1_5_milli:700,over_3_5_milli:290,double_chance_milli:[750,750,500],
    draw_scores_milli:[90,160,0,0],normalized_entropy:.88,sensitivity_milli:55,tipping_scenarios:1,
    scenario_count:6,data_quality:'Teste sem dados externos'}
};
const fixture={version:1,generated_at:new Date().toISOString(),sources:[],days:[{date:day,games:[
  game, {...game,id:'shifted',home:'Hora alterada'},
  {...game,id:'unsafe',home:'Fonte inválida'}, {...game,id:'old',home:'Nota antiga'}
]}]};
const evidence={id:'fixture',kickoff:future,reviewed_at:earlier,evidence:'Há evidência a favor.',
  counterEvidence:'Há uma contraprova.',watch:'Falta verificar o onze.',
  sources:[{label:'Fonte de teste',url:'https://example.com/antevisao'}]};
const contextFixture={version:1,matches:[evidence,
  {...evidence,id:'shifted',kickoff:new Date(Date.parse(future)+60_000).toISOString()},
  {...evidence,id:'unsafe',sources:[{label:'URL de teste', url:'javascript:void(0)'}]},
  {...evidence,id:'old',reviewed_at:new Date(Date.now()-25*60*60*1000).toISOString()}
]};
const nativeFetch=window.fetch;
window.fetch=(url,...args)=>{
  if(String(url).includes('/ianal-previsoes/rolling.json'))
    return Promise.resolve(new Response(JSON.stringify(fixture),{headers:{'Content-Type':'application/json'}}));
  if(String(url).endsWith('/contexto.json'))
    return Promise.resolve(new Response(JSON.stringify(contextFixture),{headers:{'Content-Type':'application/json'}}));
  return nativeFetch.call(window,url,...args);
};
</script>
"""
        page = (ROOT / "previsoes/hoje/index.html").read_text().replace("<head>", "<head>"+fixture).encode()
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, *args):
        pass


@unittest.skipUnless(shutil.which("chromedriver"), "Requer Chrome e ChromeDriver")
class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(StaticFiles, directory=ROOT))
        cls.addClassCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.root = f"http://127.0.0.1:{server.server_port}/"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        driver = subprocess.Popen(["chromedriver", f"--port={port}"], stdout=subprocess.DEVNULL)
        cls.addClassCleanup(driver.wait, 8)
        cls.addClassCleanup(driver.terminate)
        cls.endpoint = f"http://127.0.0.1:{port}"
        cls.http = build_opener(ProxyHandler({}))
        for _ in range(60):
            try:
                cls.request("/status", method="GET")
                break
            except OSError:
                time.sleep(.1)
        options = {"args": ["--headless=new", "--disable-dev-shm-usage", "--disable-background-networking"]}
        session = cls.request("/session", {"capabilities": {"alwaysMatch": {
            "browserName": "chrome", "goog:chromeOptions": options}}})
        cls.endpoint += "/session/" + session["sessionId"]
        cls.addClassCleanup(cls.request, "", method="DELETE")

    @classmethod
    def request(cls, path, data=None, method="POST"):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(cls.endpoint+path, data=body, method=method, headers={"Content-Type": "application/json"})
        with cls.http.open(req, timeout=20) as response:
            return json.load(response)["value"]

    def js(self, code):
        return self.request("/execute/sync", {"script": "const $=s=>document.querySelector(s);"+code, "args": []})

    def wait(self, expression):
        for _ in range(100):
            if self.js("return !!("+expression+");"):
                return
            time.sleep(.05)
        self.fail(f"{expression} — {self.js('return document.body.innerText.slice(0,400)')}")

    def navigate(self, page, ready):
        self.request("/url", {"url": self.root + page})
        self.wait(ready+" && document.fonts.status==='loaded' && $('.poster').naturalWidth>0")

    def size(self, width, height=860):
        self.request("/goog/cdp/execute", {"cmd": "Emulation.setDeviceMetricsOverride",
            "params": {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": width <= 430 or height <= 430}})

    def test_layout(self):
        for page, selector in [("", ".game-link"), ("laboratorio/", "#archive tr"), ("previsoes/", ".jornada .save"),
                               ("previsoes/299/", "#results .save"), ("previsoes/hoje/", "#day-selector")]:
            self.navigate(page, f"$('{selector}')")
            if page == "laboratorio/":
                self.js("document.querySelectorAll('details.figures').forEach(e=>e.open=true)")
            for width in (320, 360, 390, 430, 600, 700, 768, 940, 941, 1024, 1100, 1140, 1199, 1200, 1240, 1280, 1347, 1348, 1366, 1440, 1920):
                with self.subTest(page=page, width=width):
                    self.size(width)
                    self.wait(f"innerWidth==={width}")
                    self.request("/execute/async", {"script":
                        "const done=arguments[0]; requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)));", "args":[]})
                    self.assertEqual(self.js("""
                        return [...document.querySelectorAll('html,body,h1,h2,.team,.distribution,.panel,.table-wrap,.section-title,.masthead,.btn,.mobile button,td,.metric-line,.controls,.date-picker,.game-action,#bins button,.metric-switch,.footer,.footer-links,.cta,.team-list,.duel-value,.duel-meta,.duel-slot,.duel-line,.change-game,.league-tools')]
                          .filter(e=>e.clientWidth && e.scrollWidth-e.clientWidth>2)
                          .map(e=>[e.className||e.tagName,e.scrollWidth-e.clientWidth,e.textContent.slice(0,40)]).slice(0,4)
                    """), [])
                    self.assertTrue(self.js("return document.fonts.check('900 40px \"Big Shoulders Display\"') && document.fonts.check('16px Lexend')"))
                    self.assertEqual(self.js("return getComputedStyle($('.mobile')).display !== 'none'"),width<=940)
                    if not page:
                        self.assertTrue(self.js("""
                            const cover = $('.front-cover'), art = $('.front-cover .poster');
                            return cover.offsetWidth >= innerWidth*.4 && art.offsetHeight>135 &&
                              art.offsetHeight===cover.offsetHeight && !!$('.duel-line')
                        """), "Capa ou comparação indisponível")
                    self.assertTrue(self.js("""
                        const title=$('h1 strong');
                        return title.offsetHeight < 1.3*parseFloat(getComputedStyle(title).lineHeight);
                    """), "Título dividido")
                    self.assertTrue(self.js("""
                        return [...document.querySelectorAll('.table-wrap:not(.stacked) td')].every(cell=>{
                            if (!cell.textContent.trim().endsWith('%')) return true;
                            const range=document.createRange();
                            range.selectNodeContents(cell);
                            return range.getBoundingClientRect().height <= parseFloat(getComputedStyle(cell).lineHeight)*1.3;
                        });
                    """), "Percentagem dividida")
                    if page and width <= 430:
                        self.assertTrue(self.js("return [...document.querySelectorAll('tbody tr')].every(e=>getComputedStyle(e).display==='grid')"))

    def test_home_and_saved(self):
        self.size(390)
        self.navigate("", "$('.game-link') && $('#bands')")
        self.assertEqual(self.js("return document.querySelectorAll('.game').length"), 9)
        self.js("$('.fixture[data-game=\"1\"]').click(); $('#bands').click()")
        self.assertTrue(self.js("return $('#match').textContent.includes('Estrela do Norte') && $('.range')!==null"))
        self.js("$('.game .save').click(); $('.mobile [data-view=saved]').click()")
        self.wait("$('#hits .save[aria-pressed=true]')")
        self.js("$('#close').click(); $('.game-link').click()")
        self.wait("$('.match-sheet[open] .model-matrix tbody tr')")
        self.assertEqual(self.js("return document.querySelectorAll('.model-matrix tbody tr').length"),4)
        self.assertTrue(self.js("return $('.match-sheet .save').getAttribute('aria-pressed')==='true'"))
        self.js("$('.sheet-bottom .text-link').click()")
        self.wait("$('#results .save[aria-pressed=true]')")
        self.assertEqual(self.js("return $('#results').rows.length"), 1)
        self.js("$('#results .save').click(); $('#reset').click()")
        self.assertEqual(self.js("return $('#results').rows.length"), 25)

    def test_navigation(self):
        self.size(1366)
        self.navigate("", "$('.game-link')")
        self.assertTrue(self.js("return [...document.querySelectorAll('.rail a')].every(a=>a.getAttribute('aria-label')===a.textContent)"))
        self.js("$('#next').click()")
        self.wait("$('#games').scrollLeft>20")
        self.js("$('.actions [data-view=menu]').click()")
        self.wait("$('#directory').open && $('#hits a')")
        self.js("$('#close').click()")
        self.wait("document.activeElement===$('.actions [data-view=menu]')")
        self.size(360)
        self.js("$('.mobile [data-view=search]').click(); $('.lookup input').value='SL Benfica'; $('.lookup input').dispatchEvent(new Event('input'))")
        self.wait("$('#hits a[href*=\"jogo=\"]')")
        self.assertEqual(self.js("return $('#hits').scrollWidth-$('#hits').clientWidth"),0)
        self.js("$('#hits .hit a').click()")
        self.wait("$('#directory').open && $('.match-sheet[open] .model-matrix')")
        self.assertIn("Benfica",self.js("return $('#match-title').textContent"))
        self.js("$('.dismiss').click()")
        self.wait("!$('.match-sheet') && $('#directory').open && document.activeElement===$('#hits .hit a')")

    def test_all_pages_in_mobile_menu_and_current_route(self):
        self.size(390)
        paths = ["", "previsoes/hoje/", "previsoes/", "previsoes/299/", "laboratorio/"]
        for path in paths:
            with self.subTest(path=path):
                self.navigate(path, "$('.mobile [data-view=menu]')")
                self.js("$('.mobile [data-view=menu]').click()")
                self.wait("$('#directory').open && $('.menu-pages a')")
                self.assertEqual(self.js("""
                    return [...document.querySelectorAll('.menu-pages a')].map(a=>new URL(a.href).pathname)
                """), ["/"+p for p in paths])
                self.assertEqual(self.js("""
                    return [...document.querySelectorAll('.menu-pages a[aria-current=page]')]
                          .map(a=>new URL(a.href).pathname)
                """), ["/"+path])
                self.js("$('#close').click()")
        self.js("$('.mobile [data-view=menu]').click()")
        self.js("""$('.menu-pages a[href$="/previsoes/hoje/"]').click()""")
        self.wait("location.pathname==='/previsoes/hoje/' && !!$('#matchdays')")

    def test_extended_edition_uses_original_match_sheet(self):
        for width in (390, 1440):
            with self.subTest(width=width):
                self.size(width)
                self.navigate("previsoes/299/", "$('#results tr') && $('#count').textContent.includes('845')")
                self.assertEqual(self.js("return $('#results').rows.length"), 25)
                self.js("$('#more').click()")
                self.assertEqual(self.js("return $('#results').rows.length"), 50)
                self.js("$('#edition').value='500'; $('#edition').dispatchEvent(new Event('change'))")
                self.assertIn("de 500", self.js("return $('#count').textContent"))
                self.js("$('#league').value='pl'; $('#league').dispatchEvent(new Event('change'))")
                self.assertIn("de 120", self.js("return $('#count').textContent"))
                self.js("$('#results .open-match').click()")
                self.wait("$('.match-sheet[open] .reading')")
                self.assertIn("provisório", self.js("return $('.match-sheet .lineup').textContent"))
                self.assertFalse(self.js("return !!$('.match-sheet .confidence')"))
                self.js("$('#tab-golos').click()")
                self.assertEqual(self.js("return document.querySelectorAll('#panel-golos .score-grid tbody td').length"),36)
                self.assertEqual(self.js("return document.querySelectorAll('#panel-golos .top-scores li').length"),3)
                self.assertLessEqual(self.js("return document.documentElement.scrollWidth-document.documentElement.clientWidth"),0)
                self.js("$('.dismiss').click()")
                self.navigate("previsoes/500/", "location.pathname==='/previsoes/299/' && $('#results tr')")
                self.assertIn("de 500", self.js("return $('#count').textContent"))
                self.assertEqual(self.js("return $('#edition').value"), "500")

    def test_round_of_thirty_leagues(self):
        for width in (390, 1440):
            with self.subTest(width=width):
                self.size(width)
                self.navigate("previsoes/299/?edicao=30#panel", "$('#results tr') && $('#count').textContent.includes('81')")
                self.assertEqual(self.js("return $('#coverage-list').children.length"),30)
                self.js("$('#league').value='mls'; $('#league').dispatchEvent(new Event('change'))")
                self.assertEqual(self.js("return $('#results').rows.length"),1)
                self.assertIn("Vancouver",self.js("return $('#results').textContent"))
                self.assertFalse(self.js("return !!$('#results img.flag')"))
                self.js("$('#league').value='nl.1'; $('#league').dispatchEvent(new Event('change'))")
                self.wait("$('#results img.flag')?.naturalWidth > 0")
                self.assertTrue(self.js("return $('#results img.flag').src.endsWith('/assets/flags/nl.svg')"))
                self.assertEqual(self.js("return $('#results img.flag').alt"), "")
                self.js("$('#league').value='mls'; $('#league').dispatchEvent(new Event('change'))")
                self.js("$('#results .open-match').click()")
                self.wait("$('.match-sheet[open] .reading')")
                self.assertIn("MLS",self.js("return $('.match-sheet .competition').textContent"))
                self.js("$('#tab-golos').click()")
                self.assertEqual(self.js("return $('#panel-golos .top-scores').children.length"),3)
                self.js("$('.dismiss').click(); $('#league').value='scope-brasileirao-serie-a'; $('#league').dispatchEvent(new Event('change'))")
                self.assertIn("Sem previsão nesta ronda",self.js("return $('#count').textContent"))
                self.assertEqual(self.js("return $('#results').rows.length"),0)
                self.assertLessEqual(self.js("return document.documentElement.scrollWidth-document.documentElement.clientWidth"),0)

    def test_rolling_prediction_details_layout(self):
        for width in (320,390,768,1440):
            with self.subTest(width=width):
                self.size(width)
                self.navigate("previsoes/hoje/?fixture=formatted-details", "$('.forecast-disclosure summary')")
                self.assertFalse(self.js("return $('.forecast-disclosure').open"))
                self.js("$('.forecast-disclosure summary').click()")
                self.assertTrue(self.js("return $('.forecast-disclosure').open"))
                self.assertEqual(self.js("""
                    return [...$('.rolling-game').querySelectorAll('.forecast-section h4')].map(e=>e.textContent)
                """), ["Resultados exatos","Golos esperados","Totais de golos","Dupla hipótese",
                        "Empates por marcador","Estabilidade da previsão","Qualidade dos dados"])
                self.assertEqual(self.js("return $('.rolling-game').querySelectorAll('.forecast-scores li').length"),5)
                self.assertTrue(self.js("""
                    const details=$('.forecast-disclosure'), metric=$('.forecast-metrics');
                    return getComputedStyle(metric).display==='grid'
                      && getComputedStyle(details).borderTopWidth==='1px'
                      && details.scrollWidth<=details.clientWidth+2
                      && document.documentElement.scrollWidth<=innerWidth+2
                      && $('.forecast-disclosure summary').getBoundingClientRect().height>=48
                """))
                self.assertIn("1,25", self.js("return document.querySelectorAll('.forecast-section')[1].innerText"))
                self.js("$('.forecast-disclosure summary').click()")
                self.assertFalse(self.js("return $('.forecast-disclosure').open"))

    def test_rolling_editorial_context_is_scoped_and_expires(self):
        self.size(390)
        self.navigate("previsoes/hoje/?fixture=formatted-details", "$('.forecast-context')")
        self.assertEqual(self.js("return document.querySelectorAll('.forecast-context').length"), 1)
        self.assertIn("Equipa A", self.js("return $('.forecast-context').closest('article').innerText"))
        self.assertIn("Não altera as probabilidades", self.js("return $('.forecast-context').innerText"))
        self.assertEqual(self.js("return $('.forecast-context a').href"), "https://example.com/antevisao")
        self.assertEqual(self.js("return document.querySelectorAll('.rolling-game').length"), 4)
        self.assertTrue(self.js("return $('.forecast-context').scrollWidth <= $('.forecast-context').clientWidth+2"))

    def test_calendar_and_sheets(self):
        self.size(320)
        self.navigate("previsoes/", "$('.jornada .open-match') && $('#dates .days button')")
        self.assertEqual(self.js("return $('.days').childElementCount"),4)
        for day, count in [(19,2),(20,3),(21,2),(22,2)]:
            self.js(f"""$('[data-day="2026-12-{day}"]').click()""")
            self.assertEqual(self.js("return document.querySelectorAll('tr[data-id]:not([hidden])').length"),count)
            self.assertTrue(self.js(f"""
                return [...document.querySelectorAll('tr[data-id]')].every(row=>
                  row.cells[0].textContent.startsWith('{day}/')===(row.getBoundingClientRect().height>0))
            """))
            self.js("$('tr[data-id]:not([hidden]) .open-match').click()")
            for i in range(count):
                if i:
                    self.js("$('.following').click()")
                self.wait("$('.match-sheet[open] .model-matrix tbody tr')")
                self.assertEqual(self.js("return $('.position').textContent"), f"{i+1} / {count}")
                self.assertEqual(self.js("return $('.following').disabled"),i+1==count)
                self.assertEqual(self.js("return $('.previous').disabled"),i==0)
                self.assertTrue(self.js("""
                    const rows = [...document.querySelectorAll('.model-matrix tbody tr')];
                    const cells = row => [...row.querySelectorAll('td')].map(td=>td.textContent);
                    return rows.length===4 && cells(rows[0]).every((p,j)=>p===document.querySelectorAll('.reading .distribution b')[j].textContent)
                      && rows.every(row=>cells(row).reduce((sum,p)=>sum+Math.round(10*parseFloat(p.replace(',','.'))),0)===1000);
                """))
                self.assertTrue(self.js(f"""
                    return $('.sheet-top .save').dataset.gameId===document.querySelectorAll('tr[data-id]:not([hidden])')[{i}].dataset.id
                """))
                self.assertEqual(self.js("""
                    return [...document.querySelectorAll('.match-sheet,.sheet-top,.sheet-body,.sheet-content,.goal-grid,.lineup,.model-matrix,.sheet-bottom,.reading-title,.model-matrix td,.model-matrix th,.lineup .team')]
                        .filter(e=>e.scrollWidth-e.clientWidth>2)
                        .map(e=>[e.className||e.tagName,e.scrollWidth-e.clientWidth,e.textContent.slice(0,40)])
                """),[])
            self.js("$('.dismiss').click()")
            self.wait("!$('.match-sheet') && document.activeElement===$('tr[data-id]:not([hidden]) .open-match')")
        self.js("$('.any-day').click()")
        self.assertEqual(self.js("return document.querySelectorAll('tr[data-id]:not([hidden])').length"),9)

    def test_leagues_and_combined_filters(self):
        self.size(390)
        self.navigate("", "$('.game-link')")
        self.assertEqual(self.js("return $('#competitions').childElementCount"),5)
        for league, total in [("bl1",72),("bl2",54),("bl3",64),("pl",100)]:
            self.js(f"""$('[data-league="{league}"]').click(); $('.game-link').click()""")
            self.assertEqual(self.js("return $('#games').childElementCount"),9)
            self.assertEqual(self.js("return $('.position').textContent"),f"1 / {total}")
            self.assertFalse(self.js("return !!$('.model-comparison,.shield.neutral')"))
            self.js("$('.following').click()")
            self.assertEqual(self.js("return $('.position').textContent"),f"2 / {total}")
            self.js("$('.dismiss').click()")
            self.wait("!$('.match-sheet')")
        self.js("$('#all-matches').click()")
        self.wait("$('#league')?.value==='pl' && $('#results tr')")
        self.assertEqual(self.js("return $('#results').rows.length"),25)
        self.assertIn("220 jogos",self.js("return $('#count').textContent"))
        self.js("$('#edition').value='299'; $('#edition').dispatchEvent(new Event('change'))")
        self.assertIn("100 jogos",self.js("return $('#count').textContent"))
        self.js("$('#edition').value=''; $('#edition').dispatchEvent(new Event('change'))")
        self.js("$('.days button').click()")
        self.assertEqual(self.js("return new Set([...$('#results').rows].map(r=>r.cells[0].textContent)).size"),1)
        self.js("$('#search').value='zzzzz'; $('#search').dispatchEvent(new Event('input'))")
        self.assertTrue(self.js("return $('#dates').hidden && $('#results').rows.length===0 && $('#more').hidden"))
        self.js("$('#reset').click(); $('#search').value='SLB'; $('#search').dispatchEvent(new Event('input'))")
        self.assertEqual(self.js("return $('#results').rows.length"),1)
        self.assertIn("Benfica",self.js("return $('#results').textContent"))

    def test_public_prospective_registry(self):
        self.size(390)
        self.navigate("laboratorio/?fixture=prospective-registry", "$('#audit-rows tr') && $('#audit-source-list li')")
        self.assertIn("edição desatualizada", self.js("return $('#audit-fresh').textContent"))
        self.assertIn("1 de 2 jogos", self.js("return $('#audit-fresh').textContent"))
        self.assertIn("1 jogo excluído por falta de duas previsões válidas", self.js("return $('#audit-status').textContent"))
        self.assertEqual(self.js("return $('#audit-rows').rows.length"), 2)
        self.assertEqual(self.js("return [...$('#audit-metric-rows').rows].map(r=>r.cells[1].textContent)"),["1","1"])
        self.assertEqual(self.js("return [...$('#audit-metric-rows').rows].map(r=>r.cells[3].textContent)"),["0,560","0,240"])
        self.js("$('#audit-league').value='Liga Beta'; $('#audit-league').dispatchEvent(new Event('change'))")
        self.assertEqual(self.js("return $('#audit-rows').rows.length"), 1)
        self.assertEqual(self.js("return [...$('#audit-metric-rows').rows].map(r=>r.cells[1].textContent)"),["0","0"])
        self.assertLessEqual(self.js("return document.documentElement.scrollWidth-document.documentElement.clientWidth"),0)
        self.size(1440)
        self.wait("innerWidth===1440 && !$('#audit-table').classList.contains('stacked')")
        self.js("$('#audit-league').value=''; $('#audit-league').dispatchEvent(new Event('change'))")
        self.assertLessEqual(self.js("return $('#audit-table').scrollWidth-$('#audit-table').clientWidth"),0)

    def test_laboratory_charts(self):
        self.size(360)
        self.navigate("laboratorio/", "$('#model-plot .metric-line') && $('#bins button')")
        for metric, column in [("accuracy",3),("brier",2),("log_loss",1)]:
            self.js(f"""$('[data-metric="{metric}"]').click()""")
            values = self.js("return [...document.querySelectorAll('.metric-line b')].map(b=>b.textContent)")
            self.assertEqual(len(values),4)
            self.assertEqual(values,self.js(f"return [...$('#metrics').rows].map(row=>row.cells[{column}].textContent)"))
        self.js("$('#cal-model').value='frequencia'; $('#cal-model').dispatchEvent(new Event('change'))")
        self.assertEqual(self.js("return $('#bins').childElementCount"),5)
        for i in range(5):
            self.js(f"$('#bins').children[{i}].click()")
            row = self.js(f"return [...$('#calibration').rows[{i}].cells].map(c=>c.textContent)")
            info = self.js("return $('#bin-reading').textContent")
            self.assertIn(row[0],info)
            if int(row[1]):
                self.assertIn(row[2],info)
                self.assertIn(row[3],info)
            else:
                self.assertIn("Sem jogos",info)

    def test_search_and_filters(self):
        self.size(1440)
        self.navigate("previsoes/299/", "$('#results tr')")
        self.js("$('.actions [data-view=search]').click(); $('.lookup input').value='guimaraes'; $('.lookup input').dispatchEvent(new Event('input'))")
        self.wait("$('#hits .hit a[href*=\"jogo=\"]')")
        self.js("$('#close').click(); $('#more').click()")
        self.assertEqual(self.js("return $('#results').rows.length"),50)
        self.js("$('#league').value='pt.1'; $('#filter').value='selected'; $('#filter').dispatchEvent(new Event('change'))")
        self.assertEqual(self.js("return $('#results').rows.length"),5)
        self.js("$('#filter').value='abstained'; $('#filter').dispatchEvent(new Event('change'))")
        self.assertEqual(self.js("return $('#results').rows.length"),4)
        self.navigate("laboratorio/#arquivo", "$('#archive tr')")
        self.js("$('#more').click()")
        self.assertEqual(self.js("return $('#archive').rows.length"),40)
        self.js("$('#filter').value='errors'; $('#filter').dispatchEvent(new Event('change'))")
        self.assertTrue(self.js("return [...$('#archive').rows].every(row=>row.cells[6].textContent.includes('Falha'))"))
        self.js("$('#cal-model').value='frequencia'; $('#cal-model').dispatchEvent(new Event('change'))")
        self.assertGreater(self.js("return $('#calibration').rows.length"),0)

    def test_comparison_and_deep_links(self):
        self.size(360)
        self.navigate("?jogoA=pt.1%2F11507&jogoB=pt.1%2F11505#comparar", "$('.duel-line')")
        self.assertIn("Benfica", self.js("return $('#picked-games .duel-open').textContent"))
        self.assertIn("Porto", self.js("return $('.duel-slot:last-child .duel-open').textContent"))
        self.assertEqual(self.js("""
            return [...document.querySelectorAll('.duel-line .duel-value:first-child b')]
                .map(el=>Math.round(parseFloat(el.textContent.replace(',','.'))*10))
        """),[82,129,789,729,549])
        self.js("$('.change-game').click()")
        self.wait("$('#directory').open && $('.hit-game')")
        self.js("$('.lookup input').value='Famalicão'; $('.lookup input').dispatchEvent(new Event('input'))")
        self.assertFalse(self.js("return !!$('.hit-game')"), "Um jogo não pode ser comparado consigo próprio")
        self.js("$('.lookup input').value='Arsenal'; $('.lookup input').dispatchEvent(new Event('input'))")
        self.wait("$('.hit-game')")
        self.js("$('.hit-game').click()")
        self.wait("!$('#directory').open && document.activeElement===$('.change-game')")
        self.assertIn("Arsenal", self.js("return $('.duel-open').textContent"))
        self.assertTrue(self.js("""
            const query = new URLSearchParams(location.search);
            return query.get('jogoA').startsWith('pl/') && query.get('jogoB')==='pt.1/11505' && location.hash==='#comparar';
        """))
        self.request("/refresh", {})
        self.wait("$('.duel-open')?.textContent.includes('Arsenal')")
        self.js("$('.duel-slot:last-child .duel-open').click()")
        self.wait("$('.match-sheet[open] .compare-link')")
        self.assertEqual(self.js("return $('.match-sheet .position').textContent"), "2 / 2")
        self.js("$('.match-sheet .compare-link').click()")
        self.wait("$('.duel-open')?.textContent.includes('Porto')")
        self.assertEqual(self.js("return $('#comparison-lines').querySelectorAll('.duel-line').length"), 5)

    def test_menu_and_list_view(self):
        self.navigate("", "$('.game-link') && $('.layout-options button')")
        self.js("$('[data-layout=list]').click(); $('[data-league=bl1]').click()")
        self.assertTrue(self.js("return $('#games').classList.contains('schedule') && $('#next').hidden"))
        for width, height in [(320,640),(390,844),(600,860),(667,375),(844,390),(999,768),(1000,800),(1440,960)]:
            with self.subTest(width=width,height=height):
                self.size(width,height)
                self.wait(f"innerWidth==={width}")
                self.assertEqual(self.js("""
                   return [...document.querySelectorAll('.team,.game-link,.game,.game-date,.game-top,.distribution,.game-action,.mobile button,.mobile a,.cta')]
                     .filter(e=>e.clientWidth && e.scrollWidth-e.clientWidth>2)
                     .map(e=>[e.className,e.scrollWidth-e.clientWidth,e.textContent.slice(0,40)]).slice(0,4)
                """),[])
                self.assertTrue(self.js("return $('.game').offsetHeight<220 && $('.front-cover').offsetHeight>135"))
                self.js("$('.masthead [data-view=menu]').click()")
                self.wait("$('#directory').open && $('.menu-art')?.naturalWidth>0")
                self.assertEqual(self.js("return document.querySelectorAll('.menu-pages a').length"),5)
                self.assertTrue(self.js("return [...document.querySelectorAll('.menu-pages a')].some(a=>new URL(a.href).pathname.endsWith('/previsoes/hoje/'))"))
                self.assertEqual(self.js("return document.querySelectorAll('.menu-tools a').length"),3)
                self.assertEqual(self.js("""
                    return ['#directory','#hits','.directory-bar','.menu-pages','.menu-tools']
                      .map(s=>[s,$(s).scrollWidth-$(s).clientWidth]).filter(([,extra])=>extra>2)
                """),[])
                self.js("$('#close').click()")
        self.js("$('[data-layout=cards]').click()")
        self.assertTrue(self.js("return !$('#next').hidden && $('[data-league=bl1]').getAttribute('aria-pressed')==='true'"))
        self.js("$('.masthead [data-view=search]').click(); $('.search-leagues [data-filter=pl]').click()")
        self.wait("$('.fixture-hit')")
        self.assertEqual(self.js("return document.querySelectorAll('.hit-game').length"),15)
        self.js("$('#more-hits').click()")
        self.assertEqual(self.js("return document.querySelectorAll('.hit-game').length"),30)
        self.assertTrue(self.js("return document.activeElement===document.querySelectorAll('.hit-game')[15]"))

    def test_saved_pair(self):
        self.size(390)
        self.navigate("", "$('.game-link')")
        self.js("$('.mobile [data-view=saved]').click()")
        self.wait("$('.empty-saved a')")
        self.js("$('#close').click(); document.querySelectorAll('.game .save')[1].click(); document.querySelectorAll('.game .save')[3].click()")
        self.js("$('.mobile [data-view=saved]').click()")
        self.wait("$('.duel-saved')")
        self.js("$('.duel-saved').click()")
        self.wait("$('.duel-open')?.textContent.includes('Arouca')")
        self.assertIn("Marítimo",self.js("return $('.duel-slot:last-child').textContent"))
        self.js("document.querySelectorAll('.game .save[aria-pressed=true]').forEach(button=>button.click())")
        self.assertEqual(self.js("return $('.mobile [data-view=saved]').dataset.count"),"")

    def test_intelligence_layer(self):
        self.size(390)
        self.navigate("", "$('#podium .pick-link') && $('#truth-elite').textContent.endsWith('%')")
        self.assertEqual(self.js("return [document.querySelectorAll('#podium .pick').length,document.querySelectorAll('#pick-list .pick').length,document.querySelectorAll('#podium .is-elite').length]"),[3,9,3])
        self.assertTrue(self.js("return document.querySelectorAll('.game .forecast-pick .confidence').length===9 && $('#truth-safe').textContent.endsWith('%')"))
        self.assertTrue(self.js("return [...document.querySelectorAll('.game .distribution')].every(d=>[...d.querySelectorAll('b')].reduce((s,b)=>s+parseInt(b.textContent),0)===100 && d.querySelectorAll('.is-top').length===1)"))
        self.js("$('#podium .pick-link').click()")
        self.wait("$('.match-sheet[open] .sheet-tabs')")
        self.assertEqual(self.js("return $('.match-sheet .position').textContent"),"1 / 12")
        self.assertEqual(self.js("return [...document.querySelectorAll('.tab-panel')].map(p=>p.hidden)"),[False,True,True])
        self.assertTrue(self.js("return !!$('#panel-resumo .intel-meter') && !!$('#panel-resumo .intel-safe.is-elite')"))
        overflow = """
            return [...document.querySelectorAll('.tab-panel:not([hidden]),.tab-panel:not([hidden]) *')]
              .filter(e=>e.clientWidth && e.scrollWidth-e.clientWidth>2).map(e=>[e.className,e.scrollWidth-e.clientWidth]).slice(0,4)
        """
        self.assertEqual(self.js(overflow),[])
        self.js("$('#tab-golos').click()")
        self.assertEqual(self.js("return document.querySelectorAll('#panel-golos .score-grid tbody td').length"),36)
        self.assertEqual(self.js("return document.querySelectorAll('.score-grid td.top').length"),3)
        self.assertEqual(self.js("return document.querySelectorAll('.ladder .split').length"),4)
        self.assertEqual(self.js(overflow),[])
        self.js("$('.following').click()")
        self.assertEqual(self.js("return $('#tab-golos').getAttribute('aria-selected')"),"true")
        self.js("$('#tab-golos').focus(); $('#tab-golos').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))")
        self.assertEqual(self.js("return [$('.match-sheet .position').textContent, document.activeElement.id, !!$('#panel-metodo .factors')]"),["2 / 12","tab-metodo",True])
        self.js("$('#tab-resumo').click()")
        self.js("$('.dismiss').click()")
        self.navigate("previsoes/299/?ordem=seguras", "$('#results tr .confidence')")
        self.assertEqual(self.js("return $('#order').value"),"safe")
        self.js("$('#order').value=''; $('#confidence').value='alta'; $('#confidence').dispatchEvent(new Event('change'))")
        self.assertTrue(self.js("return [...$('#results').rows].every(r=>r.querySelector('.confidence.alta'))"))
        self.assertEqual(self.js("return $('#results').rows.length"),8)
        self.js("$('#confidence').value='elite'; $('#confidence').dispatchEvent(new Event('change'))")
        self.assertEqual(self.js("return [...$('#results').rows].filter(r=>r.querySelector('.row-safe .elite')).length"),6)
        self.navigate("laboratorio/#confianca", "$('#tier-plot .tier-line')")
        self.assertEqual(self.js("return document.querySelectorAll('#tier-plot .tier-line').length"),3)
        self.assertEqual(self.js("return document.querySelectorAll('#coverage-plot .coverage-line').length"),5)
        self.assertTrue(self.js("return $('#trust-elite').textContent.endsWith('%')"))
        self.assertFalse(self.js("return $('#confianca').hidden"))
