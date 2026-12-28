# FuelWatch

A small tool that shows fuel availability, price and queue length by
filling station — so a driver can see, before setting off, whether a
station has fuel and how long the queue is, instead of queueing for
hours at a station that has none.

## The problem

When fuel is scarce, drivers in Nigeria often queue for hours at a
station only to find it has run out — or join a long queue when a
station a few minutes away has fuel and no queue at all. The
information a driver needs is simple: which stations near me have
this fuel, at what price, and how long is the wait? This tool answers
exactly that, from a small built-in list, ranked best-first.

## What it does

| Feature | Detail |
| --- | --- |
| Search by area | Keffi, Abuja, Lafia, Makurdi, Nasarawa (the DEMO list) |
| Search by fuel type | PMS (petrol), AGO (diesel), DPK (kerosene) — codes or plain names |
| Availability | In stock / Low stock / Out of stock, per fuel type |
| Price | Price per litre in naira (fictional DEMO prices) |
| Queue | No queue / Short queue / Long queue, with an estimated wait in minutes (fictional DEMO estimates) |
| Ranking | Best first: in stock before low stock before out of stock, shorter queue before longer queue, cheaper before dearer when all else is equal |
| Verdict | A plain-language verdict per station: "Go now", "Short queue", "Low stock — hurry", "Out of stock — skip", and more |

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/fuelwatch.git
cd fuelwatch
```

## Run

**Command line — the built-in DEMO example (PMS in Keffi):**

```bash
python cli.py --example
```

**Command line — your own search:**

```bash
python cli.py --area Keffi --fuel PMS
python cli.py --fuel diesel
python cli.py --area Abuja
```

**Command line — interactive (prompts for area and fuel type):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --example --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8011
```

## Example

```bash
$ python cli.py --example

DEMO DATA: every station, price, availability and queue length shown
here is fictional, invented for demonstration. This tool has no live
fuel data and cannot tell you whether a real station has fuel.
Always check with the station before driving there.
Search: area: Keffi, fuel: PMS

2 result(s), best first:
================================================================
1. Unity Fuels (DEMO) — Keffi
   Petrol (PMS): ₦965/litre (DEMO price)
   In stock | Short queue (~10 min wait)
   Verdict: Short queue — worth going
2. Sunrise Energy Point (DEMO) — Keffi
   Petrol (PMS): ₦940/litre (DEMO price)
   Low stock | Short queue (~15 min wait)
   Verdict: Low stock — hurry, short queue
```

A station with no fuel is ranked last and marked plainly:

```bash
$ python cli.py --area Abuja --fuel PMS

1. Capital Gate Fuels (DEMO) — Abuja
   Petrol (PMS): ₦990/litre (DEMO price)
   In stock | No queue (no queue)
   Verdict: Go now — in stock, no queue
2. Green Horizon Fuels (DEMO) — Abuja
   Petrol (PMS): ₦1,010/litre (DEMO price)
   Out of stock | Long queue (~90 min wait)
   Verdict: Out of stock — skip
```

All station names, prices, availability and queue lengths in the
examples are fictional DEMO data. No real station brand, company or
organisation is named anywhere in this project.

## Project structure

```
fuelwatch/
├── checker.py             # search engine (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8011)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **There is no live station data source.** No public feed reports
  Nigerian filling stations' stock, prices or queue lengths, so this
  tool has nothing live to query. It cannot tell you a real
  station's stock.
- **All prices, availability and queue lengths are fictional DEMO
  data.** The ten stations, their prices and their queues were
  invented for this project so the search and ranking logic can be
  demonstrated and tested. A station shown as "in stock" here does
  not have fuel in real life — it does not exist.
- **It cannot tell you a real station's stock.** Always check with
  the station itself — by phone or in person — before driving there.
  Prices change daily and queues change by the hour; a snapshot from
  this tool would be out of date even if it were real.
- **It does not cover every area.** The DEMO list holds ten invented
  stations in five areas (Keffi, Abuja, Lafia, Makurdi, Nasarawa).
  A search for any other area returns no results, which means "not
  in this small demo list", not "no fuel there".
- **It does not know road conditions or distance.** The ranking is
  by stock, queue and price only — it cannot say which station is
  closest to you or quickest to reach.

## Notes and limits

- Fuel types are PMS (petrol), AGO (diesel) and DPK (kerosene).
  The CLI and web UI also accept the plain names "petrol",
  "diesel" and "kerosene".
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
