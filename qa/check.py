"""PARTY PICK — QA (mobile 390x844) against local or live URL.

Usage:
  LD_LIBRARY_PATH=/workspace/qa-one-line-budget/debs/root/usr/lib/x86_64-linux-gnu \
  python3 qa/check.py <url> <label>
"""
import json, os, sys, threading, functools, http.server, socketserver, time

from playwright.sync_api import sync_playwright

ROOT = "/workspace/party-pick"
SHOTS = f"{ROOT}/shots"
os.makedirs(SHOTS, exist_ok=True)

LABEL = sys.argv[2] if len(sys.argv) > 2 else "local"
TARGET = sys.argv[1] if len(sys.argv) > 1 else None

# --- tiny local server when no URL given ---
HTTPD = None
if TARGET is None:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a):
            pass
    class TS(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True
    handler = functools.partial(Quiet, directory=ROOT)
    HTTPD = TS(("127.0.0.1", 0), handler)
    port = HTTPD.server_address[1]
    threading.Thread(target=HTTPD.serve_forever, daemon=True).start()
    URL = f"http://127.0.0.1:{port}/"
else:
    URL = TARGET

BUILD = "2026-12-20a"
results = []

def check(name, ok, extra=""):
    results.append({"name": name, "ok": bool(ok), "extra": str(extra)})
    print(("PASS " if ok else "FAIL ") + name + (f"  [{extra}]" if extra != "" else ""))

def shot(page, name, full=False):
    path = f"{SHOTS}/{name}.png" if LABEL == "live" else f"{SHOTS}/local-{name}.png"
    page.screenshot(path=path, full_page=full)
    return path

def clipboard(page):
    return page.evaluate("() => navigator.clipboard.readText()")

def canvas_painted(page, canvas_id):
    return page.evaluate("""(id) => {
        const c = document.getElementById(id);
        const ctx = c.getContext('2d');
        const d = ctx.getImageData(0, 0, c.width, c.height).data;
        let n = 0;
        for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++;
        return n;
    }""", canvas_id)

def no_overflow(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")

def switch_tab(page, tab):
    page.locator(f'#tab-{tab}').click()
    page.wait_for_timeout(220)

def main():
    console_errors, page_errors, req_fails = [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=[
            "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu",
            "--disable-features=AudioServiceOutOfProcess",
        ])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul",
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("requestfailed", lambda r: req_fails.append(r.url))

        # ---------- 0. static files + load ----------
        for fn in ["version.json", "robots.txt", "sitemap.xml"]:
            r = page.request.get(URL + fn)
            body = r.text() if r.ok else ""
            if fn == "version.json":
                try:
                    v = json.loads(body)
                    check("version.json build", r.status == 200 and v.get("build") == BUILD, f"{r.status} {v.get('build')}")
                except Exception as e:
                    check("version.json build", False, f"{r.status} {e}")
            elif fn == "robots.txt":
                check("robots.txt", r.status == 200 and "Sitemap:" in body and "party-pick/sitemap.xml" in body, str(r.status))
            else:
                check("sitemap.xml", r.status == 200 and "party-pick/" in body, str(r.status))
        og = page.request.get(URL + "og-image.png")
        check("og-image.png 200", og.status == 200, str(og.status))

        resp = page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(450)
        check("HTTP 200", resp is not None and resp.status == 200, resp.status if resp else "no resp")

        # ---------- 1. SEO / chrome ----------
        title = page.title()
        check("title", "PARTY PICK" in title and "사다리타기" in title, title)
        check("build tag", page.locator("#buildTag").inner_text().strip() == BUILD, page.locator("#buildTag").inner_text())
        meta = page.evaluate("""() => {
            const g = (sel, attr) => { const e = document.querySelector(sel); return e ? (e.getAttribute(attr) || '') : ''; };
            return {
                desc: g('meta[name="description"]', 'content'),
                kw: g('meta[name="keywords"]', 'content'),
                canonical: g('link[rel="canonical"]', 'href'),
                ogTitle: g('meta[property="og:title"]', 'content'),
                ogUrl: g('meta[property="og:url"]', 'content'),
                ogImage: g('meta[property="og:image"]', 'content'),
                tw: g('meta[name="twitter:card"]', 'content'),
                ld: document.querySelector('script[type="application/ld+json"]') ? document.querySelector('script[type="application/ld+json"]').textContent : ''
            };
        }""")
        check("meta description", len(meta["desc"]) > 60 and "사다리타기" in meta["desc"], len(meta["desc"]))
        check("meta keywords", "사다리타기" in meta["kw"] and "룰렛" in meta["kw"] and "제비뽑기" in meta["kw"] and "팀 나누기" in meta["kw"])
        check("canonical", meta["canonical"] == "https://j41945732-a11y.github.io/party-pick/", meta["canonical"])
        check("OG tags", "PARTY PICK" in meta["ogTitle"] and meta["ogUrl"].endswith("/party-pick/") and meta["ogImage"].endswith("/party-pick/og-image.png"))
        check("twitter card", meta["tw"] == "summary_large_image", meta["tw"])
        try:
            ld = json.loads(meta["ld"])
            check("JSON-LD WebApplication", ld.get("@type") == "WebApplication" and ld.get("name") == "PARTY PICK")
        except Exception as e:
            check("JSON-LD WebApplication", False, str(e))
        hub = page.locator("a.hub-link")
        check("hub link", hub.get_attribute("href") == "https://j41945732-a11y.github.io/", hub.get_attribute("href"))
        slot = page.locator('.ad-slot[data-ad-slot="bottom"]')
        check("AD SLOT bottom", slot.count() == 1 and "AD SLOT" in slot.inner_text(), slot.inner_text().replace("\n", " "))
        check("no horizontal overflow (ladder)", no_overflow(page), f'{page.evaluate("document.documentElement.scrollWidth")}/{page.evaluate("window.innerWidth")}')
        check("update bar hidden (same build)", page.locator("#updateBar").is_hidden())

        # ---------- 2. LADDER ----------
        st = page.evaluate("window.__partyPick.state()")
        check("ladder default 4 players", len(st["ladder"]["names"]) == 4 and page.locator("#ladderInputs .pair-row").count() == 4, st["ladder"]["names"])
        check("ladder count label", page.locator("#ladCountVal").inner_text() == "4명", page.locator("#ladCountVal").inner_text())
        painted = canvas_painted(page, "ladderCanvas")
        check("ladder canvas painted", painted > 800, painted)
        rungs = page.evaluate("window.__partyPick.ladder.rungs()")
        valid = len(rungs) == 9 and all(all(0 <= c <= 2 for c in row) and all(row[i] > row[i-1] + 1 for i in range(1, len(row))) for row in rungs)
        check("ladder rungs valid (9 rows, no adjacent)", valid and all(len(row) >= 1 for row in rungs), rungs)

        # edit name
        page.fill('[data-lad-name="0"]', "철수")
        page.wait_for_timeout(150)
        check("ladder name edit saved", page.evaluate("window.__partyPick.state().ladder.names[0]") == "철수")
        page.fill('[data-lad-name="0"]', "민수")
        page.wait_for_timeout(100)

        # presets
        page.locator('#ladderPresets [data-lad-preset="coffee"]').click()
        page.wait_for_timeout(180)
        st = page.evaluate("window.__partyPick.state()")
        check("ladder preset coffee", st["ladder"]["results"].count("커피") >= 1 and st["ladder"]["results"].count("통과") >= 1 and st["ladder"]["preset"] == "coffee", st["ladder"]["results"])
        check("ladder preset chip active", "is-active" in page.locator('#ladderPresets [data-lad-preset="coffee"]').get_attribute("class"))
        page.locator('#ladderPresets [data-lad-preset="prize"]').click()
        page.wait_for_timeout(180)
        st = page.evaluate("window.__partyPick.state()")
        check("ladder preset prize", st["ladder"]["results"].count("당첨") == 2 and st["ladder"]["results"].count("꽝") == 2, st["ladder"]["results"])

        # count stepper 4 -> 8 -> 4
        for _ in range(4):
            page.locator("#ladCountPlus").click()
            page.wait_for_timeout(60)
        check("ladder count 8", page.locator("#ladderInputs .pair-row").count() == 8 and page.locator("#ladCountVal").inner_text() == "8명", page.locator("#ladCountVal").inner_text())
        check("ladder canvas repainted at 8", canvas_painted(page, "ladderCanvas") > 800)
        for _ in range(4):
            page.locator("#ladCountMinus").click()
            page.wait_for_timeout(60)
        check("ladder count back to 4", page.locator("#ladderInputs .pair-row").count() == 4 and page.locator("#ladCountVal").inner_text() == "4명", page.locator("#ladCountVal").inner_text())

        # shuffle -> rungs change
        rungs1 = page.evaluate("window.__partyPick.ladder.rungs()")
        page.locator("#ladderShuffle").click()
        page.wait_for_timeout(250)
        rungs2 = page.evaluate("window.__partyPick.ladder.rungs()")
        check("ladder shuffle new rungs", rungs1 != rungs2 and len(rungs2) == 9, "")
        check("ladder shuffle clears results", page.locator("#ladderResults").is_hidden() and page.evaluate("window.__partyPick.state().ladder.showAll") is False)
        check("shuffle audio", "shuffle" in page.evaluate("window.__partyPick.audio().events"), "")

        # run trace animation
        page.evaluate("window.__partyPick.clearAudio()")
        page.locator("#ladderRun").click()
        page.wait_for_timeout(250)
        check("ladder trace animating", page.evaluate("window.__partyPick.ladder.animating()") is True)
        page.wait_for_function("() => !window.__partyPick.ladder.animating() && window.__partyPick.state().ladder.showAll === true", timeout=20000)
        page.wait_for_timeout(250)
        st = page.evaluate("window.__partyPick.state()")
        check("ladder trace complete (4/4)", all(st["ladder"]["traced"]) and st["ladder"]["showAll"] is True, st["ladder"]["traced"])
        rows = page.evaluate("window.__partyPick.ladder.rows()")
        tos = sorted(r["to"] for r in rows)
        check("ladder results bijection", tos == sorted(st["ladder"]["results"]), tos)
        check("ladder result rows rendered", page.locator("#ladderResults .result-row").count() == 4 and page.locator('#ladderResults .result-row[data-done="1"]').count() == 4)
        check("ladder result texts match", all(page.locator("#ladderResults .result-row").nth(i).get_attribute("data-to") == rows[i]["to"] for i in range(4)))
        ev = page.evaluate("window.__partyPick.audio().events")
        check("ladder trace audio (step+fanfare)", "fanfare" in ev and "step" in ev, ev[:12])
        check("ladder run button relabel", "다시 추적" in page.locator("#ladderRun").inner_text(), page.locator("#ladderRun").inner_text())
        page.wait_for_timeout(2600)
        page.evaluate("window.scrollTo(0, 0)")
        shot(page, "ladder", full=True)

        # show all after new shuffle
        page.locator("#ladderShuffle").click()
        page.wait_for_timeout(200)
        page.locator("#ladderShowAll").click()
        page.wait_for_timeout(250)
        st = page.evaluate("window.__partyPick.state()")
        check("ladder show all", st["ladder"]["showAll"] is True and all(st["ladder"]["traced"]), st["ladder"]["showAll"])
        check("ladder show all rows", page.locator("#ladderResults .result-row").count() == 4 and page.locator('#ladderResults .result-row[data-done="1"]').count() == 4)

        # copy
        page.locator("#ladderCopy").click()
        page.wait_for_timeout(350)
        clip = clipboard(page)
        ltext = page.evaluate("window.__partyPick.ladder.text()")
        check("ladder copy clipboard", clip == ltext and clip.startswith("🪜 사다리타기 결과") and clip.count(" → ") == 4, clip.replace("\n", " | ")[:120])
        check("ladder copy toast", "복사" in page.locator("#toast").inner_text(), page.locator("#toast").inner_text())

        # ---------- 3. THEME ----------
        page.locator('[data-theme-btn="sunset"]').click()
        page.wait_for_timeout(250)
        check("theme sunset", page.evaluate("document.documentElement.getAttribute('data-theme')") == "sunset" and page.evaluate("window.__partyPick.state().theme") == "sunset")
        check("sunset canvas repainted", canvas_painted(page, "ladderCanvas") > 800)
        page.wait_for_timeout(2500)
        shot(page, "ladder-sunset")
        page.locator('[data-theme-btn="night"]').click()
        page.wait_for_timeout(250)
        check("theme night", page.evaluate("document.documentElement.getAttribute('data-theme')") == "night")
        check("night canvas repainted", canvas_painted(page, "ladderCanvas") > 800)
        page.wait_for_timeout(2500)
        shot(page, "ladder-night")
        page.locator('[data-theme-btn="day"]').click()
        page.wait_for_timeout(200)
        check("theme back to day", page.evaluate("document.documentElement.getAttribute('data-theme')") == "day")
        check("no overflow after ladder", no_overflow(page))

        # ---------- 4. ROULETTE ----------
        switch_tab(page, "roulette")
        check("roulette panel visible", page.locator("#panel-roulette").is_visible() and page.locator("#panel-ladder").is_hidden())
        st = page.evaluate("window.__partyPick.state()")
        check("roulette default lunch preset (8)", st["roulette"]["preset"] == "lunch" and len(st["roulette"]["items"]) == 8 and page.locator("#wheelItems .wi-row").count() == 8, st["roulette"]["items"])
        wp = canvas_painted(page, "wheelCanvas")
        check("wheel canvas painted", wp > 2000, wp)
        check("no overflow (roulette)", no_overflow(page))

        page.locator('#roulettePresets [data-roulette-preset="penalty"]').click()
        page.wait_for_timeout(220)
        st = page.evaluate("window.__partyPick.state()")
        check("roulette penalty preset", len(st["roulette"]["items"]) == 6 and st["roulette"]["items"][0] == "노래 한 곡" and st["roulette"]["preset"] == "penalty", st["roulette"]["items"])
        page.locator('#roulettePresets [data-roulette-preset="order"]').click()
        page.wait_for_timeout(220)
        st = page.evaluate("window.__partyPick.state()")
        check("roulette order preset", st["roulette"]["items"] == ["1번", "2번", "3번", "4번", "5번", "6번"], st["roulette"]["items"])
        page.locator('#roulettePresets [data-roulette-preset="lunch"]').click()
        page.wait_for_timeout(220)
        st = page.evaluate("window.__partyPick.state()")
        check("roulette back to lunch", st["roulette"]["items"][0] == "김치찌개" and len(st["roulette"]["items"]) == 8)

        # edit item -> custom preset
        page.fill('#wheelItems [data-wi="0"]', "김밥")
        page.wait_for_timeout(180)
        st = page.evaluate("window.__partyPick.state()")
        check("wheel item edit", st["roulette"]["items"][0] == "김밥" and st["roulette"]["preset"] == "custom" and page.locator("#roulettePresets .chip.is-active").count() == 0, st["roulette"]["items"][0])
        # add + delete + restore visibility
        page.locator("#addWheelItem").click()
        page.wait_for_timeout(180)
        check("wheel add item", len(page.evaluate("window.__partyPick.state().roulette.items")) == 9 and page.locator("#wheelItems .wi-row").count() == 9)
        page.locator('#wheelItems [data-wi-del="8"]').click()
        page.wait_for_timeout(180)
        check("wheel delete item", len(page.evaluate("window.__partyPick.state().roulette.items")) == 8 and page.evaluate("window.__partyPick.state().roulette.excluded.length") == 1)
        check("restore button visible", page.locator("#restoreExcluded").is_visible())
        page.locator('#roulettePresets [data-roulette-preset="lunch"]').click()
        page.wait_for_timeout(220)
        check("lunch preset resets excluded", page.evaluate("window.__partyPick.state().roulette.excluded.length") == 0 and page.locator("#restoreExcluded").is_hidden())

        # spin 1: toggle off, close keeps items
        check("exclude toggle default off", page.locator("#excludeToggle").is_checked() is False and page.evaluate("window.__partyPick.state().roulette.exclude") is False)
        page.evaluate("window.__partyPick.clearAudio()")
        page.locator("#spinBtn").click()
        page.wait_for_timeout(250)
        check("wheel spinning started", page.evaluate("window.__partyPick.roulette.spinning()") is True)
        page.wait_for_function("() => !window.__partyPick.roulette.spinning()", timeout=15000)
        page.wait_for_timeout(300)
        check("winner modal shown", page.locator("#winnerModal").is_visible())
        winner1 = page.locator("#winnerName").inner_text().strip()
        items_now = page.evaluate("window.__partyPick.state().roulette.items")
        check("winner in items", winner1 in items_now and winner1 != "", winner1)
        ev = page.evaluate("window.__partyPick.audio().events")
        check("wheel audio ticks+fanfare", ev.count("tick") >= 8 and "fanfare" in ev, f"ticks={ev.count('tick')} fanfare={'fanfare' in ev}")
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        shot(page, "roulette")
        check("history after spin 1", page.evaluate("window.__partyPick.state().roulette.history.length") == 1 and page.locator("#rouletteHistory .h-chip").count() == 1)
        page.locator("#modalClose").click()
        page.wait_for_timeout(200)
        check("modal closed", page.locator("#winnerModal").is_hidden())
        check("close w/o toggle keeps items", len(page.evaluate("window.__partyPick.state().roulette.items")) == 8)
        page.wait_for_timeout(600)
        shot(page, "roulette-wheel")

        # spin 2: exclude button removes winner and auto re-spins
        page.locator("#spinBtn").click()
        page.wait_for_timeout(200)
        page.wait_for_function("() => !window.__partyPick.roulette.spinning()", timeout=15000)
        page.wait_for_timeout(250)
        winner2 = page.locator("#winnerName").inner_text().strip()
        page.locator("#modalExcludeSpin").click()
        page.wait_for_timeout(350)
        st = page.evaluate("window.__partyPick.state()")
        check("exclude removes winner", len(st["roulette"]["items"]) == 7 and st["roulette"]["excluded"][0]["item"] == winner2, f"{winner2} / left={len(st['roulette']['items'])}")
        check("exclude auto re-spin", page.evaluate("window.__partyPick.roulette.spinning()") is True)
        page.wait_for_function("() => !window.__partyPick.roulette.spinning()", timeout=15000)
        page.wait_for_timeout(300)
        winner3 = page.locator("#winnerName").inner_text().strip()
        st = page.evaluate("window.__partyPick.state()")
        check("re-spin winner avoids excluded", winner3 != winner2 and winner3 in st["roulette"]["items"], f"{winner3}")
        page.locator("#modalClose").click()
        page.wait_for_timeout(200)
        st = page.evaluate("window.__partyPick.state()")
        check("history grows to 3", len(st["roulette"]["history"]) == 3 and page.locator("#rouletteHistory .h-chip").count() == 3, len(st["roulette"]["history"]))
        # restore
        page.locator("#restoreExcluded").click()
        page.wait_for_timeout(220)
        st = page.evaluate("window.__partyPick.state()")
        check("restore excluded -> 8 items", len(st["roulette"]["items"]) == 8 and len(st["roulette"]["excluded"]) == 0 and page.locator("#restoreExcluded").is_hidden(), len(st["roulette"]["items"]))

        # spin 3: toggle ON -> spinAgain auto excludes + re-spin
        page.locator("#excludeToggle").check()
        page.wait_for_timeout(120)
        check("exclude toggle on", page.evaluate("window.__partyPick.state().roulette.exclude") is True)
        page.locator("#spinBtn").click()
        page.wait_for_timeout(200)
        page.wait_for_function("() => !window.__partyPick.roulette.spinning()", timeout=15000)
        page.wait_for_timeout(250)
        winner4 = page.locator("#winnerName").inner_text().strip()
        page.locator("#modalSpinAgain").click()
        page.wait_for_timeout(350)
        st = page.evaluate("window.__partyPick.state()")
        check("spinAgain excludes when toggle on", len(st["roulette"]["items"]) == 7 and winner4 not in st["roulette"]["items"], f"{winner4} left={len(st['roulette']['items'])}")
        check("spinAgain auto re-spin", page.evaluate("window.__partyPick.roulette.spinning()") is True)
        page.wait_for_function("() => !window.__partyPick.roulette.spinning()", timeout=15000)
        page.wait_for_timeout(300)
        page.locator("#modalClose").click()
        page.wait_for_timeout(200)
        st = page.evaluate("window.__partyPick.state()")
        check("close with toggle on also excludes", len(st["roulette"]["items"]) == 6 and len(st["roulette"]["excluded"]) == 2, len(st["roulette"]["items"]))
        page.locator("#excludeToggle").uncheck()
        page.wait_for_timeout(120)
        page.locator("#restoreExcluded").click()
        page.wait_for_timeout(220)
        st = page.evaluate("window.__partyPick.state()")
        check("restore all -> 8 items", len(st["roulette"]["items"]) == 8 and len(st["roulette"]["excluded"]) == 0)
        page.locator('#roulettePresets [data-roulette-preset="lunch"]').click()
        page.wait_for_timeout(200)
        check("roulette reset for later (8 items)", len(page.evaluate("window.__partyPick.state().roulette.items")) == 8)

        # ---------- 5. DRAW ----------
        switch_tab(page, "draw")
        check("draw panel visible", page.locator("#panel-draw").is_visible())
        st = page.evaluate("window.__partyPick.state()")
        check("draw default 6 cards 2 wins", st["draw"]["total"] == 6 and st["draw"]["wins"] == 2 and sum(st["draw"]["deck"]) == 2 and page.locator("#drawGrid .draw-card").count() == 6, st["draw"]["deck"])
        check("draw status initial", page.locator("#drawStatus").inner_text() == "총 6장 · 당첨 2개 · 꽝 4개", page.locator("#drawStatus").inner_text())
        check("no overflow (draw)", no_overflow(page))

        page.locator("#drawTotalPlus").click()
        page.wait_for_timeout(160)
        st = page.evaluate("window.__partyPick.state()")
        check("draw total 7", st["draw"]["total"] == 7 and page.locator("#drawGrid .draw-card").count() == 7 and sum(st["draw"]["deck"]) == 2, page.locator("#drawTotalVal").inner_text())
        page.locator("#drawTotalMinus").click()
        page.wait_for_timeout(160)
        page.locator("#drawWinsPlus").click()
        page.wait_for_timeout(160)
        st = page.evaluate("window.__partyPick.state()")
        check("draw wins 3", st["draw"]["wins"] == 3 and sum(st["draw"]["deck"]) == 3 and page.locator("#drawWinsVal").inner_text() == "3개", st["draw"]["deck"])
        page.locator("#drawWinsMinus").click()
        page.wait_for_timeout(160)
        st = page.evaluate("window.__partyPick.state()")
        check("draw wins back to 2", st["draw"]["wins"] == 2 and sum(st["draw"]["deck"]) == 2 and st["draw"]["flipped"] == [])

        # flip one card
        page.evaluate("window.__partyPick.clearAudio()")
        page.locator('#drawGrid [data-card="0"]').click()
        page.wait_for_timeout(420)
        st = page.evaluate("window.__partyPick.state()")
        check("card 0 flipped", st["draw"]["flipped"] == [0] and "is-flipped" in page.locator('#drawGrid [data-card="0"]').get_attribute("class"), st["draw"]["flipped"])
        check("card 0 disabled after flip", page.locator('#drawGrid [data-card="0"]').is_disabled())
        check("flip audio", "flip" in page.evaluate("window.__partyPick.audio().events"))
        check("status updated after flip", page.locator("#drawStatus").inner_text() != "총 6장 · 당첨 2개 · 꽝 4개", page.locator("#drawStatus").inner_text())

        # flip the rest
        for i in range(1, 6):
            page.locator(f'#drawGrid [data-card="{i}"]').click()
            page.wait_for_timeout(120)
        page.wait_for_timeout(900)
        st = page.evaluate("window.__partyPick.state()")
        ev = page.evaluate("window.__partyPick.audio().events")
        check("all 6 cards flipped", len(st["draw"]["flipped"]) == 6 and page.locator("#drawGrid .draw-card.is-flipped").count() == 6)
        check("draw win count 2", page.locator("#drawGrid .dc-win").count() == 2 and page.locator("#drawGrid .dc-lose").count() == 4, f"win={page.locator('#drawGrid .dc-win').count()} lose={page.locator('#drawGrid .dc-lose').count()}")
        check("draw win count matches deck", sum(st["draw"]["deck"]) == 2 and page.locator("#drawGrid .dc-win").count() == 2)
        check("draw all flipped status", "모두 뒤집었어요" in page.locator("#drawStatus").inner_text() and "당첨 2개" in page.locator("#drawStatus").inner_text(), page.locator("#drawStatus").inner_text())
        check("draw audio 6 flips + 2 fanfares", ev.count("flip") == 6 and ev.count("fanfare") == 2, f"flip={ev.count('flip')} fanfare={ev.count('fanfare')}")

        page.locator("#drawCopy").click()
        page.wait_for_timeout(350)
        clip = clipboard(page)
        check("draw copy clipboard", clip.startswith("🎴 제비뽑기 결과 (당첨 2 / 전체 6장)") and clip.count("당첨 🎉") == 2 and clip.count("꽝") == 4, clip.replace("\n", " | ")[:140])

        page.locator("#drawReset").click()
        page.wait_for_timeout(250)
        st = page.evaluate("window.__partyPick.state()")
        check("draw reset", st["draw"]["flipped"] == [] and page.locator("#drawGrid .draw-card.is-flipped").count() == 0 and sum(st["draw"]["deck"]) == 2 and page.locator("#drawStatus").inner_text() == "총 6장 · 당첨 2개 · 꽝 4개")
        check("draw reset audio shuffle", "shuffle" in page.evaluate("window.__partyPick.audio().events"))
        # reveal 3 cards for screenshot
        for i in (1, 3, 4):
            page.locator(f'#drawGrid [data-card="{i}"]').click()
            page.wait_for_timeout(120)
        page.wait_for_timeout(2700)
        page.evaluate("window.scrollTo(0, 0)")
        shot(page, "draw")

        # ---------- 6. TEAMS ----------
        switch_tab(page, "teams")
        check("teams panel visible", page.locator("#panel-teams").is_visible())
        check("teams default text", page.locator("#teamNames").input_value() == "민수, 지영, 도윤, 서연, 하준, 지우, 수아, 현우" and page.locator("#teamCountLabel").inner_text() == "8명", page.locator("#teamCountLabel").inner_text())
        check("no overflow (teams)", no_overflow(page))
        page.fill("#teamNames", "민수, 지영\n도윤, 서연\n하준, 지우, 수아")
        page.wait_for_timeout(200)
        check("teams parse newline/comma (7)", page.locator("#teamCountLabel").inner_text() == "7명", page.locator("#teamCountLabel").inner_text())
        page.evaluate("window.__partyPick.clearAudio()")
        page.locator("#teamShuffle").click()
        page.wait_for_timeout(400)
        cards = page.locator("#teamResult .team-card")
        sizes = sorted([int(cards.nth(i).get_attribute("data-team-size")) for i in range(cards.count())], reverse=True)
        check("teams 3 cards [3,2,2]", cards.count() == 3 and sizes == [3, 2, 2], sizes)
        members = page.locator("#teamResult .member").all_inner_texts()
        check("teams all 7 names once", sorted(members) == sorted(["민수", "지영", "도윤", "서연", "하준", "지우", "수아"]), members)
        ttext = page.evaluate("window.__partyPick.teams.text()")
        check("teams text format", ttext.startswith("🎲 팀 나누기 결과 (7명 · 3팀)") and "[A팀 · 3명]" in ttext and "[C팀 · 2명]" in ttext, ttext.replace("\n", " | ")[:120])
        ev = page.evaluate("window.__partyPick.audio().events")
        check("teams audio (shuffle+fanfare)", "shuffle" in ev and "fanfare" in ev, ev)
        page.locator("#teamCopy").click()
        page.wait_for_timeout(350)
        clip = clipboard(page)
        check("teams copy clipboard equals text", clip == ttext, clip.replace("\n", " | ")[:120])
        page.wait_for_timeout(2600)
        page.evaluate("window.scrollTo(0, 0)")
        shot(page, "teams")

        # change to 4 teams
        page.locator('#teamCountSeg [data-teams="4"]').click()
        page.wait_for_timeout(200)
        check("teams 4 selected clears result", "is-active" in page.locator('#teamCountSeg [data-teams="4"]').get_attribute("class") and page.locator("#teamResult").is_hidden() and page.evaluate("window.__partyPick.state().teams.teamCount") == 4)
        page.locator("#teamShuffle").click()
        page.wait_for_timeout(350)
        cards = page.locator("#teamResult .team-card")
        sizes4 = sorted([int(cards.nth(i).get_attribute("data-team-size")) for i in range(cards.count())], reverse=True)
        check("teams 4 cards [2,2,2,1]", cards.count() == 4 and sizes4 == [2, 2, 2, 1], sizes4)

        # invalid: single name
        page.fill("#teamNames", "혼자")
        page.wait_for_timeout(200)
        page.locator("#teamShuffle").click()
        page.wait_for_timeout(250)
        check("teams invalid single name toast", "2명 이상" in page.locator("#toast").inner_text() and page.locator("#teamResult").is_hidden(), page.locator("#toast").inner_text())
        # sample fill + 3 teams
        page.locator("#teamSample").click()
        page.wait_for_timeout(200)
        page.locator('#teamCountSeg [data-teams="3"]').click()
        page.wait_for_timeout(150)
        page.locator("#teamShuffle").click()
        page.wait_for_timeout(350)
        cards = page.locator("#teamResult .team-card")
        sizes3 = sorted([int(cards.nth(i).get_attribute("data-team-size")) for i in range(cards.count())], reverse=True)
        check("teams sample 8 -> 3 teams [3,3,2]", cards.count() == 3 and sizes3 == [3, 3, 2], sizes3)
        # team copy without names gap: textarea single line commas works
        ttext2 = page.evaluate("window.__partyPick.teams.text()")
        check("teams final text 8/3", ttext2.startswith("🎲 팀 나누기 결과 (8명 · 3팀)"), ttext2.split("\n")[0])

        # ---------- 7. SOUND TOGGLE ----------
        switch_tab(page, "ladder")
        page.evaluate("window.__partyPick.clearAudio()")
        page.locator("#soundBtn").click()
        page.wait_for_timeout(200)
        check("mute on", page.evaluate("window.__partyPick.state().muted") is True and page.locator("#soundBtn").get_attribute("aria-pressed") == "false" and "꺼짐" in page.locator("#soundBtn").inner_text(), page.locator("#soundBtn").inner_text())
        page.evaluate("window.__partyPick.clearAudio()")
        page.locator('#ladderPresets [data-lad-preset="coffee"]').click()
        page.wait_for_timeout(200)
        switch_tab(page, "ladder")
        page.wait_for_timeout(150)
        check("muted -> no audio events", page.evaluate("window.__partyPick.audio().events.length") == 0, page.evaluate("window.__partyPick.audio().events"))
        # restore prize preset for clean state
        page.locator('#ladderPresets [data-lad-preset="prize"]').click()
        page.locator("#ladderShowAll").click()
        page.wait_for_timeout(200)
        page.locator("#soundBtn").click()
        page.wait_for_timeout(200)
        check("mute off", page.evaluate("window.__partyPick.state().muted") is False and page.locator("#soundBtn").get_attribute("aria-pressed") == "true" and "켜짐" in page.locator("#soundBtn").inner_text(), page.locator("#soundBtn").inner_text())
        check("unmute plays click", "click" in page.evaluate("window.__partyPick.audio().events"))

        # ---------- 8. PERSISTENCE (reload) ----------
        page.locator('[data-theme-btn="sunset"]').click()
        page.wait_for_timeout(150)
        page.locator("#soundBtn").click()  # mute for persistence test
        page.wait_for_timeout(150)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(500)
        st = page.evaluate("window.__partyPick.state()")
        check("persist theme sunset", page.evaluate("document.documentElement.getAttribute('data-theme')") == "sunset" and st["theme"] == "sunset")
        check("persist muted", st["muted"] is True and page.locator("#soundBtn").get_attribute("aria-pressed") == "false")
        check("persist ladder names/results", st["ladder"]["names"] == ["민수", "지영", "도윤", "서연"] and st["ladder"]["results"].count("당첨") == 2, st["ladder"]["names"])
        check("persist ladder traced results", page.locator("#ladderResults").is_visible() and page.locator("#ladderResults .result-row").count() == 4)
        check("persist teams result/text", st["teams"]["teamCount"] == 3 and st["teams"]["result"] is not None and len(st["teams"]["result"]["teams"]) == 3 and page.locator("#teamNames").input_value().startswith("민수"))
        check("persist stall (draw deck kept)", sum(st["draw"]["deck"]) == 2 and st["draw"]["total"] == 6)
        check("localStorage key present", page.evaluate("!!localStorage.getItem('partypick:v1')"))
        # back to day + unmute for final screenshots
        page.locator('[data-theme-btn="day"]').click()
        page.wait_for_timeout(150)
        page.locator("#soundBtn").click()
        page.wait_for_timeout(150)
        check("reload canvas painted", canvas_painted(page, "ladderCanvas") > 800)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        shot(page, "home")

        # ---------- 9. errors ----------
        check("console errors == 0", len(console_errors) == 0, console_errors[:5])
        check("page errors == 0", len(page_errors) == 0, page_errors[:5])
        check("request failures == 0", len(req_fails) == 0, req_fails[:5])

        browser.close()

    if HTTPD is not None:
        HTTPD.shutdown()

    passed = sum(1 for r in results if r["ok"])
    failed = [r for r in results if not r["ok"]]
    print(f"\n===== {LABEL.upper()} SUMMARY: {passed}/{len(results)} PASSED, {len(failed)} FAILED =====")
    for f in failed:
        print("  FAILED:", f["name"], "::", f["extra"])
    out = f"{ROOT}/qa/results-{LABEL}.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"url": URL, "label": LABEL, "passed": passed, "total": len(results), "failed": failed, "results": results}, fh, ensure_ascii=False, indent=2)
    print("results ->", out)
    return 0 if not failed else 1

if __name__ == "__main__":
    sys.exit(main())
