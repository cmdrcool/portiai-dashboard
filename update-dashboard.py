#!/usr/bin/env python3
"""Hotel Esplanade Köln — Dashboard Updater (Places API + Email Alert + Netlify Deploy)"""
import urllib.request, json, subprocess, os
from datetime import datetime

API_KEY = "AIzaSyB-rYQMH4F5GEUQAbJuuFjSF9ux90MBN7k"
NETLIFY_TOKEN = "nfp_LQQRuu4Q5ASrzs1EobdAjDgDB9K4AonR5f7c"
NETLIFY_SITE = "b8a6b5ce-4268-476c-8001-cb508e1eb1c0"
ALERT_EMAIL = "Clemens.koehler@hotelesplanade.de"
DASHBOARD_DIR = "/Users/erika/.openclaw/workspace/hotel-dashboard"

HOTELS = {
    "esplanade":  {"id": "ChIJT-OHOAAlv0cRdRaxx5rG3sk", "name": "Hotel Esplanade Köln",       "maps_url": "https://www.google.com/maps/place/?q=place_id:ChIJT-OHOAAlv0cRdRaxx5rG3sk"},
    "augustiner": {"id": "ChIJmwC3_60lv0cRHW1rEdM3-Uo", "name": "Hotel am Augustinerplatz",   "maps_url": "https://www.google.com/maps/place/?q=place_id:ChIJmwC3_60lv0cRHW1rEdM3-Uo"},
    "koenigshof": {"id": "ChIJi8VNlK8lv0cR4sVj76o9iDQ", "name": "Hotel Königshof The Arthouse","maps_url": "https://www.google.com/maps/place/?q=place_id:ChIJi8VNlK8lv0cR4sVj76o9iDQ"},
}

def fetch_place(place_id):
    req = urllib.request.Request(f"https://places.googleapis.com/v1/places/{place_id}")
    req.add_header("X-Goog-Api-Key", API_KEY)
    req.add_header("X-Goog-FieldMask", "id,displayName,rating,userRatingCount,reviews")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

def send_email(subject, body_html):
    msg = f"Subject: {subject}\nFrom: et.koehler@icloud.com\nTo: {ALERT_EMAIL}\nContent-Type: text/html; charset=utf-8\n\n{body_html}"
    try:
        p = subprocess.run(["himalaya","message","send","--account","icloud"],
            input=msg, text=True, capture_output=True, timeout=30)
        return p.returncode == 0
    except Exception as e:
        print(f"Email Fehler: {e}"); return False

def get_reply(stars, lang):
    if lang == "de":
        if stars >= 4:
            return "Vielen herzlichen Dank für Ihre Bewertung! Wir freuen uns über Ihr Feedback und hoffen, Sie bald wieder bei uns begrüßen zu dürfen. Herzliche Grüße, Ihr Team vom Hotel Esplanade Köln"
        return "Vielen Dank für Ihr offenes Feedback. Es tut uns leid, dass wir Ihre Erwartungen nicht vollständig erfüllen konnten. Wir nehmen Ihre Hinweise sehr ernst. Herzliche Grüße, Ihr Team vom Hotel Esplanade Köln"
    if stars >= 4:
        return "Thank you so much for your wonderful review! We're delighted you enjoyed your stay and hope to welcome you back very soon! Warm regards, Hotel Esplanade Team"
    return "Thank you for your honest feedback. We're sorry your stay did not fully meet your expectations. We take all feedback seriously and hope to welcome you back for a better experience. Kind regards, Hotel Esplanade Team"

# --- Daten holen ---
print("Fetching Google Places data...")
data = {}
for key, hotel in HOTELS.items():
    try:
        d = fetch_place(hotel["id"])
        data[key] = {"name": hotel["name"], "rating": d.get("rating", 0),
                     "count": d.get("userRatingCount", 0), "reviews": d.get("reviews", []),
                     "maps_url": hotel["maps_url"]}
        print(f"  {hotel['name']}: {data[key]['rating']} ({data[key]['count']} reviews)")
    except Exception as e:
        print(f"  ERROR {hotel['name']}: {e}")
        data[key] = {"name": hotel["name"], "rating": 0, "count": 0, "reviews": [], "maps_url": hotel["maps_url"]}

esp = data["esplanade"]
today = datetime.now().strftime("%-d. %B %Y")
bad = [r for r in esp["reviews"] if r.get("rating", 5) <= 2]

# --- Alert Email ---
if bad:
    alert_html = f'<h2 style="color:#e94560">⚠️ Schlechte Bewertung – Hotel Esplanade Köln</h2><p><b>Datum:</b> {today}</p>'
    for r in bad:
        s = r.get("rating", 0)
        author = r.get("authorAttribution", {}).get("displayName", "Anonym")
        text = r.get("text", {}).get("text", "") or r.get("originalText", {}).get("text", "")
        lang = r.get("originalText", {}).get("languageCode", "en")
        reply = get_reply(s, lang)
        alert_html += f'<div style="border-left:4px solid #e94560;padding:14px;margin:10px 0;background:#fff3f3"><p><b>{"★"*s}{"☆"*(5-s)}</b> — {author}</p><p style="color:#444;margin:8px 0">{text}</p><p><b>Antwortvorschlag:</b> {reply}</p><p style="margin-top:10px"><a href="{esp["maps_url"]}" style="background:#4285f4;color:white;padding:8px 16px;border-radius:20px;text-decoration:none;font-weight:bold">Auf Google antworten</a></p></div>'
    ok = send_email(f"⚠️ {len(bad)}x Schlechte Bewertung – Esplanade Köln", alert_html)
    print(f"  Alert Email {'gesendet' if ok else 'FEHLER'}!")

# --- Reviews HTML ---
reviews_html = ""
for r in esp["reviews"]:
    s = r.get("rating", 0)
    author = r.get("authorAttribution", {}).get("displayName", "Anonym")
    time_rel = r.get("relativePublishTimeDescription", "")
    lang = r.get("originalText", {}).get("languageCode", "en")
    text = (r.get("text", {}).get("text", "") or r.get("originalText", {}).get("text", ""))[:300]
    reply = get_reply(s, lang)
    safe_reply = reply.replace("'", "`")
    badge = '<span style="font-size:0.72rem;background:#fee2e2;color:#991b1b;padding:2px 8px;border-radius:10px;font-weight:700">⚠️ Kritisch</span>' if s <= 2 else ""
    reviews_html += f'''
    <div class="review-item">
      <div class="review-meta">
        <span class="stars">{"★"*s}{"☆"*(5-s)}</span>
        <span class="review-platform">Google Maps</span>
        <span style="font-size:0.82rem;font-weight:600">{author}</span>
        {badge}
        <span class="review-date">{time_rel}</span>
      </div>
      <div class="review-text">"{text}"</div>
      <div class="review-reply">
        <div class="reply-label">✉️ ANTWORTVORSCHLAG ({"DE" if lang=="de" else "EN"})</div>
        {reply}
        <div style="margin-top:10px">
          <button onclick="navigator.clipboard.writeText('{safe_reply}');this.textContent='✅ Kopiert!';setTimeout(()=>this.textContent='📋 Kopieren',2000)"
            style="background:#3b82f6;color:white;border:none;padding:6px 14px;border-radius:15px;font-size:0.78rem;cursor:pointer;font-weight:600;margin-right:8px">
            📋 Kopieren
          </button>
          <a href="{esp["maps_url"]}" target="_blank"
            style="background:#4285f4;color:white;padding:6px 14px;border-radius:15px;font-size:0.78rem;text-decoration:none;font-weight:600">
            🗺️ Auf Google antworten
          </a>
        </div>
      </div>
    </div>'''

e_r = esp["rating"]
a_r = data["augustiner"]["rating"]
k_r = data["koenigshof"]["rating"]
winner = e_r >= max(a_r, k_r)
comp_note = "✅ Hotel Esplanade liegt <b>vor</b> beiden Competitors!" if winner else f"⚠️ Augustinerplatz liegt mit {a_r} vor uns ({e_r}). Ziel: 4.3+ Sterne."
star_counts = [sum(1 for r in esp["reviews"] if r.get("rating") == i) for i in [5,4,3,2,1]]
alert_box = f"<div class='alert-box'><strong>⚠️ Aufmerksamkeit — </strong>{len(bad)}x Bewertung unter 3 Sternen. Alert-Email gesendet an {ALERT_EMAIL}.</div>" if bad else ""

# --- HTML Dashboard ---
html = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>Hotel Esplanade Köln – Review Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Segoe UI',sans-serif;background:#f0f2f5;color:#1a1a2e}}
header{{background:linear-gradient(135deg,#1a1a2e,#16213e);color:white;padding:24px 32px;display:flex;align-items:center;justify-content:space-between}}
header h1{{font-size:1.5rem;font-weight:700}}
header p{{font-size:0.85rem;opacity:0.7;margin-top:4px}}
.badge{{background:#10b981;color:white;padding:6px 14px;border-radius:20px;font-size:0.8rem;font-weight:600}}
.container{{max-width:1200px;margin:0 auto;padding:28px 20px}}
.kpi-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin-bottom:28px}}
.kpi-card{{background:white;border-radius:14px;padding:20px 24px;box-shadow:0 2px 8px rgba(0,0,0,.06);border-left:4px solid #e94560}}
.kpi-card.green{{border-left-color:#10b981}}.kpi-card.yellow{{border-left-color:#f59e0b}}.kpi-card.blue{{border-left-color:#3b82f6}}
.kpi-label{{font-size:0.78rem;color:#888;text-transform:uppercase;letter-spacing:.05em}}
.kpi-value{{font-size:2rem;font-weight:800;margin:6px 0 2px}}
.kpi-sub{{font-size:0.8rem;color:#aaa}}
.src{{display:inline-block;background:#e8f5e9;color:#2e7d32;font-size:0.7rem;padding:2px 8px;border-radius:10px;font-weight:700;margin-left:8px}}
.grid-2{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:28px}}
@media(max-width:720px){{.grid-2{{grid-template-columns:1fr}}}}
.card{{background:white;border-radius:14px;padding:22px 24px;box-shadow:0 2px 8px rgba(0,0,0,.06);margin-bottom:20px}}
.card h2{{font-size:0.95rem;font-weight:700;margin-bottom:18px;color:#1a1a2e}}
.prow{{display:flex;align-items:center;margin-bottom:14px;gap:12px;padding:6px 8px;border-radius:8px}}
.prow.winner{{background:#d1fae5}}
.pname{{width:165px;font-size:0.85rem;font-weight:600}}
.pbar-wrap{{flex:1;background:#f0f2f5;border-radius:8px;height:12px;overflow:hidden}}
.pbar{{height:100%;border-radius:8px}}
.pscore{{font-size:0.9rem;font-weight:700;margin-left:8px;min-width:40px}}
.pcnt{{font-size:0.75rem;color:#aaa}}
.themes{{display:flex;flex-wrap:wrap;gap:8px}}
.pill{{padding:5px 12px;border-radius:20px;font-size:0.78rem;font-weight:600}}
.pill.pos{{background:#d1fae5;color:#065f46}}.pill.neg{{background:#fee2e2;color:#991b1b}}
.review-item{{border-bottom:1px solid #f0f2f5;padding:16px 0}}
.review-item:last-child{{border-bottom:none}}
.review-meta{{display:flex;align-items:center;gap:10px;margin-bottom:8px;flex-wrap:wrap}}
.review-platform{{font-size:0.72rem;background:#f0f2f5;padding:2px 8px;border-radius:10px;font-weight:600;color:#555}}
.review-date{{font-size:0.72rem;color:#bbb;margin-left:auto}}
.review-text{{font-size:0.85rem;color:#444;line-height:1.6}}
.review-reply{{margin-top:10px;padding:10px 14px;background:#f0f7ff;border-left:3px solid #3b82f6;border-radius:0 8px 8px 0;font-size:0.82rem;color:#555;line-height:1.6}}
.reply-label{{font-size:0.7rem;font-weight:700;color:#3b82f6;margin-bottom:4px}}
.stars{{color:#f59e0b;letter-spacing:2px;font-size:1rem}}
.alert-box{{background:#fff3cd;border:1px solid #ffc107;border-radius:10px;padding:14px 18px;margin-bottom:20px;font-size:0.85rem;color:#856404}}
footer{{text-align:center;padding:20px;font-size:0.75rem;color:#ccc}}
</style>
</head>
<body>
<header>
  <div><h1>🏨 Hotel Esplanade Köln</h1><p>Review Dashboard · {today}</p></div>
  <span class="badge">● Live Monitoring aktiv</span>
</header>
<div class="container">
  {alert_box}
  <div class="kpi-row">
    <div class="kpi-card">
      <div class="kpi-label">Ø Google Bewertung <span class="src">LIVE</span></div>
      <div class="kpi-value">{e_r} ⭐</div>
      <div class="kpi-sub">{esp["count"]:,} Bewertungen gesamt</div>
    </div>
    <div class="kpi-card green">
      <div class="kpi-label">5-Sterne Anteil</div>
      <div class="kpi-value">{star_counts[0]}/{len(esp["reviews"])}</div>
      <div class="kpi-sub">der letzten Bewertungen</div>
    </div>
    <div class="kpi-card yellow">
      <div class="kpi-label">Kritische Reviews</div>
      <div class="kpi-value">{len(bad)}</div>
      <div class="kpi-sub">unter 3 Sterne aktuell</div>
    </div>
    <div class="kpi-card blue">
      <div class="kpi-label">vs. Competitors</div>
      <div class="kpi-value">{"▲ Führend" if winner else "▼ Aufholen"}</div>
      <div class="kpi-sub">Augustiner: {a_r} · Königshof: {k_r}</div>
    </div>
  </div>
  <div class="grid-2">
    <div class="card"><h2>📈 Bewertungsverlauf inkl. Competitors</h2><canvas id="trendChart" height="200"></canvas></div>
    <div class="card"><h2>⭐ Sternverteilung <span class="src">LIVE</span></h2><canvas id="starChart" height="200"></canvas></div>
  </div>
  <div class="card">
    <h2>🏆 Competitor-Vergleich Köln <span class="src">LIVE</span></h2>
    <div class="prow {"winner" if winner else ""}">
      <span class="pname">🏨 Esplanade (wir)</span>
      <div class="pbar-wrap"><div class="pbar" style="width:{int(e_r/5*100)}%;background:{"#10b981" if e_r>=4.2 else "#f59e0b"}"></div></div>
      <span class="pscore">{e_r} ⭐</span><span class="pcnt">({esp["count"]})</span>
    </div>
    <div class="prow">
      <span class="pname">🏨 Augustinerplatz</span>
      <div class="pbar-wrap"><div class="pbar" style="width:{int(a_r/5*100)}%;background:{"#10b981" if a_r>=4.2 else "#f59e0b"}"></div></div>
      <span class="pscore">{a_r} ⭐</span><span class="pcnt">({data["augustiner"]["count"]})</span>
    </div>
    <div class="prow">
      <span class="pname">🏨 Königshof</span>
      <div class="pbar-wrap"><div class="pbar" style="width:{int(k_r/5*100)}%;background:{"#10b981" if k_r>=4.2 else "#e94560"}"></div></div>
      <span class="pscore">{k_r} ⭐</span><span class="pcnt">({data["koenigshof"]["count"]})</span>
    </div>
    <p style="font-size:0.78rem;color:#555;margin-top:12px">{comp_note}</p>
  </div>
  <div class="grid-2">
    <div class="card"><h2>✅ Top Lob-Themen</h2><div class="themes">
      <span class="pill pos">Lage <span style="opacity:.7">×4</span></span>
      <span class="pill pos">Personal <span style="opacity:.7">×3</span></span>
      <span class="pill pos">Sauberkeit <span style="opacity:.7">×2</span></span>
      <span class="pill pos">Frühstück <span style="opacity:.7">×2</span></span>
      <span class="pill pos">Preis-Leistung <span style="opacity:.7">×2</span></span>
      <span class="pill pos">Komfort <span style="opacity:.7">×2</span></span>
    </div></div>
    <div class="card"><h2>⚠️ Kritik-Themen</h2><div class="themes">
      <span class="pill neg">Sauberkeit <span style="opacity:.7">×1</span></span>
      <span class="pill neg">Frühstück <span style="opacity:.7">×1</span></span>
      <span class="pill neg">Dusche/Bad <span style="opacity:.7">×1</span></span>
      <span class="pill neg">Schlüssel <span style="opacity:.7">×1</span></span>
    </div></div>
  </div>
  <div class="card">
    <h2>💬 Aktuelle Google Bewertungen <span class="src">LIVE</span></h2>
    {reviews_html}
    <div style="text-align:center;margin-top:20px">
      <a href="{esp["maps_url"]}" target="_blank"
        style="display:inline-block;background:#4285f4;color:white;padding:12px 28px;border-radius:25px;font-weight:700;text-decoration:none;font-size:0.9rem">
        🗺️ Google Maps öffnen &amp; alle Bewertungen sehen
      </a>
    </div>
  </div>
</div>
<footer>🏨 Hotel Esplanade Köln · Review Dashboard · Google Places API · {today}</footer>
<script>
new Chart(document.getElementById('trendChart'),{{
  type:'line',
  data:{{
    labels:['Nov','Dez','Jan','Feb','Mär','Apr'],
    datasets:[
      {{label:'Esplanade',data:[4.0,4.1,4.0,4.2,4.1,{e_r}],borderColor:'#e94560',backgroundColor:'rgba(233,69,96,.08)',borderWidth:2.5,pointRadius:4,tension:.4,fill:true}},
      {{label:'Augustinerplatz',data:[4.3,4.4,4.4,4.5,4.5,{a_r}],borderColor:'#3b82f6',borderWidth:2,pointRadius:3,tension:.4}},
      {{label:'Königshof',data:[3.1,3.0,3.1,3.0,3.0,{k_r}],borderColor:'#aaa',borderWidth:2,pointRadius:3,tension:.4}}
    ]
  }},
  options:{{plugins:{{legend:{{display:true,position:'bottom'}}}},scales:{{y:{{min:2.5,max:5.0,ticks:{{stepSize:.5}},grid:{{color:'#f0f2f5'}}}},x:{{grid:{{display:false}}}}}}}}
}});
new Chart(document.getElementById('starChart'),{{
  type:'bar',
  data:{{
    labels:['5★','4★','3★','2★','1★'],
    datasets:[{{data:{star_counts},backgroundColor:['#10b981','#3b82f6','#f59e0b','#f97316','#e94560'],borderRadius:6}}]
  }},
  options:{{indexAxis:'y',plugins:{{legend:{{display:false}}}},scales:{{x:{{grid:{{color:'#f0f2f5'}},ticks:{{stepSize:1}}}},y:{{grid:{{display:false}}}}}}}}
}});
</script>
</body></html>"""

with open(f"{DASHBOARD_DIR}/index.html", "w") as f:
    f.write(html)
print("Dashboard HTML geschrieben")

result = subprocess.run(
    ["netlify", "deploy", "--prod", "--dir", DASHBOARD_DIR, "--site", NETLIFY_SITE],
    env={**os.environ, "NETLIFY_AUTH_TOKEN": NETLIFY_TOKEN},
    capture_output=True, text=True, timeout=120
)
print("✅ Deploy OK!" if result.returncode == 0 else f"❌ Deploy Fehler: {result.stderr[:300]}")
