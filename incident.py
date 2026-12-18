"""Plain-language incident explainer.

Turns a raw monitor result / CloudWatch alarm into: what broke, why it
probably happened, and the first fix to try. Rule-based on purpose: it
works with zero API keys and zero cost, and never hallucinates a cause.
An optional AI summary can be layered on later; this is the fallback
that always answers.
"""

RULES = [
    # (match_fn, title, likely_cause, first_fix)
    (lambda c, e: c is not None and c >= 500,
     "Server error (HTTP {code})",
     "Your server received the request but crashed or could not finish it. "
     "Most common: app crash, database connection failure, or a bad deploy.",
     "Check the app logs first (last 5 minutes), then restart the app service. "
     "If you deployed recently, roll back that deploy."),
    (lambda c, e: c in (401, 403),
     "Access blocked (HTTP {code})",
     "The server is up but refusing requests — auth, permissions, or a "
     "firewall / security-group rule changed.",
     "Check security groups and any recent permission or token changes. "
     "Confirm the health-check path is publicly reachable."),
    (lambda c, e: c == 404,
     "Page not found (HTTP 404)",
     "The server is up, but the monitored path does not exist — wrong URL, "
     "or the route was removed in a deploy.",
     "Open the URL yourself. If the site works, fix the monitored path "
     "(use /health). If not, check the latest deploy."),
    (lambda c, e: c is not None and 400 <= c < 500,
     "Client error (HTTP {code})",
     "The server is up but rejecting the request as invalid.",
     "Verify the monitored URL and method; check recent config changes."),
    (lambda c, e: e and ("timed out" in e.lower() or "timeout" in e.lower()),
     "No response (timeout)",
     "The server did not answer in time — overloaded, hung, or the "
     "instance is stopped / unreachable.",
     "Check the instance state in EC2 console, then CPU/memory in "
     "CloudWatch. Restart the app; reboot the instance only if it stays hung."),
    (lambda c, e: e and ("name or service not known" in e.lower()
                          or "nodename" in e.lower() or "getaddrinfo" in e.lower()),
     "DNS failure",
     "The domain name is not resolving — DNS record removed/changed, or "
     "the domain expired.",
     "Check the DNS A record points to your instance's current public IP. "
     "Elastic IP prevents this when instances restart."),
    (lambda c, e: e and ("connection refused" in e.lower()
                          or "errno 111" in e.lower() or "10061" in e),
     "Connection refused",
     "The machine is reachable but nothing is listening on that port — "
     "the app process is down.",
     "SSH in and check the service: systemctl status <app>, then restart it "
     "and read the last log lines."),
    (lambda c, e: e and ("certificate" in e.lower() or "ssl" in e.lower()
                          or "tls" in e.lower()),
     "TLS / certificate problem",
     "The HTTPS certificate is expired, mismatched, or broken.",
     "Check certificate expiry (ACM / certbot renew), then reload the "
     "web server."),
]


def explain(name, url, status_code=None, error=None, latency_ms=None):
    """Return a dict: title, cause, first_fix, severity, message (ready to send)."""
    for match, title, cause, fix in RULES:
        if match(status_code, error):
            t = title.format(code=status_code)
            break
    else:
        t = "Endpoint unreachable"
        cause = ("The monitor could not reach the endpoint. Raw error: "
                 f"{error or 'unknown'}")
        fix = ("Check the instance is running, the app service is up, and "
               "the security group allows the port.")
    severity = "critical" if (status_code is None or status_code >= 500) else "warning"
    message = (
        f"🔴 {name} is DOWN — {t}\n"
        f"URL: {url}\n"
        f"What it means: {cause}\n"
        f"First fix to try: {fix}"
    )
    if latency_ms is not None:
        message += f"\nResponse time before failure: {latency_ms} ms"
    return {"title": t, "cause": cause, "first_fix": fix,
            "severity": severity, "message": message}
