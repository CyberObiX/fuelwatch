"""Web UI for FuelWatch (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8011
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
stations, prices, availability and queue lengths are fictional DEMO
data — this tool has no live fuel data and cannot tell you whether
a real station has fuel. Always check with the station before
driving there.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import FUEL_TYPES, find_stations, list_areas

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>FuelWatch — fuel station finder</title>
<style>
body {{ font-family: sans-serif; max-width: 720px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input, select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
li {{ margin-bottom: 0.5em; }}
table {{ border-collapse: collapse; margin-top: 1em; width: 100%; }}
th, td {{ border: 1px solid #999; padding: 0.4em 0.8em; text-align: left; }}
.demo {{ background: #fff3cd; border: 1px solid #d4a017; padding: 0.8em; }}
</style></head>
<body>
<h1>FuelWatch</h1>
<p>Find a filling station with fuel in stock, at a price you can see
up front, and with the shortest queue — so you don't queue for hours
at a station that has no fuel. Nothing you enter leaves this
computer.</p>
<p class="demo"><b>DEMO DATA WARNING:</b> every station, price,
availability and queue length on this page is <b>fictional</b>,
invented for demonstration only. There is no live source of filling
station stock, prices or queues, so this tool <b>cannot</b> tell you
whether a real station has fuel. Always check with the station
before driving there.</p>
<form method="post" action="/">
  <label>Area
    <input type="text" name="area" value="{area}"
      placeholder="e.g. Keffi (leave blank for all areas)"></label>
  <p><small>Areas in the DEMO list: {areas}.</small></p>
  <label>Fuel type
    <select name="fuel_type">
      <option value="" {any_sel}>Any fuel</option>
      <option value="PMS" {pms_sel}>Petrol (PMS)</option>
      <option value="AGO" {ago_sel}>Diesel (AGO)</option>
      <option value="DPK" {dpk_sel}>Kerosene (DPK)</option>
    </select></label>
  <button type="submit">Find fuel</button>
</form>
{result}
</body></html>
"""

RESULT_HTML = """<hr>
<h2>Results (DEMO data) — best first</h2>
{body}
"""

ROW_HTML = """<tr><td>{station}</td><td>{area}</td><td>{fuel}</td>
<td>&#8358;{price}/litre (DEMO)</td><td>{availability}</td>
<td>{queue}</td><td><b>{verdict}</b></td></tr>
"""


def _render_results(results) -> str:
    if not results:
        body = ("<p>No stations found in the DEMO list for that search. "
                "Try another area or fuel type.</p>")
        return RESULT_HTML.format(body=body)
    rows = "".join(
        ROW_HTML.format(
            station=html.escape(r.station),
            area=html.escape(r.area),
            fuel=html.escape(r.fuel_label),
            price=f"{r.price_per_litre:,}",
            availability=html.escape(r.availability_label),
            queue=html.escape(
                "No queue" if r.queue_minutes == 0
                else f"{r.queue_label} (~{r.queue_minutes} min)"),
            verdict=html.escape(r.verdict),
        )
        for r in results
    )
    body = (
        f"<p>{len(results)} result(s), ranked best-first: in stock "
        "before out of stock, shorter queue before longer queue.</p>"
        "<table><tr><th>Station (DEMO)</th><th>Area</th><th>Fuel</th>"
        "<th>Price</th><th>Availability</th><th>Queue</th>"
        "<th>Verdict</th></tr>"
        f"{rows}</table>"
        "<p><small>All prices, availability and queue lengths are "
        "fictional DEMO data. Check with the station before driving "
        "there.</small></p>"
    )
    return RESULT_HTML.format(body=body)


def _page(area: str = "", fuel_type: str = "", result: str = "") -> str:
    def sel(code: str) -> str:
        return "selected" if fuel_type == code else ""

    return FORM_HTML.format(
        area=html.escape(area),
        areas=html.escape(", ".join(list_areas())),
        any_sel=sel(""),
        pms_sel=sel("PMS"),
        ago_sel=sel("AGO"),
        dpk_sel=sel("DPK"),
        result=result,
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self._send(_page())

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        area = get("area")
        fuel_type = get("fuel_type")
        if fuel_type not in FUEL_TYPES:
            fuel_type = ""
        results = find_stations(area=area or None,
                                fuel_type=fuel_type or None)
        self._send(_page(area=area, fuel_type=fuel_type,
                         result=_render_results(results)))


def main() -> None:
    parser = argparse.ArgumentParser(description="FuelWatch web UI")
    parser.add_argument("--port", type=int, default=8011)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
