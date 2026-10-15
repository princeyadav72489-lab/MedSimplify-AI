import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Inter:wght@400;500;600&family=Noto+Sans+Devanagari:wght@400;600&display=swap');

:root {
  --paper: #F7F4EC;  --card: #FFFDF8;  --ink: #18302F;  --muted: #5E7371;
  --line: #E4DDCB;   --teal: #0F5E5A;  --teal-soft: #DDEFEA;
  --ok: #17734F;     --ok-bg: #E1F3EA;
  --hi: #A4490F;     --hi-bg: #FBEBDA;
  --lo: #1D5A9E;     --lo-bg: #E3EDFA;
  --na: #5A6564;     --na-bg: #ECEDEA;
}
html, body, [class*="css"], .stApp { font-family: 'Inter', 'Noto Sans Devanagari', sans-serif; color: var(--ink); }
.stApp { background:
   radial-gradient(900px 380px at 12% -8%, #E3F1EC 0%, transparent 60%),
   radial-gradient(700px 320px at 100% 0%, #F8E9D6 0%, transparent 55%), var(--paper); }
#MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; height: 0; }
.block-container { padding-top: 2.2rem; max-width: 1080px; }

.hero { padding: 1.2rem 0 1.6rem; animation: rise .6s cubic-bezier(.2,.7,.2,1) both; }
.brand { display:flex; align-items:center; gap:.6rem; font-weight:600; letter-spacing:.02em; color:var(--teal); }
.brand .mark { width:30px; height:30px; border-radius:9px; background:var(--teal); color:#fff;
   display:grid; place-items:center; font-family:'Fraunces',serif; font-size:1.05rem; }
.hero h1 { font-family:'Fraunces','Noto Sans Devanagari',serif; font-weight:600; font-size:clamp(1.9rem,4.2vw,3rem);
   line-height:1.08; letter-spacing:-.02em; margin:.9rem 0 .6rem; max-width:18ch; }
.hero p { color:var(--muted); max-width:58ch; font-size:1.02rem; margin:0; }

.steps { display:flex; gap:.6rem; margin:1.1rem 0 .2rem; flex-wrap:wrap; }
.step { display:flex; align-items:center; gap:.5rem; padding:.35rem .8rem .35rem .4rem; border:1px solid var(--line);
   border-radius:999px; background:var(--card); font-size:.86rem; color:var(--muted); }
.step b { width:22px; height:22px; border-radius:50%; background:var(--teal-soft); color:var(--teal);
   display:grid; place-items:center; font-size:.75rem; }

.card { background:var(--card); border:1px solid var(--line); border-radius:18px; padding:1.25rem 1.4rem;
   box-shadow: 0 1px 0 #fff inset, 0 10px 30px -18px rgba(24,48,47,.35); animation: rise .5s cubic-bezier(.2,.7,.2,1) both; }
.card h3 { font-family:'Fraunces','Noto Sans Devanagari',serif; font-weight:600; margin:0 0 .6rem; font-size:1.25rem; }

.stats { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.8rem; margin:.4rem 0 1.1rem; }
@media (max-width:760px){ .stats{ grid-template-columns:repeat(2,minmax(0,1fr)); } }
.stat { border-radius:16px; padding:.9rem 1rem; border:1px solid transparent; animation: rise .5s both; }
.stat .n { font-family:'Fraunces',serif; font-size:2rem; line-height:1; font-weight:600; }
.stat .l { font-size:.82rem; margin-top:.35rem; font-weight:500; }
.stat.within{ background:var(--ok-bg); color:var(--ok); } .stat.above{ background:var(--hi-bg); color:var(--hi); }
.stat.below{ background:var(--lo-bg); color:var(--lo); }  .stat.unknown{ background:var(--na-bg); color:var(--na); }

table.lab { width:100%; border-collapse:separate; border-spacing:0; font-size:.95rem; }
table.lab th { text-align:left; font-weight:600; font-size:.74rem; text-transform:uppercase; letter-spacing:.06em;
   color:var(--muted); padding:.5rem .7rem; border-bottom:1px solid var(--line); }
table.lab td { padding:.75rem .7rem; border-bottom:1px solid var(--line); vertical-align:middle; }
table.lab tr:last-child td { border-bottom:0; }
table.lab tbody tr { transition: background .15s; } table.lab tbody tr:hover { background:#F5F1E5; }
table.lab td.val { font-weight:600; font-variant-numeric: tabular-nums; }
table.lab td.rng, table.lab td.unit { color:var(--muted); font-variant-numeric: tabular-nums; }
.badge { display:inline-flex; align-items:center; gap:.4rem; padding:.22rem .65rem; border-radius:999px; font-size:.8rem; font-weight:600; white-space:nowrap; }
.badge::before { content:''; width:7px; height:7px; border-radius:50%; background:currentColor; }
.badge.within{ background:var(--ok-bg); color:var(--ok); } .badge.above{ background:var(--hi-bg); color:var(--hi); }
.badge.below{ background:var(--lo-bg); color:var(--lo); }  .badge.unknown{ background:var(--na-bg); color:var(--na); }
.tablewrap { overflow-x:auto; }

.explain { white-space:pre-wrap; line-height:1.65; font-size:1rem; }
.glance p { margin:0; font-size:1.02rem; line-height:1.6; color:var(--ink); }
.note { background:#FFF6DD; border:1px solid #EBD79A; color:#6B5410; border-radius:12px; padding:.6rem .9rem; font-size:.9rem; margin-bottom:.8rem; }
.disclaimer { margin:2.4rem 0 .5rem; padding-top:1rem; border-top:1px solid var(--line); color:var(--muted); font-size:.82rem; text-align:center; }

.stButton > button[kind="primary"] { background:var(--teal); border:0; border-radius:12px; padding:.6rem 1.3rem; font-weight:600;
   box-shadow:0 8px 20px -10px var(--teal); transition: transform .15s, box-shadow .15s; }
.stButton > button[kind="primary"]:hover { transform: translateY(-1px); box-shadow:0 12px 24px -10px var(--teal); background:var(--teal); }
.stButton > button, .stDownloadButton > button { border-radius:12px; }
[data-testid="stFileUploader"] section { border:1.6px dashed #B9CFC9; background:#F3F8F5; border-radius:16px; padding:1.4rem; }
[data-testid="stSidebar"] { background:#F0EBDD; border-right:1px solid var(--line); }
.stTabs [data-baseweb="tab-list"] { gap:.3rem; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { height:2.6rem; padding:0 1rem; border-radius:10px 10px 0 0; font-weight:600; }
.stTabs [aria-selected="true"] { color:var(--teal); }
[data-testid="stChatMessage"] { background:var(--card); border:1px solid var(--line); border-radius:16px; }

@keyframes rise { from { opacity:0; transform:translateY(10px); } to { opacity:1; transform:none; } }
@media (prefers-reduced-motion: reduce){ *{ animation:none !important; transition:none !important; } }
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
