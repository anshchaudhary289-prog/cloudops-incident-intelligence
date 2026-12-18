"""AWS Lambda: CloudWatch alarm (via SNS) -> plain-language alert (via SNS).

Deploy: Lambda console -> create function (Python 3.12) -> paste this file
plus incident.py -> trigger: SNS topic that the CloudWatch alarm publishes
to -> env var ALERT_TOPIC_ARN = SNS topic your phone/email is subscribed to.
Without ALERT_TOPIC_ARN it just returns the formatted alert (safe to test).
"""
import json
import os

from incident import explain


def parse_alarm(event):
    """Extract (name, url, status_code, error) from an SNS-wrapped
    CloudWatch alarm, or from a direct test payload."""
    # Direct test payload: {"name": ..., "url": ..., "status_code": 503}
    if "Records" not in event:
        return (event.get("name", "Endpoint"), event.get("url", ""),
                event.get("status_code"), event.get("error"))
    record = event["Records"][0]
    raw = record.get("Sns", {}).get("Message", "{}")
    try:
        alarm = json.loads(raw)
    except json.JSONDecodeError:
        alarm = {"AlarmDescription": raw}
    name = alarm.get("AlarmName", "Endpoint")
    reason = alarm.get("NewStateReason", "")
    # Alarm description convention: "url=https://... status=503"
    desc = alarm.get("AlarmDescription", "") or ""
    url, status = "", None
    for part in desc.replace(",", " ").split():
        if part.startswith("url="):
            url = part[4:]
        elif part.startswith("status=") and part[7:].isdigit():
            status = int(part[7:])
    error = None if status else (reason or "alarm triggered")
    return name, url, status, error


def lambda_handler(event, context=None):
    name, url, status_code, error = parse_alarm(event)
    result = explain(name, url, status_code=status_code, error=error)
    topic = os.environ.get("ALERT_TOPIC_ARN")
    if topic:
        import boto3  # available in the Lambda runtime
        boto3.client("sns").publish(
            TopicArn=topic,
            Subject=f"🔴 {name} is DOWN — {result['title']}"[:100],
            Message=result["message"],
        )
        result["published_to"] = topic
    return {"statusCode": 200, "body": json.dumps(result)}
