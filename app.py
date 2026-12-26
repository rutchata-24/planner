"""Shorts planner: pre-production for short travel videos.  Run: streamlit run app.py"""
import base64
import datetime as dt
import hmac, html, io, json, os, re, time, uuid
import urllib.error, urllib.parse, urllib.request
from pathlib import Path
import pandas as pd
import streamlit as st
from streamlit_sortables import sort_items
import streamlit.components.v1 as components

DB = Path(__file__).with_name("trips.json")
SCRIPT_COLS = ["Time", "Section", "Shot", "Voice over", "Text overlay"]
STATUS = {"Idea": "gray", "In progress": "blue", "Waiting": "orange", "Done": "green"}
CATEGORIES = ["Lodging", "Food", "Flight", "Train", "Bus", "Taxi", "Fees", "Activities",
              "Shopping", "SIM / Internet", "Insurance", "Other"]
BUDGET_COLS = ["Date", "Category", "Item", "Amount", "Currency"]
CURRENCIES = ["THB", "HKD", "JPY", "KZT", "CNY", "TWD", "KRW", "SGD", "VND", "USD", "EUR", "GBP"]
HOME = "THB"
NUMBERS = {"Amount"}
SHOT_COLS = ["Done", "Footage", "Location"]

st.set_page_config(page_title="Shorts Planner", page_icon="🎬", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@300;400;600&display=swap');
html, body, p, input, textarea, button, h1, h2, h3 {font-family:'IBM Plex Sans Thai',sans-serif!important}
.block-container {max-width:1100px; padding-top:3rem}
h1 {font-weight:300!important}
.frame {display:inline-block; border:2px solid #1F5C73; border-radius:3px; margin-right:10px; vertical-align:middle}
[class*="st-key-title_"] button p {font-size:2.2rem; font-weight:300; text-align:left}
[class*="st-key-tools_"] {gap:0!important}
[class*="st-key-tools_"] button {border-radius:0; margin-left:-1px; min-width:3rem}
[class*="st-key-tools_"] > div:first-child button {border-radius:8px 0 0 8px}
[class*="st-key-tools_"] > div:last-child button {border-radius:0 8px 8px 0}
.key-head {font-size:1.1rem!important; font-weight:600; color:#1F5C73; line-height:1.3; padding-top:.3rem}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {row-gap:.6rem}
[class*="st-key-nav_"] button, [class*="st-key-nav_"] button > div {justify-content:flex-start; text-align:left}
[class*="st-key-nav_"] button {background:transparent; border-color:transparent; color:#18242B; min-height:2.2rem}
[class*="st-key-nav_"] button:hover, [class*="st-key-nav_"] button[kind="primary"] {background:#E4EDF0; border-color:transparent; color:#18242B}
[class*="st-key-plan_"] button p {font-size:1.1rem; font-weight:600; color:#1F5C73}
[data-testid="stSidebar"] [data-testid="stExpander"] details {border:none!important; background:transparent!important; box-shadow:none}
[data-testid="stSidebar"] [data-testid="stExpander"] summary {background:transparent!important; padding-left:0; font-weight:600}
[data-testid="stSidebar"] [data-testid="stExpanderDetails"] {padding:0 0 .5rem .9rem}
[class*="st-key-nav_"] button p {font-size:.82rem!important}
[class*="st-key-nav_"] button {min-height:1.7rem!important; padding-top:.1rem; padding-bottom:.1rem}
[data-testid="stSidebarHeader"] {height:auto; padding-bottom:0; margin-bottom:0}
@media (max-width: 640px) {
  .block-container {padding:3.5rem 1rem 2rem!important}
  [class*="st-key-row_"] [data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important; gap:.4rem}
  [class*="st-key-row_"] [data-testid="stColumn"] {min-width:0!important}
  .st-key-head_row [data-testid="stHorizontalBlock"] {flex-wrap:wrap!important; gap:.5rem}
  .st-key-head_row [data-testid="stColumn"]:nth-child(1) {flex:1 1 100%!important}
  .st-key-head_row [data-testid="stColumn"]:nth-child(2) {flex:1 1 0!important; min-width:0!important}
  .st-key-head_row [data-testid="stColumn"]:nth-child(3) {flex:0 0 auto!important; min-width:0!important; width:auto!important}
  [class*="st-key-title_"] button p {font-size:1.6rem!important; white-space:normal!important; overflow:visible!important; text-overflow:clip!important; line-height:1.3}
  [class*="st-key-title_"] button, [class*="st-key-title_"] button * {white-space:normal!important}
  [class*="st-key-tools_"] {flex-wrap:nowrap!important}
  [class*="st-key-tools_"] button {min-width:2.5rem!important; padding-left:.5rem; padding-right:.5rem}
  h3 {font-size:1.25rem!important}
}
[class*="st-key-copy_"] button {min-height:1.4rem!important; padding:0!important}
.v {width:14px; height:25px} .h {width:25px; height:14px}
</style>""", unsafe_allow_html=True)


def uid():
    return uuid.uuid4().hex[:8]


def new_content(title="Untitled content"):
    return {"id": uid(), "name": title, "status": "Idea", "topic": "", "note": "", "pins": [], "hook": "", "script": [], "vertical": [], "horizontal": [], "refs": []}


def new_trip(title="Untitled trip"):
    return {"id": uid(), "name": title, "plan": "", "start": "", "end": "", "wanderlog": "", "budget": [], "currency": "THB", "contents": []}


def sample_data():
    t = new_content("Hong Kong 1 day")
    t["topic"] = "A Day in Hong Kong"
    t["hook"] = "If we only have 24 hrs in Hong Kong, where would we go?"
    trip = new_trip("Hong Kong")
    trip["plan"] = "Layover BKK → HKG → FUK, about 23 hours. HK Express UO 713 / UO 694."
    rows = [
        ["0:00-0:05", "Hook", "ตัดสลับ 3-4 ช็อต: ชิงช้าสวรรค์, เรือ, ป้ายนีออน", "ถ้ามีเวลาแค่ 1 วันที่ฮ่องกง... จะไปไหนได้บ้าง?", "1 Day in Hong Kong"],
        ["0:05-0:11", "Intro", "หน้าต่างเครื่องบินตอนลงจอด + เดินออกจากเกต", "ทริปนี้เราแวะต่อเครื่องจากไทยไปฟุกุโอกะ", "BKK ✈️ HKG ✈️ FUK"],
        ["0:11-0:16", "Check-in", "Airport Express + เปิดประตูห้อง Mini Central", "ถึงแล้วรีบเข้าเมืองมาเช็กอิน", "17:00 เช็กอิน Mini Central"],
    ]
    t["script"] = [dict(zip(SCRIPT_COLS, r)) for r in rows]
    t["vertical"] = [{"Done": False, "Footage": x} for x in ["Ferris wheel at night", "Star Ferry ride", "SOGO crossing"]]
    t["horizontal"] = [{"Done": False, "Footage": x} for x in ["Victoria Harbour wide shot", "Kennedy Town waterfront"]]
    trip["contents"].append(t)
    return {"trips": [trip], "bin": []}


def github(path, body=None):
    """One call to the GitHub API for the data repo."""
    request = urllib.request.Request(
        f"https://api.github.com/repos/{secret('GITHUB_REPO')}{path}",
        data=json.dumps(body).encode() if body else None, method="PUT" if body else "GET",
        headers={"Authorization": f"Bearer {secret('GITHUB_TOKEN')}", "User-Agent": "shorts-planner",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=10) as r:
        return json.load(r)


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2)


def sync():
    """Load the newest copy, so every device shows the same data."""
    state = st.session_state
    if "data" in state and not state.get("stale") and time.time() - state.get("checked", 0) < 10:
        return
    try:
        try:
            found = github("/contents/trips.json")
        except urllib.error.HTTPError as err:
            if err.code != 404:
                raise
            github("")  # fails if the repo name or token is wrong
            found = None
        if found and found["sha"] != state.get("sha"):
            raw = found.get("content") or github(f"/git/blobs/{found['sha']}")["content"]
            fresh = upgrade(migrate(json.loads(base64.b64decode(raw).decode("utf-8"))))
            state.data, state.sha, state.saved, state.seen = fresh, found["sha"], dump(fresh), {}
            state.history = []  # never undo another device's changes
        elif not found and "data" not in state:
            state.data, state.sha = upgrade(sample_data()), None
        state.checked, state.stale = time.time(), False
    except (OSError, ValueError, KeyError):
        if "data" not in state:  # never start from sample data and overwrite the real file
            st.error("Couldn't load your data from GitHub. Check GITHUB_REPO and GITHUB_TOKEN, then reload.")
            st.stop()
        st.toast("Couldn't check GitHub for changes.")


def save_online(text):
    state = st.session_state
    body = {"message": "Update trips", "content": base64.b64encode(text.encode("utf-8")).decode()}
    if state.get("sha"):
        body["sha"] = state.sha  # GitHub rejects the write if another device saved first
    try:
        state.sha = github("/contents/trips.json", body)["content"]["sha"]
        state.saved = text
    except urllib.error.HTTPError as err:
        if err.code in (409, 422):
            state.stale = True
            st.toast("Another device saved first. Your last change wasn't saved, so please redo it.")
        else:
            st.toast(f"Not saved: GitHub returned {err.code}. Check the token's permission.")
    except (OSError, ValueError, KeyError):
        st.toast("Not saved: couldn't reach GitHub.")


def save():
    state = st.session_state
    before, new = state.get("saved"), dump(state.data)
    if before and new != before:
        state.history = (state.get("history", []) + [before])[-30:]
    write()


def write():
    text = json.dumps(st.session_state.data, ensure_ascii=False, indent=2)
    if secret("GITHUB_TOKEN"):
        if text != st.session_state.get("saved"):
            save_online(text)
        return
    if text == st.session_state.get("saved") and DB.exists():
        return
    tmp = DB.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(DB)
    st.session_state.saved = text


def migrate(data):
    """Turn the first version's flat list into trips that hold contents."""
    if isinstance(data, dict):
        return data
    trips = []
    for old in data:
        trip = new_trip(old["topic"])
        trip.update(plan=old.pop("plan", ""), wanderlog=old.pop("wanderlog", ""), contents=[old])
        trips.append(trip)
    return {"trips": trips, "bin": []}


def clean_url(url):
    url = url.strip()
    if url and not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    return url


st.session_state.run = st.session_state.get("run", 0) + 1


def on_screen(tag):
    """True if this widget was also drawn in the previous run."""
    run, seen = st.session_state.run, st.session_state.setdefault("seen", {})
    kept = seen.get(tag, -9) >= run - 1
    seen[tag] = run
    return kept


def map_link(place):
    place = str(place or "").strip()
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(place) if place else ""


DATE_LINE = re.compile(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,?\s+[A-Z][a-z]+\.?\s+\d{1,2},?\s+\d{4}")
CLOCK = r"\d{1,2}[:.]\d{2}(?:\s*[APap][Mm])?"
TIME_LEAD = re.compile(rf"(\s*(?:[-•]\s*)?)({CLOCK}(?:\s*[-–—~]\s*{CLOCK})?\s*:?)(.*)")


CARD_FONT = 'font-family:"Source Sans","Source Sans Pro","Source Sans 3",sans-serif;font-size:.875rem;'


def text_card(text):
    """Free text in the same rounded box, in the app's own font, line breaks kept."""
    return (f"<div style='{CARD_FONT}background:rgba(128,128,128,.09);border-radius:16px;padding:.8rem 1.1rem;margin:.45rem 0;"
            f"line-height:1.7;white-space:pre-wrap;overflow-wrap:anywhere'>{html.escape(text.strip())}</div>")


def format_plan(text):
    """The whole plan in one card, as typed, with date lines and leading times in bold."""
    if not text.strip():
        return "<div></div>"
    out = []
    for line in text.strip().splitlines():
        m = TIME_LEAD.fullmatch(line)
        if DATE_LINE.fullmatch(line.strip()):
            out.append(f"<b>{html.escape(line.strip())}</b>")
        elif m:
            out.append(f"{html.escape(m[1])}<b>{html.escape(m[2])}</b>{html.escape(m[3])}")
        else:
            out.append(html.escape(line))
    return (f"<div style='{CARD_FONT}background:rgba(128,128,128,.09);border-radius:16px;padding:.8rem 1.1rem;"
            f"margin:.45rem 0;line-height:1.7;overflow-wrap:anywhere'>{'<br>'.join(out)}</div>")


def plan_box(trip):
    editing = f"edit_plan_{trip['id']}"
    flip = st.session_state.__setitem__
    if st.session_state.get(editing):
        field(trip, "plan", "Travel plan", area=True, height=320)
        st.button("Done editing", on_click=flip, args=(editing, False))
        return
    st.subheader("Travel plan")
    if trip["plan"].strip():
        st.html(format_plan(trip["plan"]))
    else:
        st.caption("No plan yet.")
    st.button("Edit plan", on_click=flip, args=(editing, True))


def field(obj, name, label, area=False, **kw):
    key = f"{name}_{obj['id']}"
    if not on_screen(key) or key not in st.session_state:
        st.session_state[key] = obj[name]

    def changed():
        obj[name] = st.session_state[key]
        save()

    widget = st.text_area if area else st.text_input
    widget(label, key=key, on_change=changed, **kw)


def title(obj, placeholder):
    """Plain title; click it to rename. The box closes after saving."""
    editing, box = f"editing_{obj['id']}", f"name_{obj['id']}"
    if not st.session_state.get(editing):
        st.button(obj["name"] or placeholder, key=f"title_{obj['id']}", type="tertiary",
                  help="Click to rename", on_click=st.session_state.__setitem__, args=(editing, True))
        return

    def done():
        obj["name"] = st.session_state[box].strip()
        st.session_state[editing] = False
        save()

    with st.form(f"rename_{obj['id']}", border=False):
        st.text_input("Name", value=obj["name"], key=box, label_visibility="collapsed", placeholder=placeholder)
        st.form_submit_button("Save name", on_click=done)


@st.cache_data(ttl=6 * 3600, max_entries=1000, show_spinner="Getting the exchange rate...")
def fetch_rate(currency, day):
    """(THB for one unit, date of that rate) for a day; '' means latest. Failures are not cached."""
    url = f"https://api.frankfurter.dev/v2/rate/{urllib.parse.quote(currency)}/{HOME}"
    if day:
        url += f"?date={day}"
    request = urllib.request.Request(url, headers={"User-Agent": "shorts-planner"})
    with urllib.request.urlopen(request, timeout=5) as r:
        data = json.load(r)
    return float(data["rate"]), str(data.get("date") or day)


def convert(row):
    """(amount in THB or None if unavailable, date of the rate used)."""
    amount = float(row.get("Amount") or 0)
    currency = str(row.get("Currency") or HOME).strip().upper()
    if not amount or currency == HOME:
        return amount, ""
    day = str(row.get("Date") or "")
    if day >= dt.date.today().isoformat():
        day = ""  # no rate exists yet for a future date
    try:
        rate, used = fetch_rate(currency, day)
    except (OSError, ValueError, KeyError, TypeError):
        return None, ""
    return amount * rate, used


def in_home(row):
    return convert(row)[0]


def nice_date(iso):
    try:
        return dt.date.fromisoformat(iso[:10]).strftime("%-d %b %Y" if os.name != "nt" else "%#d %b %Y")
    except ValueError:
        return iso


def home_text(row):
    value = in_home(row)
    return "?" if value is None else f"{value:,.2f}" if value else ""


def table(trip, name, cols, config):
    """Editable table. The base frame stays fixed while the editor is on screen,
    and reloads from saved data after you leave and come back."""
    tag = f"{name}_{trip['id']}"
    base, ver = f"base_{tag}", f"ver_{tag}"
    computed = {}
    if "Location" in cols:
        computed["Map"] = lambda r: map_link(r["Location"])
        config = {**config, "Map": st.column_config.LinkColumn("Map", display_text="Open map", width="small")}
    if "Amount" in cols:
        computed[HOME] = home_text
        computed["Rate date"] = lambda r: nice_date(convert(r)[1])
        config = {**config, HOME: st.column_config.TextColumn(width="small"),
                  "Rate date": st.column_config.TextColumn(width="small")}

    def work_out(df, fn):
        return [fn(r) for r in df.to_dict("records")]

    def as_text(df):
        if "Date" in cols:
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce").dt.strftime("%Y-%m-%d").fillna("")
        return df

    if not on_screen(tag) or base not in st.session_state:
        df = pd.DataFrame(trip[name], columns=cols)
        for c in cols:
            if c in NUMBERS:
                df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0).astype(float)
            elif c == "Done":
                df[c] = df[c].fillna(False).astype(bool)
            else:
                df[c] = df[c].fillna("").astype(str)
        for col, fn in computed.items():
            df[col] = pd.Series(work_out(df, fn), index=df.index, dtype=str)
        if "Date" in cols:
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        st.session_state[base] = df
        st.session_state[ver] = st.session_state.get(ver, 0) + 1
    out = st.data_editor(st.session_state[base], key=f"ed_{tag}_{st.session_state[ver]}", num_rows="dynamic",
                         hide_index=True, width="stretch", column_config=config, disabled=list(computed))
    out = as_text(out.copy())
    for c in cols:
        if c != "Date":
            out[c] = out[c].fillna(False if c == "Done" else 0.0 if c in NUMBERS else "")
    trip[name] = out[cols].to_dict("records")
    for col, fn in computed.items():
        if work_out(out, fn) != out[col].fillna("").tolist():
            save()
            del st.session_state[base]  # redraw so the computed column is current
            st.rerun()
    return out[cols]


def upgrade(data):
    """Give contents saved by older versions a separate name and a pin list."""
    items = [c for t in data["trips"] for c in t["contents"]]
    items += [e["item"] for e in data["bin"] if e["kind"] == "content"]
    items += [c for e in data["bin"] if e["kind"] == "trip" for c in e["item"]["contents"]]
    for c in items:
        c.setdefault("name", c["topic"])
        c.setdefault("pins", [])
        c.setdefault("note", "")
        c.setdefault("status", "Idea")
    for t in data["trips"] + [e["item"] for e in data["bin"] if e["kind"] == "trip"]:
        t.setdefault("budget", [])
        t.setdefault("start", "")
        t.setdefault("end", "")
        t.setdefault("currency", "THB")
        for r in t["budget"]:
            if "Amount" not in r:
                actual, planned = r.pop("Actual", 0), r.pop("Planned", 0)
                r.update(Amount=actual or planned, Currency=t["currency"].strip().upper(), Date="")
    return data


ALIASES = {"time": "Time", "timeline": "Time", "section": "Section", "shot": "Shot",
           "voiceover": "Voice over", "script": "Voice over", "textoverlay": "Text overlay"}


def read_script(file):
    if file.name.lower().endswith(".xlsx"):
        df = pd.read_excel(file, dtype=str)
    else:
        df = pd.read_csv(file, dtype=str, encoding="utf-8-sig")
    df = df.rename(columns=lambda c: ALIASES.get(re.sub(r"[^a-z]", "", str(c).lower()), c))
    if not set(df.columns) & set(SCRIPT_COLS):
        raise ValueError("no matching column names")
    return df.reindex(columns=SCRIPT_COLS).fillna("").to_dict("records")


FOOTAGE_FILE_COLS = ["Format", "Done", "Footage", "Location"]


def to_csv(rows, cols):
    return pd.DataFrame(rows, columns=cols).to_csv(index=False).encode("utf-8-sig")


def footage_rows(content):
    return [{"Format": side.title(), **row} for side in ("vertical", "horizontal") for row in content[side]]


def read_footage(file):
    """Return {side: rows} for each format found in the file."""
    reader = pd.read_excel if file.name.lower().endswith(".xlsx") else pd.read_csv
    df = reader(file, dtype=str).fillna("")
    df = df.rename(columns=lambda c: str(c).replace("\ufeff", "").strip().title())
    if not {"Format", "Footage"} <= set(df.columns):
        raise ValueError("the file needs Format and Footage columns")
    found = {}
    for row in df.to_dict("records"):
        if not row["Footage"].strip():
            continue
        side = {"v": "vertical", "h": "horizontal"}.get(row["Format"].strip().lower()[:1])
        if not side:
            raise ValueError(f"Format must be Vertical or Horizontal, not '{row['Format']}'")
        done = str(row.get("Done", "")).strip().lower() in ("true", "1", "yes", "x")
        found.setdefault(side, []).append(
            {"Done": done, "Footage": row["Footage"], "Location": str(row.get("Location", ""))})
    if not found:
        raise ValueError("no footage rows are filled in")
    return found


def ai_prompt(content, kind, cols):
    return "\n".join([
        f"Fill in the attached CSV with the {kind} for a short travel video.",
        f"Topic: {content['topic'] or content['name']}",
        f"Hook: {content['hook'] or '(suggest one)'}",
        f"Travel plan: {parent['plan'] or '(none given)'}",
        f"Keep these column names exactly: {', '.join(cols)}.",
        "Add rows as needed and reply with CSV only, quoting any text that contains commas."])


@st.dialog("Prompt for another AI")
def prompt_dialog(text):
    st.caption("Copy this and send it with the template.")
    st.code(text, language=None, wrap_lines=True)


@st.dialog("Import CSV or Excel")
def import_dialog(content, reader, keys):
    """reader returns the fields to replace; keys are the tables to redraw."""
    up = st.file_uploader("This replaces the matching rows", type=["csv", "xlsx"])
    if up and st.button("Replace rows", type="primary"):
        try:
            content.update(reader(up))
            for k in keys:
                st.session_state.pop(f"base_{k}_{content['id']}", None)
            save()
            st.rerun()
        except Exception as err:
            st.error(f"Couldn't read that file: {err}")


def toolbar(name, content, export, template, prompt, reader, keys, whole=False):
    """Icon buttons, right aligned. Hover an icon to see what it does."""
    with st.container(key=f"tools_{name}_{content['id']}", horizontal=True,
                      horizontal_alignment="right", gap=None):
        st.download_button("", export, f"{name}_{content['id']}.csv", "text/csv",
                           icon=":material/download:", help="Export CSV", key=f"exp_{name}_{content['id']}")
        if whole:
            st.download_button("", json.dumps(content, ensure_ascii=False, indent=2),
                               f"content_{content['id']}.json", "application/json",
                               icon=":material/inventory_2:", help="Export whole content",
                               key=f"all_{content['id']}")
        st.download_button("", template, f"{name}_template_{content['id']}.csv", "text/csv",
                           icon=":material/description:", help="Template", key=f"tpl_{name}_{content['id']}")
        if st.button("", icon=":material/smart_toy:", help="Prompt for another AI", key=f"pr_{name}_{content['id']}"):
            prompt_dialog(prompt)
        if st.button("", icon=":material/upload:", help="Import CSV or Excel", key=f"im_{name}_{content['id']}"):
            import_dialog(content, reader, keys)


def footage_files(content):
    rows = footage_rows(content)
    blank = [{"Format": f, "Done": False} for f in ("Vertical", "Horizontal") for _ in range(3)]
    toolbar("footage", content, to_csv(rows, FOOTAGE_FILE_COLS), to_csv(rows or blank, FOOTAGE_FILE_COLS),
            ai_prompt(content, "footage list (Format is Vertical or Horizontal)", FOOTAGE_FILE_COLS),
            read_footage, ["vertical", "horizontal"])


def read_content(file):
    raw = json.loads(file.getvalue().decode("utf-8-sig"))
    c = new_content(str(raw.get("topic", "")))
    c["name"] = str(raw.get("name") or c["topic"] or "Imported content")
    c["hook"] = str(raw.get("hook", ""))
    c["note"] = str(raw.get("note", ""))
    c["status"] = raw.get("status") if raw.get("status") in STATUS else "Idea"
    c["script"] = [{k: str(r.get(k, "")) for k in SCRIPT_COLS} for r in raw.get("script", [])]
    for side in ("vertical", "horizontal"):
        c[side] = [{"Done": bool(r.get("Done")), "Footage": str(r.get("Footage", "")), "Location": str(r.get("Location", ""))} for r in raw.get(side, [])]
    c["refs"] = [{"id": uid(), "title": str(r.get("title", "")), "url": clean_url(str(r["url"]))}
                 for r in raw.get("refs", [])]
    c["pins"] = [{"id": uid(), "name": str(p["name"]), "lat": float(p["lat"]), "lng": float(p["lng"])}
                 for p in raw.get("pins", [])]
    return c


@st.cache_data(show_spinner=False)
def read_key(path, modified):
    """Cached until api.json is edited. Accepts a bare key, a quoted key,
    or an object such as {"GOOGLE_MAPS_API_KEY": "..."}."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeError):
        return ""
    try:
        raw = json.loads(text)
    except ValueError:
        raw = text
    if isinstance(raw, dict):
        raw = raw.get("GOOGLE_MAPS_API_KEY") or (next(iter(raw.values())) if len(raw) == 1 else "")
    key = str(raw).strip().strip("\"'")
    return key if re.fullmatch(r"[A-Za-z0-9_.\-]+", key) else ""


def secret(name):
    try:
        return str(st.secrets[name]).strip()
    except (KeyError, FileNotFoundError):
        return ""


def require_password():
    user, password = secret("APP_USERNAME"), secret("APP_PASSWORD")
    if not password:
        if secret("GITHUB_TOKEN"):  # never expose synced data without a login
            st.error("Add APP_PASSWORD to Secrets to use synced storage.")
            st.stop()
        return
    if st.session_state.get("signed_in"):
        return
    with st.form("sign_in"):
        name = st.text_input("Username", autocomplete="username") if user else ""
        typed = st.text_input("Password", type="password", autocomplete="current-password")
        if st.form_submit_button("Sign in"):
            ok_name = not user or hmac.compare_digest(name.strip().encode(), user.encode())
            if hmac.compare_digest(typed.encode(), password.encode()) and ok_name:
                st.session_state.signed_in = True
                st.rerun()
            time.sleep(1)  # slows down guessing
            st.error("Wrong username or password.")
    st.stop()


def maps_key():
    """Key used by the map in the browser."""
    if secret("GOOGLE_MAPS_API_KEY"):
        return secret("GOOGLE_MAPS_API_KEY")
    path = Path(__file__).with_name("api.json")
    return read_key(str(path), path.stat().st_mtime) if path.exists() else ""


@st.cache_data(ttl=30 * 24 * 3600, max_entries=500, show_spinner="Finding the place...")
def geocode(query, _key):
    """One billed request per new place name. Errors are not cached, so retries work."""
    url = "https://maps.googleapis.com/maps/api/geocode/json?" + urllib.parse.urlencode({"address": query, "key": _key})
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            res = json.load(r)
    except OSError:
        raise ValueError("Couldn't reach Google Maps. Check your connection.")
    if res["status"] != "OK":
        raise ValueError(f"Google couldn't find it ({res['status']}). Try a fuller name, and check the Geocoding API is on.")
    spot = res["results"][0]["geometry"]["location"]
    return spot["lat"], spot["lng"]


def locate(query, key):
    """Return (lat, lng) from typed coordinates, or look the place up with Google Geocoding."""
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", query)
    if m:
        lat, lng = float(m[1]), float(m[2])
        if abs(lat) > 90 or abs(lng) > 180:
            raise ValueError("Those coordinates are out of range.")
        return lat, lng
    if not key:
        raise ValueError("Add a Google Maps API key to search by name, or type: lat, lng")
    return geocode(" ".join(query.split()).lower(), secret("GOOGLE_GEOCODING_API_KEY") or key)


MAP_HTML = """<div id="map" style="height:420px;border-radius:6px"></div>
<script>
const pins = __PINS__;
async function init() {
  const {Map, InfoWindow} = await google.maps.importLibrary("maps");
  const {AdvancedMarkerElement, PinElement} = await google.maps.importLibrary("marker");
  const map = new Map(document.getElementById("map"), {mapId: "DEMO_MAP_ID", center: pins[0], zoom: 15});
  const bounds = new google.maps.LatLngBounds(), info = new InfoWindow();
  pins.forEach((p, i) => {
    const pin = new PinElement({glyphText: String(i + 1), background: "#1F5C73", borderColor: "#fff", glyphColor: "#fff"});
    const marker = new AdvancedMarkerElement({map, position: p, title: p.name, gmpClickable: true});
    marker.append(pin);
    marker.addEventListener("gmp-click", () => {
      const label = document.createElement("div");
      label.textContent = p.name;
      info.setContent(label);
      info.open({map, anchor: marker});
    });
    bounds.extend(p);
  });
  if (pins.length > 1) map.fitBounds(bounds);
}
</script>
<script async src="https://maps.googleapis.com/maps/api/js?key=__KEY__&loading=async&callback=init"></script>"""


def pin_section(content, readonly=False):
    st.subheader("Shooting locations")
    key = maps_key()
    if not readonly:
        with st.form(f"pin_{content['id']}", clear_on_submit=False, border=False):
            a, b = st.columns([2, 3])
            label = a.text_input("Pin name", placeholder="Basketball court view")
            query = b.text_input("Place or coordinates", placeholder="Place name, or 22.2819, 114.1282")
            if st.form_submit_button("Add pin"):
                try:
                    if not query.strip():
                        raise ValueError("Type a place or coordinates first.")
                    lat, lng = locate(query, key)
                    content["pins"].append({"id": uid(), "name": label.strip() or query.strip(), "lat": lat, "lng": lng})
                    save()
                except ValueError as err:
                    st.warning(str(err))
    pins = content["pins"]
    if not readonly and st.button("Pin locations from the footage lists", key=f"pinall_{content['id']}"):
        done, failed = {p["name"].strip().lower() for p in pins}, []
        for row in content["vertical"] + content["horizontal"]:
            place = str(row.get("Location") or "").strip()
            if not place or place.lower() in done:
                continue
            try:
                lat, lng = locate(place, key)
                pins.append({"id": uid(), "name": place, "lat": lat, "lng": lng})
                done.add(place.lower())
            except ValueError as err:
                failed.append(f"{place}: {err}")
        save()
        for message in failed:
            st.warning(message)
    if not pins:
        st.caption("No pins yet.")
        return
    use_google = bool(key) and st.toggle("Show Google map", key=f"gmap_{content['id']}",
                                         help="Each map load counts toward your Google quota")
    if use_google:
        safe = json.dumps(pins).replace("<", "\\u003c")
        page = MAP_HTML.replace("__PINS__", safe).replace("__KEY__", urllib.parse.quote(key))
        if hasattr(st, "iframe"):
            st.iframe(page, height=430)
        else:  # older Streamlit versions
            components.html(page, height=430)
    elif not key:
        st.info("Add your key to api.json to show Google Maps. A basic map is shown for now.")
        st.map(pd.DataFrame(pins), latitude="lat", longitude="lng")
    for i, p in enumerate(pins, 1):
        a, b, c = st.columns([5, 2, 1])
        a.write(f"{i}. {p['name']}")
        b.link_button("Open in Google Maps", f"https://www.google.com/maps/search/?api=1&query={p['lat']},{p['lng']}")
        if not readonly and c.button("Remove", key=f"unpin_{p['id']}", type="tertiary"):
            pins.remove(p)
            save()
            st.rerun()


require_password()
if secret("GITHUB_TOKEN"):
    sync()

if "data" not in st.session_state:
    try:
        st.session_state.data = upgrade(migrate(json.loads(DB.read_text(encoding="utf-8"))))
    except FileNotFoundError:
        st.session_state.data = upgrade(sample_data())
    except json.JSONDecodeError:
        st.error(f"{DB.name} is damaged. Fix or rename it, then reload.")
        st.stop()
data = upgrade(st.session_state.data)
trips, trash = data["trips"], data["bin"]


def add_trip():
    st.session_state.page = None
    trips.append(new_trip())
    st.session_state.trip = trips[-1]["id"]
    st.session_state.content = None
    save()


def add_content(trip):
    c = new_content()
    trip["contents"].append(c)
    open_item(trip["id"], c["id"])
    save()


def open_item(trip_id, content_id):
    st.session_state.page = None
    st.session_state.trip, st.session_state.content = trip_id, content_id


def throw_away(kind, item, parent):
    (trips if kind == "trip" else parent["contents"]).remove(item)
    trash.append({"kind": kind, "item": item, "parent": parent["id"] if parent else None})
    st.session_state.content = None
    save()


def restore(entry):
    trash.remove(entry)
    if entry["kind"] == "trip":
        trips.append(entry["item"])
    else:
        home = next((t for t in trips if t["id"] == entry["parent"]), None)
        if home is None:
            home = new_trip("Restored")
            trips.append(home)
        home["contents"].append(entry["item"])
    save()


def forget(entry=None):
    if entry:
        trash.remove(entry)
    else:
        trash.clear()
    save()


@st.dialog("Recycle bin")
def bin_dialog():
    if not trash:
        st.caption("Nothing here.")
        return
    for e in list(trash):
        item = e["item"]
        a, b, c = st.columns([6, 1, 1], vertical_alignment="center")
        a.write(f"{e['kind'].title()}: {item.get('name') or item.get('topic') or 'Untitled'}")
        if b.button("", icon=":material/restore_from_trash:", help="Restore", key=f"res_{item['id']}"):
            restore(e)
            st.rerun()
        c.button("", icon=":material/delete_forever:", help="Delete forever", key=f"del_{item['id']}",
                 on_click=forget, args=(e,))
    if st.checkbox("I want to delete everything in the bin"):
        if st.button("Empty bin", type="primary"):
            forget()
            st.rerun()


def expense_list(rows):
    """Read-only list with a transparent background and hairline rows."""
    heads = ["Date", "Category", "Item", "Amount", HOME, "Rate date"]
    right = {"Amount", HOME}
    cell = lambda tag, h, v: (f"<{tag} style='padding:.45rem .6rem;border-bottom:1px solid #8883;"
                              f"text-align:{'right' if h in right else 'left'}'>{html.escape(v)}</{tag}>")
    body = ""
    for r in rows:
        values = [nice_date(str(r.get("Date") or "")), str(r.get("Category") or ""), str(r.get("Item") or ""),
                  f"{float(r.get('Amount') or 0):,.2f} {r.get('Currency') or HOME}", home_text(r),
                  nice_date(convert(r)[1])]
        body += "<tr>" + "".join(cell("td", h, v) for h, v in zip(heads, values)) + "</tr>"
    head = "".join(cell("th", h, h) for h in heads)
    st.html(f"<div style='overflow-x:auto'><table style='width:100%;border-collapse:collapse;"
            f"background:transparent'><tr>{head}</tr>{body}</table></div>")


def date_row(trip):
    """Start and end date of the trip, kept in order."""
    keys = {side: f"{side}_{trip['id']}" for side in ("start", "end")}
    for side, key in keys.items():
        if not on_screen(key) or key not in st.session_state:
            st.session_state[key] = dt.date.fromisoformat(trip[side]) if trip[side] else None

    def changed(side):
        value = st.session_state[keys[side]]
        trip[side] = value.isoformat() if value else ""
        other = "end" if side == "start" else "start"
        backwards = trip["start"] and trip["end"] and trip["end"] < trip["start"]
        if backwards or (side == "start" and value and not trip["end"]):
            trip[other] = trip[side]
            st.session_state[keys[other]] = value
        save()

    for col, (side, label) in zip(st.columns(2), [("start", "Start date"), ("end", "End date")]):
        col.date_input(label, key=keys[side], format="DD/MM/YYYY", on_change=changed, args=(side,))


def trip_dates(t):
    if not t["start"]:
        return "No date"
    start, end = nice_date(t["start"]), nice_date(t["end"] or t["start"])
    return start if start == end else f"{start} - {end}"


def trip_when(t):
    if not t["start"]:
        return ""
    today = dt.date.today()
    start, end = dt.date.fromisoformat(t["start"]), dt.date.fromisoformat(t["end"] or t["start"])
    if today > end:
        return "Past"
    if today >= start:
        return "On trip"
    days = (start - today).days
    return "Tomorrow" if days == 1 else f"In {days} days"


def wanderlog_link(trip):
    """A quiet link once saved; the input box shows only while adding or editing."""
    editing, box = f"edit_link_{trip['id']}", f"wanderlog_{trip['id']}"
    url = trip["wanderlog"].strip()
    if url and not st.session_state.get(editing):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.link_button("Wanderlog", clean_url(url), icon=":material/map:", type="tertiary")
            st.button("", icon=":material/edit:", help="Change link", type="tertiary", key=f"link_{trip['id']}",
                      on_click=st.session_state.__setitem__, args=(editing, True))
        return

    def done():
        trip["wanderlog"] = st.session_state[box].strip()
        st.session_state[editing] = False
        save()

    with st.form(f"link_form_{trip['id']}", border=False):
        st.text_input("Wanderlog link", value=trip["wanderlog"], key=box, placeholder="Paste your trip link")
        st.form_submit_button("Save link", on_click=done)


def budget_section(trip):
    editing = f"edit_budget_{trip['id']}"
    flip = st.session_state.__setitem__
    if st.session_state.get(editing):
        df = table(trip, "budget", BUDGET_COLS, {
            "Date": st.column_config.DateColumn(format="D MMM YYYY", width="small"),
            "Category": st.column_config.SelectboxColumn(options=CATEGORIES, default="Other", width="small"),
            "Item": st.column_config.TextColumn(width="large"),
            "Amount": st.column_config.NumberColumn(min_value=0.0, format="%.2f", default=0.0, width="small"),
            "Currency": st.column_config.SelectboxColumn(options=CURRENCIES, default=HOME, width="small")})
        st.button("Done", icon=":material/check:", key=f"done_{trip['id']}", on_click=flip, args=(editing, False))
    else:
        df = pd.DataFrame(trip["budget"], columns=BUDGET_COLS).fillna({"Amount": 0}).fillna("")
        if trip["budget"]:
            expense_list(df.to_dict("records"))
        else:
            st.caption("No expenses yet.")
        st.button("Edit expenses", icon=":material/edit:", key=f"editb_{trip['id']}",
                  on_click=flip, args=(editing, True))
    totals, by_currency, missing = {}, {}, False
    for row in df.to_dict("records"):
        value, used = convert(row)
        amount = float(row["Amount"] or 0)
        if not amount:
            continue
        entry = by_currency.setdefault(row["Currency"] or HOME, {"amount": 0, "thb": 0, "dates": set(), "missing": False})
        entry["amount"] += amount
        if value is None:
            missing = entry["missing"] = True
            continue
        entry["thb"] += value
        if used:
            entry["dates"].add(used)
        category = row["Category"] or "Other"
        totals[category] = totals.get(category, 0) + value
    def figures(items):
        """Plain label and number pairs, four to a row."""
        for i in range(0, len(items), 4):
            for col, (label, value) in zip(st.columns(4), items[i:i + 4]):
                col.metric(label, f"{value:,.2f}")

    figures([(f"Total ({HOME})", sum(totals.values()))]
            + [(f"Total ({k})", v["amount"]) for k, v in by_currency.items() if k != HOME])
    if totals:
        st.subheader("By category")
        figures([(f"{k} ({HOME})", v) for k, v in sorted(totals.items(), key=lambda x: -x[1])])
    if missing:
        st.warning("Some rates couldn't be fetched (marked ?), so they aren't in the total.")
    st.caption("Daily reference rates from frankfurter.dev. Blank and future dates use the latest rate.")


@st.dialog("Restore a backup")
def restore_dialog():
    st.caption("This replaces everything with the contents of your trips.json backup.")
    up = st.file_uploader("Backup file", type="json")
    if up and st.button("Replace everything", type="primary"):
        try:
            new = upgrade(migrate(json.loads(up.getvalue().decode("utf-8-sig"))))
            if not all(t["id"] and isinstance(t["contents"], list) and "name" in t for t in new["trips"]):
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError):
            st.error("That isn't a backup from this app.")
            return
        st.session_state.data = new
        for k in ("seen", "saved", "trip", "content", "page"):
            st.session_state.pop(k, None)
        save()
        st.rerun()


def show_summary():
    contents = [(t, c) for t in trips for c in t["contents"]]
    counts = {name: sum(c["status"] == name for _, c in contents) for name in STATUS}
    shots = [r for _, c in contents for r in c["vertical"] + c["horizontal"]]
    captured = sum(bool(r.get("Done")) for r in shots)
    st.title("Summary")
    a, b, c = st.columns(3)
    a.metric("Trips", len(trips), border=True)
    b.metric("Contents", len(contents), border=True)
    c.metric("Footage captured", f"{captured} / {len(shots)}", border=True)
    for col, (name, color) in zip(st.columns(len(STATUS)), STATUS.items()):
        col.metric(f":{color}[●] {name}", counts[name])
    total = len(contents)
    st.progress(counts["Done"] / total if total else 0.0, text=f"{counts['Done']} of {total} contents done")
    if not trips:
        return
    by_date = sorted(trips, key=lambda t: t["start"] or "9999")
    coming = [t for t in by_date if trip_when(t) not in ("", "Past")]
    if coming:
        st.info(f"Next trip: **{coming[0]['name'] or 'Untitled trip'}**, {trip_dates(coming[0])} ({trip_when(coming[0]).lower()})")
    st.subheader("By trip")
    rows = []
    for t in by_date:
        n = len(t["contents"])
        row = {"Trip": t["name"] or "Untitled trip", "Dates": trip_dates(t), "When": trip_when(t), "Contents": n}
        row.update({name: sum(c["status"] == name for c in t["contents"]) for name in STATUS})
        row[f"Spent ({HOME})"] = round(sum(in_home(r) or 0 for r in t["budget"]), 2)
        row["Progress"] = round(100 * row["Done"] / n) if n else 0
        rows.append(row)
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config={
        "Progress": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d%%")})
    todo = [{"Trip": t["name"], "Dates": trip_dates(t), "Content": c["name"], "Status": c["status"],
             "Footage": f"{sum(bool(r.get('Done')) for r in c['vertical'] + c['horizontal'])} / "
                        f"{len(c['vertical']) + len(c['horizontal'])}"}
            for t, c in sorted(contents, key=lambda x: x[0]["start"] or "9999") if c["status"] != "Done"]
    if todo:
        st.subheader("Still to do")
        st.dataframe(pd.DataFrame(todo), hide_index=True, width="stretch")


if trips and st.session_state.get("trip") not in [t["id"] for t in trips]:
    open_item(trips[0]["id"], None)

FILTERS = ["All", *STATUS]


def move(items, i, step):
    items[i], items[i + step] = items[i + step], items[i]
    save()


def arrows(items, i, item_id, column_up, column_down):
    column_up.button("", icon=":material/keyboard_arrow_up:", help="Move up", key=f"up_{item_id}",
                     type="tertiary", disabled=i == 0, on_click=move, args=(items, i, -1))
    column_down.button("", icon=":material/keyboard_arrow_down:", help="Move down", key=f"down_{item_id}",
                       type="tertiary", disabled=i == len(items) - 1, on_click=move, args=(items, i, 1))


def drag_trips():
    """Drag trips into a new order. Numbers keep identical names apart."""
    labels = {}
    for t in trips:
        label = base = t["name"] or "Untitled trip"
        n = 2
        while label in labels:
            label, n = f"{base} ({n})", n + 1
        labels[label] = t
    order = list(labels)
    style = """.sortable-component {padding:0; border:0; background:transparent}
    .sortable-item, .sortable-item:hover {background:transparent; color:#18242B; border-bottom:1px solid #8883;
    border-radius:0; padding:.45rem .2rem; margin:0; width:100%; cursor:grab; text-align:left}"""
    result = sort_items(order, direction="vertical", custom_style=style,
                        key="drag_" + "|".join(t["id"] for t in trips))
    if result != order:
        trips[:] = [labels[x] for x in result]
        save()
        st.rerun()


def arrange_list():
    st.caption("Drag a trip, or use the arrows.")
    drag_trips()
    for i, t in enumerate(trips):
        with st.container(key=f"row_arr_{t['id']}"):
            name, up, down = st.columns([6, 1, 1], vertical_alignment="center")
        name.markdown(f"**{t['name'] or 'Untitled trip'}**")
        arrows(trips, i, t["id"], up, down)


def undo():
    state = st.session_state
    if state.get("history"):
        state.data = json.loads(state.history.pop())
        state.seen = {}
        write()


def copy_content(content):
    st.session_state.clip = json.dumps(content, ensure_ascii=False)
    st.toast("Content copied. Open a trip and paste it.")


def paste_content(trip):
    content = json.loads(st.session_state.clip)
    content["id"], content["name"] = uid(), f"{content['name']} (copy)"
    for item in content["refs"] + content["pins"]:
        item["id"] = uid()
    trip["contents"].append(content)
    open_item(trip["id"], content["id"])
    save()


def text_block(label, text):
    """Read-only text card with a copy icon beside its heading."""
    if str(text).strip():
        with st.container(gap=None):  # heading sits right on its card
            with st.container(horizontal=True, vertical_alignment="center"):
                st.html(f"<div class='key-head'>{label}</div>", width="content")
                if st.button("", icon=":material/content_copy:", help=f"Copy {label.lower()}", key=f"copy_{label}",
                             type="tertiary"):
                    copy_dialog(text)
            st.html(text_card(text).replace("margin:.45rem 0;", "margin:0;"))


@st.dialog("Copy text")
def copy_dialog(text):
    st.caption("Tap the copy icon at the top right of the text.")
    st.code(text, language=None, wrap_lines=True)


@st.dialog("Import a content file")
def content_dialog(trip):
    up = st.file_uploader("Content file (.json)", type="json")
    if up and st.button("Import", type="primary"):
        try:
            c = read_content(up)
        except (ValueError, KeyError, TypeError, AttributeError):
            st.error("That isn't a content file exported from this app.")
            return
        trip["contents"].append(c)
        open_item(trip["id"], c["id"])
        save()
        st.rerun()


def read_only(trip, content):
    if content is None:
        st.title(trip["name"] or "Untitled trip")
        st.caption(trip_dates(trip))
        if trip["wanderlog"].strip():
            st.link_button("Wanderlog", clean_url(trip["wanderlog"]), icon=":material/map:", type="tertiary")
        plan_tab, budget_tab = st.tabs(["Travel plan", "Budget"])
        with plan_tab:
            st.html(format_plan(trip["plan"]))
            if trip["plan"]:
                if st.button("", icon=":material/content_copy:", help="Copy plan", key="copy_plan", type="tertiary"):
                    copy_dialog(trip["plan"])
        with budget_tab:
            st.metric(f"Total ({HOME})", f"{sum(in_home(r) or 0 for r in trip['budget']):,.2f}")
            if trip["budget"]:
                expense_list(trip["budget"])
        return
    st.caption(f"{trip['name']} · :{STATUS[content['status']]}[●] {content['status']}")
    st.title(content["name"] or "Untitled content")
    planning, footage, refs = st.tabs(["Planning", "Footage", "References"])
    with planning:
        for label, key in (("Topic", "topic"), ("Hook", "hook"), ("Note", "note")):
            text_block(label, content[key])
        if content["script"]:
            with st.container(gap=None):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.html("<div class='key-head'>Timeline &amp; Script</div>", width="content")
                    if st.button("", icon=":material/content_copy:", help="Copy script", key="copy_script",
                                 type="tertiary"):
                        copy_dialog("\n".join("\t".join(str(r.get(k, "")) for k in SCRIPT_COLS)
                                              for r in content["script"]))
                st.dataframe(pd.DataFrame(content["script"], columns=SCRIPT_COLS).fillna(""),
                             hide_index=True, width="stretch")
    with footage:
        show = st.segmented_control("Show", ["All", "Vertical", "Horizontal"], default="All",
                                    key=f"vshow_{content['id']}") or "All"
        for side, label, shape in (("vertical", "Vertical 9:16", "v"), ("horizontal", "Horizontal 16:9", "h")):
            if show not in ("All", side.title()):
                continue
            st.markdown(f"<h3><span class='frame {shape}'></span>{label}</h3>", unsafe_allow_html=True)
            progress = st.empty()
            tag = f"vf_{side}_{content['id']}"
            if not on_screen(tag) or tag not in st.session_state:
                df = pd.DataFrame(content[side], columns=SHOT_COLS).fillna({"Done": False}).fillna("")
                df["Done"] = df["Done"].astype(bool)
                df["Map"] = df["Location"].map(map_link)
                st.session_state[tag] = df
                st.session_state[f"ver_{tag}"] = st.session_state.get(f"ver_{tag}", 0) + 1
            out = st.data_editor(st.session_state[tag], key=f"ed_{tag}_{st.session_state[f'ver_{tag}']}",
                                 hide_index=True, width="stretch", disabled=["Footage", "Location", "Map"],
                                 column_config={"Done": st.column_config.CheckboxColumn(width="small"),
                                                "Footage": st.column_config.TextColumn(width="large"),
                                                "Map": st.column_config.LinkColumn("Map", display_text="Open map")})
            ticks = [bool(x) for x in out["Done"]]
            if ticks != [bool(r.get("Done")) for r in content[side]]:
                for row, done in zip(content[side], ticks):
                    row["Done"] = done
                save()
            progress.progress(sum(ticks) / len(ticks) if ticks else 0.0, text=f"{sum(ticks)} of {len(ticks)} captured")
        pin_section(content, readonly=True)
    with refs:
        for i, ref in enumerate(content["refs"], 1):
            st.link_button(ref["title"] or f"Reference {i}", ref["url"], type="tertiary")


viewing = st.session_state.get("viewing", True)  # opens locked, so a stray tap can't edit

with st.sidebar:
    st.header("Trips", anchor=False,
              help="  \n".join(f":{color}[●] {label}" for label, color in STATUS.items()))
    arranging = st.session_state.get("arranging", False) and not viewing
    with st.container(key="row_side"):
        left, right = st.columns([3, 1], vertical_alignment="center")
    if not viewing:
        with left.container(horizontal=True):
            st.button("Add trip +", key="new_trip", type="tertiary", on_click=add_trip)
            st.button("", icon=":material/check:" if arranging else ":material/swap_vert:",
                      help="Finish arranging" if arranging else "Rearrange trips", key="arrange", type="tertiary",
                      on_click=st.session_state.__setitem__, args=("arranging", not arranging))
    wanted = "All"
    if not arranging:
        with right.container(horizontal=True, horizontal_alignment="right"):
            with st.popover("", icon=":material/filter_list:", help="Filter by progress", type="tertiary"):
                wanted = st.radio("Show", FILTERS, key="filter")
    if arranging:
        arrange_list()
    else:
        if wanted != "All":
            st.caption(f"Showing: {wanted}")
        shown_any = False
        for t in trips:
            shown = [c for c in t["contents"] if wanted in ("All", c["status"])]
            if wanted != "All" and not shown:
                continue
            shown_any = True
            done = sum(c["status"] == "Done" for c in t["contents"])
            count = f"  ({done}/{len(t['contents'])} done)" if t["contents"] else ""
            with st.expander((t["name"] or "Untitled trip") + count,
                             expanded=wanted != "All" or t["id"] == st.session_state.get("trip")):
                st.button("Trip plan", key=f"plan_{t['id']}_nav", type="tertiary", icon=":material/map:",
                          on_click=open_item, args=(t["id"], None))
                for c in shown:
                    st.button(f":{STATUS[c['status']]}[●]\u2002{c['name'] or 'Untitled content'}",
                              help=c["status"], key=f"nav_{c['id']}", width="stretch",
                              type="primary" if c["id"] == st.session_state.get("content") else "secondary",
                              on_click=open_item, args=(t["id"], c["id"]))
                if not viewing:
                    st.button("Add content", key=f"add_{t['id']}", type="tertiary", icon=":material/add:",
                              on_click=add_content, args=(t,))
        if wanted != "All" and not shown_any:
            st.caption(f"Nothing is {wanted.lower()}.")
    st.divider()
    st.button("Summary", icon=":material/bar_chart:", type="tertiary",
              on_click=st.session_state.__setitem__, args=("page", "summary"))
    with st.container(horizontal=True):
        if not viewing and st.button("", icon=":material/delete:", help=f"Recycle bin ({len(trash)})", key="open_bin", type="tertiary"):
            bin_dialog()
        st.download_button("", json.dumps(data, ensure_ascii=False, indent=2), "trips.json",
                           "application/json", icon=":material/backup:", help="Back up everything", key="backup", type="tertiary")
        if not viewing and st.button("", icon=":material/settings_backup_restore:", help="Restore a backup", key="restore_backup",
                     type="tertiary"):
            restore_dialog()

current = next((t for t in trips if t["id"] == st.session_state.get("trip")), None)
opened = next((c for c in current["contents"] if c["id"] == st.session_state.get("content")), None) if current else None
with st.container(key="tools_top", horizontal=True, horizontal_alignment="right", gap=None):
    st.button("", icon=":material/edit:" if viewing else ":material/visibility:", key="mode",
              help="Edit" if viewing else "View only", on_click=st.session_state.__setitem__, args=("viewing", not viewing))
    st.button("", icon=":material/undo:", help="Undo", key="undo", on_click=undo,
              disabled=not st.session_state.get("history"))
    st.button("", icon=":material/content_copy:", help="Copy content", key="copy", on_click=copy_content,
              args=(opened,), disabled=opened is None)
    st.button("", icon=":material/content_paste:", help="Paste content into this trip", key="paste",
              on_click=paste_content, args=(current,),
              disabled=viewing or current is None or "clip" not in st.session_state)

if st.session_state.get("page") == "summary":
    show_summary()
    st.stop()

if not trips:
    st.title("No trips yet")
    st.write("Select **Add trip** in the sidebar to start planning.")
    st.stop()

parent = next(t for t in trips if t["id"] == st.session_state.trip)
trip = next((c for c in parent["contents"] if c["id"] == st.session_state.get("content")), None)

if viewing:
    read_only(parent, trip)
    st.stop()

if trip is None:
    title(parent, "Untitled trip")
    plan_tab, budget_tab = st.tabs(["Travel plan", "Budget"])
    with plan_tab:
        date_row(parent)
        plan_box(parent)
        wanderlog_link(parent)
        with st.container(horizontal=True):
            st.button("", icon=":material/note_add:", help="Add content", key="add_main", type="tertiary",
                      on_click=add_content, args=(parent,))
            if st.button("", icon=":material/upload_file:", help="Import a content file", key="import_main", type="tertiary"):
                content_dialog(parent)
            st.button("", icon=":material/delete:", help="Move trip to bin", key="bin_trip", type="tertiary",
                      on_click=throw_away, args=("trip", parent, None))
    with budget_tab:
        budget_section(parent)
    save()
    st.stop()

st.caption(parent["name"])
with st.container(key="head_row"):
    head, mark, side = st.columns([6, 2, 1], vertical_alignment="center")
with head:
    title(trip, "Untitled content")
status_key = f"status_{trip['id']}"
if not on_screen(status_key) or status_key not in st.session_state:
    st.session_state[status_key] = trip["status"]


def set_status():
    trip["status"] = st.session_state[status_key]
    save()


mark.selectbox("Status", list(STATUS), key=status_key, on_change=set_status,
               label_visibility="collapsed")
side.button("", icon=":material/delete:", help="Move to bin", key=f"bin_{trip['id']}",
            on_click=throw_away, args=("content", trip, parent))
script, footage, refs = st.tabs(["Planning", "Footage", "References"])

with script:
    with st.container(key="row_topic"):
        left, right = st.columns([1, 2], vertical_alignment="center")
    left.markdown("<p class='key-head'>Topic</p>", unsafe_allow_html=True)
    script_tools = right.empty()
    field(trip, "topic", "Topic", label_visibility="collapsed", placeholder="What is this video about?")
    st.markdown("<p class='key-head'>Hook</p>", unsafe_allow_html=True)
    field(trip, "hook", "Hook", area=True, height=90, label_visibility="collapsed", placeholder="The first line that stops the scroll")
    st.markdown("<p class='key-head'>Note</p>", unsafe_allow_html=True)
    field(trip, "note", "Note", area=True, height=120, label_visibility="collapsed",
          placeholder="Jot down ideas")
    st.subheader("Timeline, script and shots")
    st.caption("Click a cell to edit. Use the last row to add; select rows and press Delete to remove.")
    text = st.column_config.TextColumn
    df = table(trip, "script", SCRIPT_COLS, {
        "Time": text(width="small"), "Section": text(width="small"), "Shot": text(width="large"),
        "Voice over": text(width="large"), "Text overlay": text(width="medium")})
    skeleton = [{"Section": name} for name in ("Hook", "Intro", "Main", "Main", "Main", "Outro")]
    with script_tools.container():
        toolbar("script", trip, to_csv(trip["script"], SCRIPT_COLS),
                to_csv(trip["script"] or skeleton, SCRIPT_COLS),
                ai_prompt(trip, "timeline, shots, voice over and text overlay", SCRIPT_COLS),
                lambda f: {"script": read_script(f)}, ["script"], whole=True)

with footage:
    left, right = st.columns([2, 1], vertical_alignment="bottom")
    footage_tools = right.empty()
    show = left.segmented_control("Show", ["All", "Vertical", "Horizontal"], default="All",
                                key=f"show_{trip['id']}") or "All"
    for name, label, shape in [("vertical", "Vertical 9:16", "v"), ("horizontal", "Horizontal 16:9", "h")]:
        if show in ("All", name.title()):
            st.markdown(f"<h3><span class='frame {shape}'></span>{label}</h3>", unsafe_allow_html=True)
            progress = st.empty()
            df = table(trip, name, SHOT_COLS, {
                "Done": st.column_config.CheckboxColumn(width="small", default=False),
                "Footage": st.column_config.TextColumn(width="large"),
                "Location": st.column_config.TextColumn(width="medium")})
            total, done = len(df), int(df["Done"].sum())
            progress.progress(done / total if total else 0.0, text=f"{done} of {total} captured")

with footage:
    with footage_tools.container():
        footage_files(trip)
    pin_section(trip)

with refs:
    with st.form(f"add_ref_{trip['id']}", clear_on_submit=True, border=False):
        a, b = st.columns([2, 3])
        title = a.text_input("Name", placeholder="Transition idea")
        url = b.text_input("Video link", placeholder="YouTube, TikTok or Instagram URL")
        if st.form_submit_button("Add reference"):
            if url.strip():
                trip["refs"].append({"id": uuid.uuid4().hex[:8], "title": title.strip(), "url": clean_url(url)})
            else:
                st.warning("Paste a video link first.")
    if not trip["refs"]:
        st.caption("No references yet. Add a link above.")
    cols = st.columns(3)
    for i, ref in enumerate(trip["refs"]):
        with cols[i % 3].container(border=True):
            st.write(ref["title"] or f"Reference {i + 1}")
            if "youtube.com" in ref["url"] or "youtu.be" in ref["url"]:
                st.video(ref["url"])
            st.link_button("Watch video", ref["url"], width="stretch")
            if st.button("Remove", key=f"rm_{ref['id']}", type="tertiary"):
                trip["refs"].remove(ref)
                save()
                st.rerun()

save()
