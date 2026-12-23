"""Screenshots of every page as on a phone (run in CI, where Streamlit can be installed).

    streamlit run app.py --server.headless true &
    python tools/mobile_audit.py http://localhost:8501 shots/
"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
PAGES = ['La tua settimana', 'Matchday', 'Locandina', 'Convocati', 'Full Time', 'Classifica', 'Calendario',
         'Video con transizioni', 'Didascalie', 'Wrapped', 'Figurine e pagelle', 'Squadra e copertine']
TABS = ['Stile', 'Esporta']
HEADS_PAGE = {'Matchday': 'MATCHDAY', 'Full Time': 'FULL TIME', 'Classifica': 'CLASSIFICA'}


def settle(page, seconds=6):
    time.sleep(1)
    for _ in range(int(seconds*2)):
        if page.locator('[data-testid="stStatusWidget"]').count() == 0:
            break
        time.sleep(.5)
    time.sleep(1.5)


TRAFFIC = {'bytes': 0, 'ws': 0, 'http': 0, 'big': []}


def watch_traffic(page):
    """Bytes the phone downloads: websocket frames (Streamlit's page updates) and files (images...)."""
    def on_frame(data):
        TRAFFIC['ws'] += len(data)
        TRAFFIC['bytes'] += len(data)

    page.on('websocket', lambda ws: ws.on('framereceived', on_frame))

    def on_response(response):
        try:
            if response.request.resource_type == 'websocket':
                return
            size = int(response.headers.get('content-length') or 0)
            TRAFFIC['http'] += size
            TRAFFIC['bytes'] += size
            if size > 60000:
                TRAFFIC['big'].append((size, response.url.split('?')[0][-70:], response.status))
        except Exception:
            pass
    page.on('response', on_response)


def state(page):
    """Streamlit's own flag on the app: 'running' while the page is being made."""
    try:
        return page.evaluate("(document.querySelector('[data-test-script-state]')||{getAttribute:()=>''})"
                             ".getAttribute('data-test-script-state')")
    except Exception:
        return ''


def running(page):
    return state(page) in ('running', 'rerunRequested') or \
        page.locator('[data-testid="stStatusWidget"]').count() > 0


def timed_tap(page, target, heading):
    """Seconds from the tap until the app has finished its run and shows the new page."""
    start = time.perf_counter()
    for key in ('bytes', 'ws', 'http'):
        TRAFFIC[key] = 0
    TRAFFIC['big'] = []
    target.click()
    title = page.get_by_role('heading').filter(has_text=heading)
    seen_run = False
    while time.perf_counter()-start < 90:
        time.sleep(.03)
        if running(page):
            seen_run = True
            continue
        if (seen_run or time.perf_counter()-start > 1.0) and title.count() and title.first.is_visible():
            done = time.perf_counter()-start
            time.sleep(.4)                   # still quiet a moment later: really done
            if not running(page):
                return done
    return time.perf_counter()-start


def shot(page, name, tall=True):
    """The whole page: the viewport is made very tall (Streamlit scrolls inside its own container)."""
    page.screenshot(path=str(OUT/f'{name}_schermo.png'))
    if tall:
        height = page.evaluate("""() => {
            const m = document.querySelector('[data-testid="stMain"]') || document.querySelector('section.main');
            return m ? m.scrollHeight : document.body.scrollHeight }""")
        page.set_viewport_size({'width': 390, 'height': min(16000, int(height)+60)})
        time.sleep(2)
        page.screenshot(path=str(OUT/f'{name}.png'))
        page.set_viewport_size({'width': 390, 'height': 664})
        time.sleep(1)
    print('shot', name, flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch()
    phone = p.devices['iPhone 13']
    context = browser.new_context(**phone, locale='it-IT')
    page = context.new_page()
    page.set_default_timeout(20000)
    watch_traffic(page)
    opened = time.perf_counter()
    page.goto(URL)
    page.wait_for_selector('h1', state='attached', timeout=120000)
    page.get_by_role('heading').filter(has_text='LA TUA SETTIMANA').first.wait_for(timeout=120000)
    while running(page):
        time.sleep(.1)
    print(f'TEMPO apertura: {time.perf_counter()-opened:.2f}s, {TRAFFIC["bytes"]/1e6:.2f} MB', flush=True)
    settle(page, 20)
    skip = page.get_by_text('Continua senza archivio')
    if skip.count() and skip.first.is_visible():
        skip.first.click()
        settle(page, 10)
    shot(page, '00_apertura')
    # 3.23: the bottom bar, as a phone user taps it; 3.24: how long each tap takes (twice: first and again)
    bar = page.locator('.st-key-bottom_nav')
    print('barra in basso visibile:', bar.count() and bar.first.is_visible(), flush=True)
    HEADS = {'Matchday': 'MATCHDAY', 'Convocati': 'CONVOCATI', 'Full Time': 'FULL TIME', 'Altro': 'ALTRO',
             'Home': 'LA TUA SETTIMANA'}
    times = {}
    for round_ in (1, 2):
        for label in ('Matchday', 'Convocati', 'Full Time', 'Altro', 'Home'):
            try:
                seconds = timed_tap(page, bar.get_by_role('button').filter(has_text=label).first, HEADS[label])
                times.setdefault(label, []).append(seconds)
                print(f'TEMPO giro {round_} {label}: {seconds:.2f}s, {TRAFFIC["bytes"]/1e6:.2f} MB '
                      f'(pagina {TRAFFIC["ws"]/1e6:.2f} MB, file {TRAFFIC["http"]/1e6:.2f} MB)', flush=True)
                for size, url, status in TRAFFIC['big']:
                    print(f'    file {size/1e6:.2f} MB {status} {url}', flush=True)
                if round_ == 1:
                    settle(page, 5)
                    shot(page, f'barra_{label.replace(" ", "_")}', tall=label in ('Home', 'Altro'))
            except Exception as exc:
                print('barra', label, 'non riuscita:', exc, flush=True)
    # 3.24: a part of the week on the phone
    try:
        pill = page.locator('[data-testid="stButtonGroup"] button').filter(has_text='Kit partita')
        if pill.count():
            seconds = timed_tap(page, pill.first, 'LA TUA SETTIMANA')
            print(f'TEMPO Home > Kit: {seconds:.2f}s, {TRAFFIC["bytes"]/1e6:.2f} MB', flush=True)
            settle(page, 5)
            shot(page, 'barra_Home_kit')
    except Exception as exc:
        print('Home > Kit non riuscita:', exc, flush=True)
    for label, values in times.items():
        print(f'TEMPI {label}: ' + ' / '.join(f'{v:.2f}s' for v in values), flush=True)
    for i, name in enumerate(PAGES):
        try:
            opener = page.locator('[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"] button')
            if opener.count():
                opener.first.click()
                time.sleep(1)
            if i == 0:
                shot(page, '01_menu_aperto', tall=False)
            page.locator('[data-testid="stSidebar"]').get_by_text(name, exact=False).first.click()
            settle(page, 25)
            closer = page.locator('[data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebar"] button[kind="headerNoPadding"]')
            if closer.count() and closer.first.is_visible():
                closer.first.click()
                time.sleep(1)
            shot(page, f'{i+2:02d}_{name.replace(" ", "_")}')
            if name in ('Matchday', 'Full Time', 'Classifica'):
                for tab in TABS:
                    tabs = page.get_by_role('tab').filter(has_text=tab)
                    if not tabs.count():          # 3.24: sections are a segmented control
                        tabs = page.locator('[data-testid="stButtonGroup"] button').filter(has_text=tab)
                    if tabs.count():
                        seconds = timed_tap(page, tabs.first, HEADS_PAGE.get(name, name.upper()))
                        print(f'TEMPO {name} > {tab}: {seconds:.2f}s, {TRAFFIC["bytes"]/1e6:.2f} MB', flush=True)
                        settle(page, 5)
                        shot(page, f'{i+2:02d}_{name.replace(" ", "_")}_{tab}')
                        if tab == 'Stile':   # scrolled: the phone preview must still be at the top
                            page.evaluate("""() => { const m = document.querySelector('[data-testid="stMain"]');
                                if (m) m.scrollTop = 1400; else window.scrollTo(0, 1400) }""")
                            time.sleep(1.5)
                            page.screenshot(path=str(OUT/f'{i+2:02d}_{name.replace(" ", "_")}_scorrendo.png'))
                            page.evaluate("""() => { const m = document.querySelector('[data-testid="stMain"]');
                                if (m) m.scrollTop = 0; else window.scrollTo(0, 0) }""")
        except Exception as exc:     # keep going: a broken page is itself a finding
            print('ERRORE', name, exc, flush=True)
            shot(page, f'{i+2:02d}_{name.replace(" ", "_")}_errore')
    # 3.23: one look at a computer too (the bottom bar must not show there, the side menu must)
    try:
        desk = browser.new_context(viewport={'width': 1280, 'height': 900}, locale='it-IT').new_page()
        desk.goto(URL)
        desk.wait_for_selector('h1', state='attached', timeout=120000)
        settle(desk, 20)
        skip = desk.get_by_text('Continua senza archivio')
        if skip.count() and skip.first.is_visible():
            skip.first.click()
            settle(desk, 10)
        desk.screenshot(path=str(OUT/'computer_home.png'))
        print('shot computer_home', flush=True)
    except Exception as exc:
        print('computer non riuscito:', exc, flush=True)
    browser.close()
