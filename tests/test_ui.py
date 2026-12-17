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

    def size(self, width):
        self.request("/goog/cdp/execute", {"cmd": "Emulation.setDeviceMetricsOverride",
            "params": {"width": width, "height": 860, "deviceScaleFactor": 1, "mobile": width <= 430}})

    def test_layout(self):
        for page, selector in [("", ".game-link"), ("laboratorio/", "#archive tr"), ("previsoes/", ".jornada .save"),
                               ("previsoes/299/", "#results .save")]:
            self.navigate(page, f"$('{selector}')")
            if page == "laboratorio/":
                self.js("document.querySelectorAll('details.figures').forEach(e=>e.open=true)")
            for width in (320, 360, 390, 430, 700, 768, 940, 941, 1024, 1100, 1348, 1366, 1440, 1920):
                with self.subTest(page=page, width=width):
                    self.size(width)
                    self.wait(f"innerWidth==={width}")
                    self.request("/execute/async", {"script":
                        "const done=arguments[0]; requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)));", "args":[]})
                    self.assertEqual(self.js("""
                        return [...document.querySelectorAll('html,body,h1,h2,.team,.distribution,.panel,.table-wrap,.section-title,.masthead,.btn,.mobile button,td,.metric-line,.controls,.date-picker,.game-action,#bins button,.metric-switch')]
                          .filter(e=>e.clientWidth && e.scrollWidth-e.clientWidth>2)
                          .map(e=>[e.className||e.tagName,e.scrollWidth-e.clientWidth,e.textContent.slice(0,40)]).slice(0,4)
                    """), [])
                    self.assertTrue(self.js("return document.fonts.check('900 40px \"Big Shoulders Display\"') && document.fonts.check('16px Lexend')"))
                    self.assertEqual(self.js("return getComputedStyle($('.mobile')).display !== 'none'"),width<=940)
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
        self.assertEqual(self.js("return document.querySelectorAll('.model-matrix tbody tr').length"),3)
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
                    return rows.length===3 && cells(rows[0]).every((p,j)=>p===document.querySelectorAll('.reading .distribution b')[j].textContent)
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
        self.assertIn("100 jogos",self.js("return $('#count').textContent"))
        self.js("$('.days button').click()")
        self.assertEqual(self.js("return new Set([...$('#results').rows].map(r=>r.cells[0].textContent)).size"),1)
        self.js("$('#search').value='zzzzz'; $('#search').dispatchEvent(new Event('input'))")
        self.assertTrue(self.js("return $('#dates').hidden && $('#results').rows.length===0 && $('#more').hidden"))
        self.js("$('#reset').click(); $('#search').value='SLB'; $('#search').dispatchEvent(new Event('input'))")
        self.assertEqual(self.js("return $('#results').rows.length"),1)
        self.assertIn("Benfica",self.js("return $('#results').textContent"))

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
