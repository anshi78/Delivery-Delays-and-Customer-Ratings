"""Render dashboard/index.html locally with a stubbed dashboard runtime, so the
page can be checked (drawings run, no errors, nothing left empty) without the
artifact host.  Needs vendor/d3.min.js.

Usage: python -I scripts/build_harness.py  ->  dashboard/harness.html
"""
import io, json, os, re, sys

page = io.open("dashboard/index.html", encoding="utf-8").read()
style = page.split("<style>", 1)[1].split("</style>", 1)[0]
body = page.split("</style>", 1)[1].split("<script>", 1)[0]
script = re.search(r"<script>(.*)</script>", page, re.S).group(1)
csvs = {fn[:-4]: io.open("outputs/csv/" + fn, encoding="utf-8").read()
        for fn in os.listdir("outputs/csv") if fn.endswith(".csv")}
d3 = io.open("vendor/d3.min.js", encoding="utf-8").read()

import json as _json
LOOK = _json.load(io.open("dashboard/look.json", encoding="utf-8"))
MODE = (sys.argv[1] if len(sys.argv) > 1 else "light")
M = LOOK[MODE]

def tokens(m):
    """Map a dash/look palette onto the tokens the page uses."""
    c = m["charts"]
    return f""":root{{
--color-fg:{m['text']};--color-fg-muted:{m['muted']};--color-bg:{m['ground']};
--color-panel:{m['card']};--color-border-line:{m['border']};
--color-ok:{m['good']};--color-warn:{m['warning']};--color-bad:{m['bad']};
--font-anthropic-sans:system-ui;--font-anthropic-serif:Georgia,serif;
--cds-font-size-caption:12px;--cds-font-size-body:14px;--cds-font-size-heading:19px;
--cds-font-size-title:30px;--cds-font-weight-medium:500;
--cds-gap-xs:4px;--cds-gap-sm:8px;--cds-gap-md:14px;--cds-gap-lg:20px;--cds-gap-xl:30px;
--cds-pad-xs:4px;--cds-pad-sm:8px;--cds-pad-md:14px;--cds-pad-lg:20px;--cds-radius:8px;
--cds-chart-muted:{c[6]};--cds-chart-status-critical:{m['bad']};
--cds-chart-grid:{m['border']};--cds-chart-axis:{m['border']};
--cds-chart-reference:{m['muted']};--cds-text-secondary:{m['muted']};
--cds-surface-popover:{m['card']};--cds-border:{m['border']};
--cds-shadow-popover:0 2px 10px rgba(0,0,0,.3);}}
body{{font-family:system-ui;color:var(--color-fg);background:var(--color-bg);margin:0;padding:22px;}}
#dash-root{{max-width:1080px;margin:0 auto;}}
"""

TOKENS = tokens(M)

RUNTIME = """
const ERRORS = [];
window.addEventListener('error', e => ERRORS.push('window: ' + e.message));
const SOURCES = {}, CALCS = {}, DRAWS = [], ONDATA = [];
const DEFAULTS = {}, PARAMS = Object.assign({}, DEFAULTS);
function rerun() {
  ONDATA.forEach(f => { try { f(); } catch (e) { ERRORS.push('onData: ' + e.message); } });
  for (const [name, fn] of DRAWS) {
    document.querySelectorAll('[data-draw="' + name + '"]').forEach(el => {
      try { (typeof fn === 'function' ? fn : fn.update || (()=>{}))(el); }
      catch (e) { ERRORS.push('draw ' + name + ' (rerun): ' + e.message); }
    });
  }
}
for (const k in RAW) SOURCES[k] = d3.csvParse(RAW[k]);
window.dash = {
  colors: __CHARTS__,
  data(id) {
    if (CALCS[id]) {
      const c = CALCS[id];
      try { return {status:'ok', data: c.fn(...c.inputs.map(i => SOURCES[i] || [])), columns: []}; }
      catch (e) { ERRORS.push('calc ' + id + ': ' + e.message); return {status:'error', data:null}; }
    }
    if (!SOURCES[id]) { ERRORS.push('MISSING DATASET: ' + id); return {status:'missing', data:[]}; }
    return {status:'ok', data: SOURCES[id], columns: SOURCES[id].columns || []};
  },
  calc(id, spec) { CALCS[id] = spec; },
  draw(name, fn) { DRAWS.push([name, fn]); },
  onData(fn) { ONDATA.push(fn); fn(); },
  params: () => PARAMS,
  setParams(o) {
    for (const k in o) { if (o[k] === null || o[k] === undefined) delete PARAMS[k]; else PARAMS[k] = o[k]; }
    rerun();
  },
  resetParams() { for (const k in PARAMS) delete PARAMS[k]; Object.assign(PARAMS, DEFAULTS); rerun(); },
  setLink(){}, refresh(){},
};
"""

CHECKS = """
// The host runs drawings once the page is in place; wait a frame so the harness
// exercises the same path rather than measuring an unlaid-out page.
function runAll() {
const seen = new Set();
for (const [name, fn] of DRAWS) {
  seen.add(name);
  const els = document.querySelectorAll('[data-draw="' + name + '"]');
  if (!els.length) { ERRORS.push('NO ELEMENT for drawing: ' + name); continue; }
  els.forEach(el => {
    try { (typeof fn === 'function' ? fn : fn.update || (()=>{}))(el); }
    catch (e) { ERRORS.push('draw ' + name + ': ' + e.message); }
  });
}
document.querySelectorAll('[data-draw]').forEach(el => {
  const n = el.getAttribute('data-draw');
  if (!seen.has(n)) ERRORS.push('NO DRAWING REGISTERED for element: ' + n);
});
const EMPTY = [];
document.querySelectorAll('[data-draw]').forEach(el => {
  const t = (el.textContent || '').trim();
  if ((t === '' || t === '\\u2014') && !el.querySelector('svg,rect,td,dt,circle') &&
      !el.style.background) EMPTY.push(el.getAttribute('data-draw'));
});
// every marked field must name a real column of its dataset
const BADMARKS = [];
document.querySelectorAll('[data-source][data-field]').forEach(el => {
  const ids = el.getAttribute('data-source').split(/\\s+/);
  const f = el.getAttribute('data-field');
  const ok = ids.some(id => SOURCES[id] && SOURCES[id].columns.includes(f));
  if (!ok) BADMARKS.push(el.getAttribute('data-source') + '.' + f);
});
document.querySelectorAll('table[data-source]').forEach(t => {
  const id = t.getAttribute('data-source');
  t.querySelectorAll('th[data-field]').forEach(th => {
    const f = th.getAttribute('data-field');
    if (SOURCES[id] && !SOURCES[id].columns.includes(f)) BADMARKS.push(id + '.' + f);
  });
  const key = t.getAttribute('data-row-key');
  if (key && SOURCES[id] && !key.split(',').every(k => SOURCES[id].columns.includes(k)))
    BADMARKS.push(id + ' row-key ' + key);
});
window.__REPORT__ = {errors: ERRORS, empty: EMPTY, badMarks: BADMARKS,
  drawings: DRAWS.length, marks: document.querySelectorAll('[data-source]').length,
  chartWidths: Array.from(document.querySelectorAll('.ol-chart')).map(el => {
    const s = el.querySelector('svg');
    return {draw: el.getAttribute('data-draw'), box: el.clientWidth,
            viewBox: s ? s.getAttribute('viewBox') : null,
            scaled: s ? (el.clientWidth && Math.abs(parseFloat(s.getAttribute('viewBox').split(' ')[2]) - el.clientWidth) > 2) : null};
  })};
}
requestAnimationFrame(() => requestAnimationFrame(runAll));

// exercise filters: a real pair, a pair with no match, then clear
window.__TRY__ = function (steps) {
  const out = [];
  for (const st of steps) {
    const before = ERRORS.length;
    window.dash.setParams(st.params);
    const tb = document.querySelector('[data-draw="routeRows"]');
    const empty = document.querySelector('[data-draw="routeEmpty"]');
    const reset = document.querySelector('#route-reset');
    out.push({
      label: st.label,
      rows: tb ? tb.querySelectorAll('tr').length : null,
      firstRoute: tb && tb.querySelector('tr td') ? tb.querySelector('tr td').textContent : null,
      shown: document.querySelector('[data-draw="nShown"]').textContent,
      shownBad: document.querySelector('[data-draw="nShownBad"]').textContent,
      emptyShown: empty ? !empty.hidden : null,
      resetShown: reset ? !reset.hidden : null,
      newErrors: ERRORS.slice(before),
    });
  }
  return out;
};
"""

html = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\">\n<script>" + d3 + "</script>\n"
        "<style>" + TOKENS + style + "</style></head><body><div id=\"dash-root\">" + body +
        "</div>\n<script>\nconst RAW = " + json.dumps(csvs) + ";\n" + RUNTIME + script +
        CHECKS + "</script></body></html>")
html = html.replace("__CHARTS__", _json.dumps(M["charts"]))
out = "dashboard/harness.html" if MODE == "light" else "dashboard/harness_dark.html"
io.open(out, "w", encoding="utf-8").write(html)
print(f"{out} written ({MODE}):", len(html), "bytes,", len(csvs), "datasets")
