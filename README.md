# CloudOps Incident Intelligence

AWS Winter Hacks 2026 entry (solo). Small teams running websites on AWS get
woken up by raw CloudWatch alarms they cannot act on. This monitor watches
your endpoints and, when one goes down, sends a plain-language alert that
says what broke and the first fix to try.

## Run it (Day 1, local)

No installs needed — plain Python 3.10+:

```
python app.py
```

Open http://localhost:8000 — add an endpoint, watch its live UP/DOWN status,
HTTP code and latency. Status history is kept in `data.json`.

## Architecture (target)

```
Endpoints -> monitor (EC2) -> CloudWatch alarm -> Lambda (AI summary)
          -> SNS -> plain-language alert on your phone
Dashboard <- monitor API (status + history)
```

- Day 1 (17 Dec): local monitor + dashboard. ✅ this starter
- Day 2 (18 Dec): deploy to EC2, CloudWatch alarm -> Lambda -> SNS alert,
  forced-failure test.
- Day 3 (19 Dec): dashboard polish, writeup, demo video (<3 min).
- Day 4 (20 Dec): buffer + submit before midnight IST.
