"""Flamingos Studio 2.0 - CRT graphics, standings, TV mockup, themes, pixel avatars and department slides."""
from pathlib import Path
import streamlit as st
import perf
perf.start()                             # 3.24: timings in the log only with FLAMINGOS_PERF

st.set_page_config(page_title='Flamingos Studio',page_icon='F',layout='wide')
st.markdown('''<style>
.stApp{background:#100d16;color:#f4edf5}
[data-testid="stSidebar"]{background:#19131f}
h1{letter-spacing:.035em;font-weight:800!important}
h2,h3{color:#f2dce8!important}
.stButton button[kind="primary"],.stDownloadButton button[kind="primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"]{background:#e95396;border:0;color:#110d14}
[data-testid="stCaptionContainer"]{color:#bca9c5}
[data-testid="stExpander"]{border-color:#3c2d44}
.block-container{padding-top:2.2rem}
[data-testid="stVerticalBlockBorderWrapper"]{border-color:#3c2d44!important;border-radius:14px}
button[data-baseweb="tab"] p{font-size:1rem;font-weight:650}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:5px 0}
[data-testid="stSidebar"] [role="radiogroup"] label p{font-size:1rem}
h4{margin-bottom:.2rem!important}
@media (max-width:640px){.block-container{padding-left:.8rem;padding-right:.8rem}h1{font-size:1.6rem!important}}
/* --- 3.6 phone layout ------------------------------------------------------------- */
.st-key-mobile_nav,.st-key-mobile_preview{display:none}
@media (max-width:640px){
 .block-container{padding-top:1rem!important}
 .st-key-app_head h1{font-size:1.15rem!important;margin:0!important;padding:.2rem 0!important}
 .st-key-app_head [data-testid="stCaptionContainer"]{display:none}
 .st-key-mobile_nav{display:block}
 .st-key-mobile_nav label{display:none}
 .st-key-page_head [data-testid="stCaptionContainer"]{display:none}
 .st-key-page_head h3{font-size:1.25rem!important;padding:.1rem 0!important}
 .st-key-mobile_preview{display:block;background:#100d16;padding:.35rem 0 .45rem;border-bottom:1px solid #3c2d44}
 /* sticky goes on the wrapper Streamlit puts around the container (the container alone has nowhere to slide) */
 div:has(> .st-key-mobile_preview){position:sticky!important;top:3.6rem;z-index:50;background:#100d16}
 .st-key-mobile_preview img{max-height:34vh;width:100%!important;object-fit:contain;display:block;border-radius:8px}
 .st-key-mobile_preview [data-testid="stCaptionContainer"]{text-align:center;margin-top:.15rem}
 .stButton button,.stDownloadButton button{min-height:44px}
 [data-testid="stSidebar"] [role="radiogroup"] label{padding:9px 0}
 .st-key-week_grid img{max-height:230px;object-fit:contain}
 button[data-baseweb="tab"]{padding-left:.4rem!important;padding-right:.4rem!important}
}
</style>''',unsafe_allow_html=True)
perf.mark('avvio')
import app_shell
app_shell.style()                        # 3.23: app style (fonts, cards, bottom bar on the phone)
with st.container(key='app_head'):
    st.title('FLAMINGOS STUDIO')
    st.caption('4.0 / la Home con le grafiche vere, stile dalle miniature, locandine della sfida')

from library import show_library
from studio_ui import show_studio
from sequence_ui import show_sequence, apply_match_everywhere
from week_ui import show_week, restore_week, auto_update
from classifica_data import QUERY_KEY

PAGES = {                                # 4.0: in the order they are really used
    'Settimana':':material/home:  La tua settimana',
    'Matchday Screen':':material/campaign:  Matchday',
    'Locandina':':material/swords:  Locandina della sfida',
    'Convocati':':material/groups:  Convocati',
    'Full Time':':material/timer:  Full Time',
    'Classifica':':material/trophy:  Classifica',
    'Sequenza video':':material/movie:  Video con transizioni',
    'Risultati':':material/scoreboard:  Risultati della giornata',
    'Calendario':':material/calendar_month:  Calendario del mese',
    'Didascalie':':material/edit_note:  Didascalie',
    'Wrapped':':material/redeem:  Flamingos Wrapped',
    'Figurine':':material/style:  Figurine e pagelle',
    'Instagram':':material/photo_camera:  Squadra e copertine',
}

# 3.14: the last work saved by anyone (private repo in the secrets), before the menu.
import shared_ui
perf.mark('import')
shared_ui.start()
shared_ui.pull_merged()                  # 3.22: a friend's work joined with ours while saving

# 3.20: the old "Invia a Flamingos" bookmark is not needed any more; its data in the address is just dropped.
if st.query_params.get(QUERY_KEY):
    del st.query_params[QUERY_KEY]


with st.sidebar:
    st.header('Il tuo studio')
    if st.session_state.get('studio_template') not in PAGES:
        st.session_state['studio_template'] = 'Settimana'
    template = st.radio('Vai a',list(PAGES),format_func=PAGES.get,key='studio_template',
                        on_change=lambda: st.session_state.update(phone_more=False))
    shared_ui.sidebar()
# 3.23: on a phone the menu is a bar at the bottom (Home, Matchday, Convocati, Full Time, Altro).
app_shell.bottom_nav(template)

perf.mark('condiviso+menu')
library = show_library()
perf.mark('archivio')
if library is None:
    st.info('Caricamento dell\'archivio font e stemmi dal browser. Se il browser lo blocca, usa Continua senza archivio nella barra laterale.')
    perf.stop('archivio in attesa')
    st.stop()
import crests
crests.register(library)        # the girone crests, next to the archive's own logos
import sponsor
sponsor.register(library['assets'])
shared_ui.merge_assets(library)          # fonts and logos uploaded by friends
restore_week(library)
perf.mark('stemmi+settimana')
root = Path(__file__).resolve().parent
shared_ui.note_banner(template)          # 3.15: the note a friend left, on top of the page
import week_ui
week_ui.moved_banner()                   # 3.21: the CSI moved our match
import robust
perf.mark('csi+avvisi')
try:                                     # 3.18: a page error shows a short message, and the work below is still saved
    if st.session_state.get('phone_more'):
        app_shell.show_more()            # 3.23: the phone's "Altro" screen
    elif template == 'Settimana':
        show_week(root,library)
    elif template == 'Sequenza video':
        show_sequence(root,library)
    elif template == 'Didascalie':
        from caption_ui import show_captions
        show_captions(library)
    elif template == 'Wrapped':
        from wrapped_ui import show_wrapped
        show_wrapped(root,library)
    elif template == 'Instagram':
        from instagram_ui import show_instagram
        show_instagram(root,library)
    elif template == 'Figurine':
        from figurine_ui import show_figurine
        show_figurine(root,library)
    elif template == 'Locandina':
        from poster_ui import show_poster
        show_poster(root,library)
    elif template == 'Risultati':
        from results_ui import show_results
        show_results(root,library)
    else:
        show_studio(root,template,library)
except Exception as exc:
    if robust.is_control(exc):
        raise
    robust.page_error(exc, template)
finally:
    perf.mark('pagina')
    import integration_ui
    try:
        integration_ui.sync()            # 3.17: a played Full Time result goes into the season by itself
    except Exception as exc:             # never let the season block the shared save
        if robust.is_control(exc):
            raise
    shared_ui.autosave(library)          # every change, saved for everyone (in the background)
    robust.trim_outputs()                # 3.18: only the newest videos/ZIPs stay in memory
    perf.mark('stagione+salvataggio')
    perf.stop('Altro' if st.session_state.get('phone_more') else template)
# 3.20: the girone from the CSI site, if older than an hour. 3.24: after the page, so it shows at once;
# when something changed, one more run shows it.
auto_update()
