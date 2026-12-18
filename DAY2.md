# Day 2 (18 Dec) — CloudWatch → Lambda → SNS plain-language alert

## Already done + verified locally (no AWS, no card, ₹0)
- `incident.py` — raw failure → what broke + likely cause + first fix.
  Covers 5xx, 401/403, 404, other 4xx, timeout, DNS, connection refused,
  TLS, and an honest fallback. Rule-based: no API key, never invents a cause.
- `lambda_handler.py` — parses a CloudWatch alarm delivered via SNS
  (alarm description convention: `url=https://... status=503`), formats the
  alert, publishes to `ALERT_TOPIC_ARN` if set; without it, just returns the
  alert so it is safe to test.
- `test_incident.py` — **8/8 tests pass** (`python -m unittest test_incident -v`).

Sample output:
```
🔴 DairyTrack demo is DOWN — Server error (HTTP 503)
What it means: Your server received the request but crashed...
First fix to try: Check the app logs first (last 5 minutes), then restart...
```

## Deploy sequence (when Ansh says go — ~30-40 min together)
1. Push these 3 files to the repo (Day 2 commit) — needs his go.
2. AWS console: SNS topic `incident-alerts` → subscribe his email/phone → confirm.
3. Lambda (Python 3.12): upload `lambda_handler.py` + `incident.py`,
   env `ALERT_TOPIC_ARN` = topic ARN, test with the direct payload
   `{"name":"Shop","url":"https://s.example","status_code":503}` → alert arrives.
4. SNS topic `cloudwatch-alarms` → add as Lambda trigger.
5. CloudWatch alarm on the monitor metric (or EC2 status check) →
   action: publish to `cloudwatch-alarms`, description `url=... status=503`.
6. Forced-failure test: stop the app / point at a dead URL → plain-language
   alert on his phone = Day 2 done, and the demo-video money shot.

## The one decision that gates step 2+
Deploying needs his AWS account; claiming the $100 Winter Hacks credits
needs a card/UPI on that account. That decision is still his and unanswered
— do not re-ask cold. Raise it only when he sits down to deploy.
Lambda + SNS + CloudWatch alarms sit inside always-free tiers at this scale;
set a billing alert ($1) before creating anything.

## If no deploy today
The local demo still tells the story: run the monitor, add a dead endpoint,
show the explainer output. Submission needs it running on AWS, so deploy
must happen by 19 Dec to leave 20 Dec for video + submit.
