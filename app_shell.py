"""3.23: the app as an app on the phone (style "sportiva + neon" from the mockup).

- style():       fonts, cards, big buttons; on a phone the bottom bar and room for it.
- bottom_nav():  Home, Matchday, Convocati, Full Time, Altro, always at the bottom of a phone screen.
- show_more():   the "Altro" screen: every other section as a tile.
- home_hero():   on top of "La tua settimana": the next match card, this week's four graphics, our place.

The pure pieces (match card, countdown, sparkline) are plain functions on dicts, tested without Streamlit.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import io

ACCENT = '#F268A8'
CYAN, YELLOW, GREEN, RED = '#79DCF7', '#FFC963', '#5BE6A4', '#FF6B78'
# 4.0: in the order the pages are really used (Matchday, Convocati and Full Time are most of the work).
NAV = (('Settimana', 'Home', ':material/home:'), ('Matchday Screen', 'Matchday', ':material/campaign:'),
       ('Convocati', 'Convocati', ':material/groups:'), ('Full Time', 'Full Time', ':material/timer:'))
TILES = (('Matchday Screen', 'Matchday', ':material/campaign:'), ('Locandina', 'Locandina', ':material/swords:'),
         ('Convocati', 'Convocati', ':material/groups:'), ('Full Time', 'Full Time', ':material/timer:'),
         ('Classifica', 'Classifica', ':material/trophy:'), ('Calendario', 'Calendario', ':material/calendar_month:'))
MORE = (('Locandina', 'Locandina', ':material/swords:'), ('Classifica', 'Classifica', ':material/trophy:'),
        ('Sequenza video', 'Video', ':material/movie:'), ('Risultati', 'Risultati', ':material/scoreboard:'),
        ('Calendario', 'Calendario', ':material/calendar_month:'), ('Didascalie', 'Didascalie', ':material/edit_note:'),
        ('Wrapped', 'Wrapped', ':material/redeem:'), ('Figurine', 'Figurine', ':material/style:'),
        ('Instagram', 'Squadra', ':material/photo_camera:'))
WEEKDAYS = ('Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab', 'Dom')
MONTHS = ('gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre',
          'ottobre', 'novembre', 'dicembre')


# --- Pure pieces ---------------------------------------------------------------------------------------

def parse_date(text):
    try:
        return dt.datetime.strptime(str(text or '').strip(), '%d/%m/%Y').date()
    except ValueError:
        return None


def when_label(match, today):
    """'Ven 4 dicembre · 20:30' and 'tra 10 giorni' / 'domani' / 'oggi' / 'giocata 2 giorni fa'."""
    date = parse_date(match.get('date'))
    if not date:
        return 'Data da decidere', ''
    clock = match.get('kickoff') if ':' in str(match.get('kickoff', '')) and match.get('kickoff') != 'HH:MM' else ''
    day = f'{WEEKDAYS[date.weekday()]} {date.day} {MONTHS[date.month-1]}' + (f' · {clock}' if clock else '')
    days = (date-today).days
    if days > 1:
        left = f'tra {days} giorni'
    elif days == 1:
        left = 'domani'
    elif days == 0:
        left = 'oggi'
    elif days == -1:
        left = 'giocata ieri'
    else:
        left = f'giocata {-days} giorni fa'
    return day, left


def initials(name):
    words = [w for w in str(name or '').upper().replace('.', ' ').split() if w not in ('AS', 'FC', 'GSO', 'ASD', 'US')]
    word = (words or [str(name or '?').upper()])[0]
    return word[:3]


def sparkline(history, width=150, height=44, accent=ACCENT):
    """Inline SVG of our place round by round (1st at the top), '' with fewer than two rounds."""
    if not history or len(history) < 2:
        return ''
    teams = max(13, max(int(h['pos']) for h in history))
    n = len(history)
    xs = [6+(width-12)*i/(n-1) for i in range(n)]
    ys = [6+(height-12)*(int(h['pos'])-1)/(teams-1) for h in history]
    points = ' '.join(f'{x:.0f},{y:.0f}' for x, y in zip(xs, ys))
    best = min(range(n), key=lambda i: history[i]['pos'])
    places = ', '.join(str(h['pos']) for h in history)
    return (f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" '
            f'aria-label="Andamento in classifica: {places}"><polyline points="{points}" fill="none" stroke="{accent}" '
            f'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{xs[best]:.0f}" cy="{ys[best]:.0f}" r="3" fill="{CYAN}"/>'
            f'<circle cx="{xs[-1]:.0f}" cy="{ys[-1]:.0f}" r="4" fill="{YELLOW}"/></svg>')


def _badge(name, logo, ours):
    if logo:
        src = 'data:image/png;base64,'+base64.b64encode(logo).decode()
        inner = f'<img src="{src}" alt="" style="width:60px;height:60px;object-fit:contain">'
    else:
        inner = html.escape(initials(name))
    border = ACCENT if ours else '#6b3a5c'
    glow = 'box-shadow:0 0 16px rgba(242,104,168,.35);' if ours else ''
    return (f'<div class="fs-badge" style="border-color:{border};{glow}">{inner}</div>'
            f'<span class="fs-team">{html.escape(str(name).title())}</span>')


def form_html(form, opponent):
    if not form:
        return ''
    colors = {'V': (GREEN, '#10261b'), 'N': (YELLOW, '#2a1d05'), 'P': (RED, '#2a0c10')}
    squares = ''.join(f'<span class="fs-sq" style="background:{colors[r][0]};color:{colors[r][1]}">{r}</span>'
                      for r in form.get('last') or [])
    place = f'<span class="fs-pos">{form["pos"]}° posto</span>' if form.get('pos') else ''
    first = f'<span class="fs-muted">andata {html.escape(form["first_leg"])}</span>' if form.get('first_leg') else ''
    return (f'<div class="fs-form"><span class="fs-muted">{html.escape(str(opponent).title())}</span>{squares}'
            f'{first}{place}</div>')


def _tint(color, alpha):
    return 'rgba(%d,%d,%d,%s)' % (*color, alpha)


def match_card(match, today, home_logo=None, away_logo=None, form=None, sky='', theirs_color=None):
    """The 'prossima partita' card as HTML (names escaped). home/away follow our side."""
    ours, theirs = match.get('our_name', 'FLAMINGOS'), match.get('opponent', 'AVVERSARI')
    home_side = match.get('our_side', 'Casa') == 'Casa'
    left = _badge(ours if home_side else theirs, home_logo, home_side)
    right = _badge(theirs if home_side else ours, away_logo, not home_side)
    day, left_days = when_label(match, today)
    meeting = match.get('meeting_time')
    meeting = f' <span class="fs-muted">(ritrovo {html.escape(meeting)})</span>' if meeting and meeting != 'HH:MM' else ''
    played = left_days.startswith('giocata')
    title = 'ULTIMA PARTITA' if played else 'PROSSIMA PARTITA'
    venue = html.escape(str(match.get('venue') or '').title())
    pink, other = _tint((242, 60, 150), .42), _tint(theirs_color or (92, 84, 140), .5)     # 4.0: each side in its colour
    sides = (pink, other) if home_side else (other, pink)
    look = (f'background:radial-gradient(120% 90% at 0% 22%,{sides[0]} 0%,transparent 62%),'
            f'radial-gradient(120% 90% at 100% 22%,{sides[1]} 0%,transparent 62%),#1a1220')
    return f'''<section class="fs-card" style="{look}">
<div class="fs-row"><span class="fs-kicker">{title}</span><span class="fs-chip">GIORNATA {int(match.get('round') or 0)}</span></div>
<div class="fs-teams"><div class="fs-side">{left}</div>
<div class="fs-vs"><span>VS</span><small>{'In casa' if home_side else 'Fuori casa'}</small>{f'<em>{html.escape(left_days.replace("giocata ", ""))}</em>' if left_days else ''}</div>
<div class="fs-side">{right}</div></div>
<div class="fs-info"><div class="fs-day">{html.escape(day)}{meeting}</div><div class="fs-muted">{venue}</div>{f'<div class="fs-muted">{html.escape(sky)}</div>' if sky and not played else ''}
</div>
{form_html(form, theirs)}
</section>'''


def tile_status(template, todo, match, today):
    """('PRONTA' | 'DA FARE' | 'DOPO LA PARTITA', color) for a tile of this week's graphics."""
    date = parse_date(match.get('date'))
    if template == 'Full Time' and (not date or date > today):
        return 'DOPO LA PARTITA', '#9c8aa6'
    return ('DA FARE', YELLOW) if todo else ('PRONTA', GREEN)


CSS = '''<style class="fs-css">
@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Silkscreen:wght@400;700&display=swap");
.stApp,.stApp p,.stApp li,.stApp label,.stApp input,.stApp textarea,.stApp button{font-family:Inter,system-ui,sans-serif}
.stApp h1,.stApp h2,.stApp h3{font-family:Silkscreen,monospace!important;letter-spacing:.03em;font-weight:700!important}
.stButton button,.stDownloadButton button,.stLinkButton a{border-radius:14px!important;min-height:44px;font-weight:650}
[data-testid="stVerticalBlockBorderWrapper"]{background:#19131f}
.fs-card{border-radius:22px;padding:18px;background:#1a1220;border:1px solid #4a2c46;box-shadow:0 0 0 1px rgba(242,104,168,.12),0 12px 32px rgba(0,0,0,.35);display:flex;flex-direction:column;gap:14px;margin-bottom:6px}
.fs-row{display:flex;justify-content:space-between;align-items:center}
.fs-kicker{font:700 11px Inter,sans-serif;letter-spacing:.12em;color:#79DCF7}
.fs-chip{font:700 11px Inter,sans-serif;color:#bca9c5;padding:4px 8px;border-radius:8px;background:#241a2c}
.fs-teams{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));align-items:center;gap:6px}
.fs-side{display:flex;flex-direction:column;align-items:center;gap:8px;min-width:0}
.fs-badge{width:76px;height:76px;border-radius:22px;background:rgba(16,13,22,.62);border:1.5px solid;display:flex;align-items:center;justify-content:center;font:800 17px Inter,sans-serif;color:#F268A8}
.fs-team{font:700 13.5px Inter,sans-serif;text-align:center;line-height:1.2}
.fs-vs{display:flex;flex-direction:column;align-items:center;gap:2px}
.fs-vs span{font-family:Silkscreen,monospace;font-size:22px;color:#FFC963}
.fs-vs small{font:600 12px Inter,sans-serif;color:#e4d6ea}
.fs-vs em{font:700 11.5px Inter,sans-serif;color:#1a1220;background:#FFC963;border-radius:20px;padding:4px 10px;margin-top:4px;white-space:nowrap}
.fs-day{font-size:15.5px;font-weight:700}
.fs-info{display:flex;flex-direction:column;gap:6px;padding-top:12px;border-top:1px solid #33243a;font:600 14px Inter,sans-serif}
.fs-muted{color:#bca9c5;font-weight:500;font-size:13px}
.fs-left{color:#FFC963;font-size:13px}
.fs-form{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.fs-sq{width:20px;height:20px;border-radius:5px;font:800 11px Inter,sans-serif;display:inline-flex;align-items:center;justify-content:center}
.fs-pos{margin-left:auto;font:700 12px Inter,sans-serif;color:#FFC963}
.fs-place{border-radius:18px;padding:14px 16px;background:#19131f;border:1px solid #3c2d44;display:flex;align-items:center;gap:14px;margin:4px 0}
.fs-place b{font-family:Silkscreen,monospace;font-size:26px;color:#FFC963;font-weight:400}
.fs-place svg{margin-left:auto}
.fs-dot{display:inline-block;width:8px;height:8px;border-radius:4px;margin-right:8px}
.fs-title{display:flex;justify-content:space-between;align-items:baseline;margin:10px 0 2px;font:750 17px Inter,sans-serif}
.fs-title span{font:600 13px Inter,sans-serif;color:#bca9c5}
/* 4.0: the week's real graphics; the button lies over the whole poster */
.st-key-posters [data-testid="stHorizontalBlock"]{gap:12px!important}
[class*="st-key-poster_"]{position:relative;gap:0!important}
[class*="st-key-poster_"] [data-testid="stImage"] img{width:100%!important;border-radius:14px;display:block;box-shadow:0 8px 24px rgba(0,0,0,.45);transition:transform .15s}
[class*="st-key-poster_"]:hover [data-testid="stImage"] img{transform:translateY(-3px)}
[class*="st-key-poster_"] .stButton,[class*="st-key-poster_"] [data-testid="stElementContainer"]:has(.stButton){position:absolute!important;inset:0;width:100%!important;height:100%!important;z-index:3;margin:0!important}
[class*="st-key-poster_"] .stButton button{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:pointer}
[class*="st-key-poster_"]:has(.stButton button:focus-visible){outline:3px solid #79DCF7;outline-offset:3px;border-radius:14px}
.fs-cap{display:flex;justify-content:space-between;align-items:center;gap:6px;padding:8px 2px 10px;font:700 13.5px Inter,sans-serif}
.fs-cap small{font:650 11.5px Inter,sans-serif;white-space:nowrap}
.fs-wait{aspect-ratio:4/5;border-radius:14px;background:linear-gradient(110deg,#19131f 30%,#2a1f33 50%,#19131f 70%);background-size:220% 100%;animation:fs-wait 1.2s linear infinite}
@keyframes fs-wait{to{background-position:-220% 0}}
@media (prefers-reduced-motion:reduce){.fs-wait{animation:none}}
.st-key-more_tiles .stButton button{min-height:88px;background:#19131f;border:1px solid #3c2d44}
.st-key-bottom_nav{display:none}
[data-testid="stElementContainer"]:has(style.fs-css){display:none}
@media (max-width:640px){
 .st-key-mobile_nav{display:none!important}
 .block-container{padding-bottom:110px!important}
 .st-key-bottom_nav{display:block;position:fixed;left:0;right:0;bottom:0;z-index:1000;background:#160f1c;border-top:1px solid #2e2236;padding:6px 6px calc(10px + env(safe-area-inset-bottom))}
 .st-key-bottom_nav [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:2px!important}
 .st-key-bottom_nav [data-testid="stColumn"]{min-width:0!important;width:20%!important;flex:1 1 0!important}
 .st-key-bottom_nav .stButton button{min-height:56px!important;width:100%;padding:4px 0!important;border:0!important;background:transparent!important;color:#9c8aa6!important;box-shadow:none!important}
 .st-key-bottom_nav .stButton button,.st-key-bottom_nav .stButton button *:has(> [data-testid="stIconMaterial"]),
 .st-key-more_tiles .stButton button,.st-key-more_tiles .stButton button *:has(> [data-testid="stIconMaterial"]){display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;gap:3px!important}
 .st-key-bottom_nav .stButton button p{font-size:11px!important;font-weight:650;white-space:nowrap!important;overflow:visible!important;text-overflow:clip!important;line-height:1.25!important;text-align:center;margin:0!important}
 .st-key-bottom_nav .stButton button p span,.st-key-more_tiles .stButton button p span{font-size:24px!important;line-height:1!important}
 .st-key-bottom_nav .stButton button [data-testid="stMarkdownContainer"],
 .st-key-more_tiles .stButton button [data-testid="stMarkdownContainer"]{overflow:visible!important;width:auto!important;max-width:none!important}
 .st-key-bottom_nav .stButton button span[data-testid="stIconMaterial"]{font-size:24px!important;margin:0!important}
 .st-key-more_tiles .stButton button p{font-size:12px!important;white-space:nowrap!important;overflow:visible!important;text-overflow:clip!important;text-align:center;line-height:1.4!important}
 .st-key-more_tiles .stButton button span[data-testid="stIconMaterial"]{font-size:26px!important;color:#F268A8;margin:0!important}
 .st-key-app_head{display:none!important}
 .stApp h3{font-size:1.15rem!important;line-height:1.6!important}
 .st-key-posters [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important}
 .st-key-posters [data-testid="stColumn"]{min-width:0!important;width:50%!important;flex:1 1 0!important}
 /* 4.0: the page name sits in the top bar, like an app */
 [data-testid="stHeader"]{height:3rem!important;min-height:3rem!important;background:#160f1c!important;border-bottom:1px solid #2e2236}
 .block-container{padding-top:0!important}
 .st-key-page_head{position:fixed!important;top:0;left:3.4rem;right:3.4rem;width:auto!important;height:3rem;z-index:999991;pointer-events:none;overflow:hidden}
 .st-key-page_head *{margin:0!important;padding:0!important;gap:0!important}
 .st-key-page_head .stButton,.st-key-page_head [data-testid="stCaptionContainer"],.st-key-page_head [data-testid="stHeaderActionElements"]{display:none!important}
 .st-key-page_head h3{font-size:1rem!important;line-height:3rem!important;padding:0!important;margin:0!important;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 /* 4.0: the preview is as wide as the phone; where the browser can, it shrinks while the controls scroll under it */
 div:has(> .st-key-mobile_preview){top:3rem!important;pointer-events:none;background:transparent!important}
 .st-key-mobile_preview{padding:0!important;border:0!important;background:#100d16}
 .st-key-mobile_preview [data-testid="stFullScreenFrame"]{display:flex!important;justify-content:center}
 .st-key-mobile_preview img{max-height:36svh!important;height:36svh;border-radius:0!important}
 @supports (animation-timeline:--fs-main){
  [data-testid="stMain"]{scroll-timeline:--fs-main block}
  .st-key-mobile_preview img{max-height:60svh!important;height:60svh;transform-origin:top center;animation:fs-shrink linear both;animation-timeline:--fs-main;animation-range:0px 33svh}
  .st-key-mobile_preview{animation:fs-clip linear both;animation-timeline:--fs-main;animation-range:0px 33svh}
  @keyframes fs-shrink{to{transform:scale(.45)}}
  @keyframes fs-clip{from{clip-path:inset(0)}to{clip-path:inset(0 0 33svh 0)}}
 }
 .st-key-more_tiles [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important}
 .st-key-more_tiles [data-testid="stColumn"]{min-width:0!important;width:33%!important;flex:1 1 0!important}
}
</style>'''


# --- Streamlit -----------------------------------------------------------------------------------------

def _jpeg_preview(data, width):
    from PIL import Image
    image = Image.open(io.BytesIO(data))
    if image.mode in ('RGBA', 'LA', 'P'):
        image = image.convert('RGBA')
        flat = Image.new('RGB', image.size, (16, 13, 22))
        flat.paste(image, mask=image.split()[-1])
        image = flat
    else:
        image = image.convert('RGB')
    if image.width > width:
        image = image.resize((width, round(image.height*width/image.width)), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    image.save(out, 'JPEG', quality=84, optimize=True)
    return out.getvalue()


_PREVIEWS = {}


def preview(data, width=720):
    """3.24: what the page shows of a finished PNG: a light JPEG (the full file stays for download and share).
    The browser downloads shown images again at every run, so 1-2 MB PNGs made every tap slow."""
    if not data:
        return data
    import hashlib
    key = (hashlib.sha1(data).hexdigest(), width)
    if key not in _PREVIEWS:
        if len(_PREVIEWS) > 48:
            _PREVIEWS.clear()
        try:
            _PREVIEWS[key] = _jpeg_preview(data, width)
        except Exception:
            return data
    return _PREVIEWS[key]


def is_phone():
    """3.24: the browser says it is a phone (then the heavy drag editor is left out, the small preview stays)."""
    import streamlit as st
    try:
        agent = str(st.context.headers.get('User-Agent') or '')
    except Exception:
        return False
    return any(word in agent for word in ('iPhone', 'iPod', 'Android', 'Mobile'))


def style():
    import streamlit as st
    st.markdown(CSS, unsafe_allow_html=True)


def _goto(template):
    import streamlit as st
    st.session_state['studio_template'] = template
    st.session_state['phone_more'] = False


def _more():
    import streamlit as st
    st.session_state['phone_more'] = True


def bottom_nav(template):
    """The phone's bottom bar (hidden on a computer by the CSS)."""
    import streamlit as st
    current = 'Altro' if st.session_state.get('phone_more') else template
    with st.container(key='bottom_nav'):
        columns = st.columns(5, gap='small')
        for column, (target, label, icon) in zip(columns, NAV):
            column.button(f'{icon}  \n{label}', key=f'nav_{label}', on_click=_goto, args=(target,), width='stretch')
        columns[4].button(':material/more_horiz:  \nAltro', key='nav_Altro', on_click=_more, width='stretch')
    label = 'Altro' if current == 'Altro' else next((l for t, l, _ in NAV if t == current), '')
    if label:
        key = 'nav_'+label.replace(' ', '_')
        st.markdown(f'<style class="fs-css">@media (max-width:640px){{.st-key-bottom_nav .st-key-{key} .stButton button,'
                    f'.st-key-bottom_nav .st-key-{key} button{{color:{ACCENT}!important}}}}</style>',
                    unsafe_allow_html=True)


def show_more():
    """The 'Altro' screen of the phone: every other section, then the shared work box."""
    import streamlit as st
    page_title('ALTRO')
    st.caption('Tutto il resto dello studio.')
    with st.container(key='more_tiles'):
        for start in range(0, len(MORE), 3):
            columns = st.columns(3)
            for column, (target, label, icon) in zip(columns, MORE[start:start+3]):
                column.button(f'{icon}  \n{label}', key=f'more_{target}', on_click=_goto, args=(target,), width='stretch')
    import shared_ui                     # the full box (name, note, versions) stays in the side menu
    meta = shared_ui._meta()
    with st.container(border=True):
        st.markdown('**☁️ Lavoro condiviso**')
        if meta.get('status') == 'on':
            saved = meta.get('saved_at') or (meta.get('loaded') or {}).get('saved_at')
            st.caption((f'Salvato per tutti ({shared_ui.when(saved)}). ' if saved else '')
                       + 'Nome, nota per gli amici e versioni sono nel menu laterale (☰ in alto a sinistra).')
            st.button("↻ Prendi l'ultimo lavoro degli amici", key='more_reload', on_click=shared_ui.reload,
                      width='stretch')
        else:
            st.caption('Non attivo: si salva solo in questo browser.')


def _logos(root, library):
    """Small PNG logos for the match card: (home, away) as on the Matchday."""
    from PIL import Image
    from sequence_ui import current_config, resolve_assets
    try:
        _, home, away, _ = resolve_assets(root, 'Matchday Screen', current_config('Matchday Screen'), library['assets'])
    except Exception:
        return None, None
    out = []
    for data in (home, away):
        if not data:
            out.append(None)
            continue
        try:
            image = Image.open(io.BytesIO(data)).convert('RGBA')
            image.thumbnail((400, 400))
            if min(image.getpixel((0, 0))[:3]) > 235:        # a JPG crest on white: the white goes
                import numpy as np
                pixels = np.array(image)
                pixels[pixels[..., :3].min(axis=2) > 235, 3] = 0
                image = Image.fromarray(pixels, 'RGBA')
            box = image.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()   # no empty margin around it
            image = image.crop(box) if box else image
            image.thumbnail((132, 132))
            buffer = io.BytesIO()
            image.save(buffer, 'PNG')
            out.append(buffer.getvalue())
        except Exception:
            out.append(None)
    return out[0], out[1]


def page_title(text, caption=None):
    """The page's name: a heading on the computer, the top bar on a phone."""
    import streamlit as st
    with st.container(key='page_head'):
        st.subheader(text)
        if caption:
            st.caption(caption)


_POSTERS = {}          # signature -> JPEG, shared by everybody on this server


def poster(root, template, library):
    """The real graphic of this week as a small JPEG (made once for each content)."""
    if template == 'Locandina':
        import poster_ui
        config = poster_ui.week_config('Post 4:5')
        return poster_ui.jpeg(config, poster_ui.crest_bytes(library) if config['boss'] == 'stemma' else None, 420)
    from week_ui import thumbnail_signature, thumbnail
    signature = thumbnail_signature(root, template, library)
    if signature not in _POSTERS:
        if len(_POSTERS) > 60:
            _POSTERS.clear()
        out = io.BytesIO()
        thumbnail(root, template, library, (420, 525)).convert('RGB').save(out, 'JPEG', quality=78, optimize=True)
        _POSTERS[signature] = out.getvalue()
    return _POSTERS[signature]


def _posters(root, library, match, today):
    """4.0: this week's graphics as they really look; a tap opens the editor. Returns the function that draws
    them: the page calls it at the end, so everything else is already on the screen."""
    import streamlit as st
    from sequence_ui import current_config
    from week_ui import data_status
    source = lambda t: 'Matchday Screen' if t == 'Locandina' else t          # the poster only needs the match
    statuses = [(t, l, tile_status(t, data_status(source(t), current_config(source(t))), match, today)) for t, l, _ in TILES]
    done = sum(1 for *_, (s, _) in statuses if s == 'PRONTA')
    st.markdown(f'<div class="fs-title">Le grafiche della settimana<span>{done} di {len(statuses)} pronte</span></div>',
                unsafe_allow_html=True)
    slots, per_row = [], 2 if is_phone() else len(statuses)
    with st.container(key='posters'):
        for start in range(0, len(statuses), per_row):
            columns = st.columns(per_row)
            for column, (target, label, (status, color)) in zip(columns, statuses[start:start+per_row]):
                with column, st.container(key='poster_'+target.replace(' ', '_')):
                    slot = st.empty()
                    slot.markdown('<div class="fs-wait"></div>', unsafe_allow_html=True)
                    st.markdown(f'<div class="fs-cap">{label}<small style="color:{color}">{status.capitalize()}</small></div>',
                                unsafe_allow_html=True)
                    st.button(f'Apri {label}', key=f'tile_{target}', on_click=_goto, args=(target,))
                slots.append((slot, target))

    def fill():
        for slot, target in slots:
            try:
                slot.image(poster(root, target, library), width='stretch')
            except Exception as exc:                       # a broken picture must not hide the page
                import robust
                if robust.is_control(exc):
                    raise
                slot.caption('Anteprima non disponibile.')
    return fill


def home_hero(root, library):
    """Top of 'La tua settimana': next match, this week's graphics, our place in the table.
    Returns the function that draws the graphics (called at the end of the page)."""
    import streamlit as st
    import opponent_form
    from sequence_ui import current_config
    from studio_state import sanitize_match
    from week_ui import _now, _when
    today = _now().date()
    match = sanitize_match(st.session_state.get('shared_match'))
    logos = st.session_state.get('_home_logos')
    sig = (match.get('our_logo_id'), match.get('opponent_logo_id'), match.get('our_side'))
    if not logos or logos[0] != sig:
        logos = (sig, *_logos(root, library))
        st.session_state['_home_logos'] = logos
    matchday = current_config('Matchday Screen')
    form = opponent_form.decode(matchday.get('opponent_form'))
    sky = matchday.get('weather_note', '') if matchday.get('weather') else ''      # 3.25: the forecast, when there is one
    import team_colors
    pair = team_colors.pair(team_colors.colors_for(matchday))
    theirs = pair[2] if pair else None
    if not theirs or max(theirs)-min(theirs) < 40:                 # black, white or unknown: the colour of their poster
        import poster_renderer as pr
        boss = pr.catalog()['bosses'].get(pr.boss_for(match['opponent']))
        theirs = tuple(boss['dark']) if boss else theirs
    st.markdown(match_card(match, today, logos[1], logos[2], form, sky, theirs), unsafe_allow_html=True)

    fill = _posters(root, library, match, today)
    history = st.session_state.get('season_positions') or []
    if history:
        last = history[-1]
        st.markdown(f'<div class="fs-place"><div><b>{int(last["pos"])}°</b><br><span class="fs-muted">'
                    f'{int(last.get("pt") or 0)} punti · giornata {int(last["round"])}</span></div>'
                    f'{sparkline(history)}</div>', unsafe_allow_html=True)
    sync = st.session_state.get('csi_sync') or {}
    if sync.get('ok_at'):
        dot, text = GREEN, f"Dati CSI aggiornati {_when(sync['ok_at'])}"
    elif sync.get('error'):
        dot, text = RED, 'Sito CSI non raggiunto: riprova da ① qui sotto'
    else:
        dot, text = '#9c8aa6', 'I dati del CSI arrivano da soli quando apri l\'app'
    st.markdown(f'<div class="fs-muted"><span class="fs-dot" style="background:{dot}"></span>{html.escape(text)}</div>',
                unsafe_allow_html=True)
    return fill

