# 홈·프로덕트·소개 영상·404 화면을 로컬 정적 서버로 띄워 PC와 휴대폰 폭에서 점검하고 스크린샷을 남긴다
"""사용법: python tools/check_landing.py [스크린샷 폴더]

점검 항목: 콘솔 오류 0, 가로 스크롤 없음, 깨진 그림 없음, 사이트 안 링크와 #자리 존재, 새 글꼴 적용,
서비스 링크 존재, 홈 소개 영상은 누르기 전에 받지 않음, MP4/WebM 각각 디코드.
"""
import functools
import http.server
import pathlib
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHOTS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".shots"
SERVICES = ["https://inventips.net/", "https://marknser.com/", "https://www.patentwith.com/"]
PAGES = {"home": "", "work": "work/", "intro": "intro/", "404": "404.html"}
failures: list[str] = []


def check(cond: bool, msg: str) -> None:
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def serve() -> str:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = functools.partial(Quiet, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]}/"


def decode_ok(page, src: str) -> bool:
    return page.evaluate(
        """src => new Promise(res => {
            const v = document.createElement('video'); v.muted = true; v.src = src;
            v.onerror = () => res(false);
            v.oncanplay = () => v.play().then(() => setTimeout(() => res(!v.error && v.currentTime > 0), 600)).catch(() => res(false));
            setTimeout(() => res(false), 8000);
        })""",
        src,
    )


def run_view(browser, url: str, name: str, viewport: dict) -> None:
    ctx = browser.new_context(viewport=viewport, reduced_motion="reduce")
    for key, path in PAGES.items():
        page = ctx.new_page()
        errors: list[str] = []
        requests: list[str] = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url))
        page.goto(url + path, wait_until="networkidle")
        tag = f"[{name} {key}]"

        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check(overflow <= 0, f"{tag} 가로 스크롤 없음 (넘침 {overflow}px)")
        check(page.evaluate("document.fonts.ready.then(() => [...document.fonts].some(f => f.status === 'loaded'))"), f"{tag} 글꼴 적용")
        if key != "intro":  # 영상 전용 화면은 길이를 보여 주려고 머리 정보만 먼저 받는다
            videos = [r for r in requests if r.endswith((".mp4", ".webm"))]
            check(not videos, f"{tag} 영상은 누르기 전에 받지 않음 {videos}")
        broken = page.evaluate(
            """async () => {
                const imgs = [...document.images]; imgs.forEach(i => i.loading = 'eager');
                await Promise.all(imgs.map(i => i.decode().catch(() => {})));
                return imgs.filter(i => !i.naturalWidth).map(i => i.src);
            }"""
        )
        check(not broken, f"{tag} 깨진 그림 없음 {broken}")
        dead = page.evaluate(
            """async () => {
                const urls = [...new Set([...document.querySelectorAll('a[href]')].map(a => a.href))].map(h => new URL(h)).filter(u => u.origin === location.origin);
                const docs = {};
                await Promise.all([...new Set(urls.map(u => u.pathname))].map(async p => {
                    const r = await fetch(p);
                    docs[p] = r.ok && new DOMParser().parseFromString(await r.text(), 'text/html');
                }));
                return urls.filter(u => !docs[u.pathname] || (u.hash && !docs[u.pathname].getElementById(u.hash.slice(1)))).map(u => u.href);
            }"""
        )
        check(not dead, f"{tag} 사이트 안 링크 이상 없음 {dead}")
        if key in ("home", "work"):
            hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
            check(all(s in hrefs for s in SERVICES), f"{tag} 서비스 링크 {SERVICES}")
        page.screenshot(path=str(SHOTS / f"{name}-{key}.png"), full_page=True)
        check(not errors, f"{tag} 콘솔 오류 없음 {errors}")
        page.close()
    ctx.close()


def main() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    url = serve()
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome")  # H.264 디코드는 정식 Chrome 이 필요
        except Exception:
            browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url)
        for f in ["media/delightflow-intro-v3.webm", "media/delightflow-intro-v3.mp4"]:
            check(decode_ok(page, url + f), f"{f} 디코드·재생")
        page.close()
        run_view(browser, url, "desktop", {"width": 1440, "height": 900})
        run_view(browser, url, "mobile", {"width": 375, "height": 812})
        browser.close()
    print(f"\n{len(failures)} failure(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
