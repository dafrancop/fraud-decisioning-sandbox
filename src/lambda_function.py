import csv
import io
import json
import logging
import math
import os
import time
from urllib.parse import unquote_plus

import boto3
from boto3.dynamodb.conditions import Key

# Load rule configuration once per warm execution environment.
logger = logging.getLogger()
logger.setLevel("INFO")
REQUIRED = ("transaction_id", "amount_minor", "currency", "origin_country", "destination_country")
VALID_COUNTRIES = set(os.environ["VALID_COUNTRIES"].split(","))
VALID_CURRENCIES = set(os.environ["VALID_CURRENCIES"].split(","))

# Reuse the table connection across warm Lambda invocations.
velocity_table = boto3.resource("dynamodb").Table(os.environ["VELOCITY_TABLE"])

s3 = boto3.client("s3")

def respond(status, payload):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(payload)}

def reject_constant(value):
    raise ValueError(f"Invalid numeric constant: {value}")

def parse_body(event):
    try:
        body = json.loads(event["body"], parse_constant=reject_constant)
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        return None, respond(400, {"error_code": "INVALID_JSON"})
    if not isinstance(body, dict):
        return None, respond(400, {"error_code": "INVALID_BODY"})
    return body, None

def validate(body):
    # Reject incomplete messages before reading individual values.
    missing = [name for name in REQUIRED if name not in body]
    if missing:
        return respond(400, {"error_code": "MISSING_FIELDS", "missing_fields": missing})

    # Money is a positive finite integer in minor units.
    amount = body["amount_minor"]
    numeric = isinstance(amount, (int, float)) and not isinstance(amount, bool)
    if not numeric or not math.isfinite(amount) or not isinstance(amount, int) or amount <= 0:
        return respond(400, {"error_code": "INVALID_AMOUNT"})

    # Country values must be supported uppercase ISO 3166 alpha-2 codes.
    for field in ("origin_country", "destination_country"):
        value = body[field]
        if not isinstance(value, str) or value != value.upper() or value not in VALID_COUNTRIES:
            return respond(400, {"error_code": "INVALID_COUNTRY"})

    # Currency must be a supported uppercase ISO 4217 code.
    currency = body["currency"]
    if not isinstance(currency, str) or currency != currency.upper() or currency not in VALID_CURRENCIES:
        return respond(400, {"error_code": "INVALID_CURRENCY"})

    # card_id is optional, so older payloads stay valid.
    card_id = body.get("card_id")
    if card_id is not None and (not isinstance(card_id, str) or not card_id.strip()):
        return respond(400, {"error_code": "INVALID_CARD_ID"})
    return None

def record_velocity(body):
    # Requests without card_id never touch the velocity table.
    card_id = body.get("card_id")
    if not card_id:
        return False

    # Count this card's payments from the last 10 minutes, then store this one.
    now_ms = time.time_ns() // 1_000_000
    cutoff = f"{now_ms - 600000:013d}"
    recent = velocity_table.query(
        KeyConditionExpression=Key("card_id").eq(card_id) & Key("transaction_time").gte(cutoff),
        Select="COUNT",
        ConsistentRead=True,
    )
    velocity_table.put_item(Item={
        "card_id": card_id,
        "transaction_time": f"{now_ms:013d}#{body['transaction_id']}",
        "expire_at": (now_ms // 1000) + 600,
    })
    return recent["Count"] >= 3

def decide(body, velocity_exceeded):
    # Load both approved thresholds and the cross-border switch.
    review_threshold = int(os.environ["REVIEW_THRESHOLD_MINOR"])
    decline_threshold = int(os.environ["DECLINE_THRESHOLD_MINOR"])
    review_cross_border = os.environ["CROSS_BORDER_REVIEW"].lower() == "true"
    cross_border = body["origin_country"] != body["destination_country"]

    # Apply the most restrictive configured rule first.
    if review_cross_border and cross_border and body["amount_minor"] >= decline_threshold:
        return "DECLINE", "HIGH_VALUE_CROSS_BORDER", 95
    if velocity_exceeded:
        return "REVIEW", "VELOCITY_EXCEEDED", 78
    if body["amount_minor"] >= review_threshold or (review_cross_border and cross_border):
        return "REVIEW", "HIGH_VALUE_OR_CROSS_BORDER", 78
    return "APPROVE", "LOW_SIMULATED_RISK", 20


def evaluate_batch_row(row):
    # Reject incomplete rows before converting amount_minor.
    missing = [name for name in REQUIRED if not row.get(name)]
    if missing:
        return "ERROR", "MISSING_FIELDS"
    try:
        body = {**row, "amount_minor": int(row["amount_minor"])}
    except (TypeError, ValueError):
        return "ERROR", "INVALID_AMOUNT"
    # Reuse the online contract. Batch rows carry no card_id, so no velocity check.
    error = validate(body)
    if error:
        return "ERROR", json.loads(error["body"])["error_code"]
    decision, reason, _ = decide(body, False)
    return decision, reason

def process_batch(event):
    # Read the uploaded input object named by the S3 event.
    record = event["Records"][0]["s3"]
    bucket = record["bucket"]["name"]
    key = unquote_plus(record["object"]["key"])
    source = s3.get_object(Bucket=bucket, Key=key)
    rows = csv.DictReader(io.StringIO(source["Body"].read().decode("utf-8-sig")))
    # Write one result row even when an input row is malformed.
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["transaction_id", "decision", "reason_code"])
    writer.writeheader()
    for row in rows:
        decision, reason = evaluate_batch_row(row)
        writer.writerow({"transaction_id": row.get("transaction_id", ""), "decision": decision, "reason_code": reason})
    # Use output/ so the result cannot invoke this function again.
    result_key = key.replace("input/", "output/", 1).replace(".csv", "-results.csv")
    s3.put_object(Bucket=bucket, Key=result_key, Body=output.getvalue(), ContentType="text/csv")
    logger.info("fraud batch processed")
    return {"result_key": result_key}

def log_rejection(body, error):
    # Log identifiers and error metadata without copying payload values.
    error_code = json.loads(error["body"])["error_code"]
    logger.info("fraud rejection", extra={"transaction_id": body.get("transaction_id") if isinstance(body, dict) else None, "error_code": error_code})

def lambda_handler(event, context):
    # S3 uploads take the batch path; Function URL requests continue below.
    if "Records" in event:
        return process_batch(event)
    started = time.perf_counter()
    body, error = parse_body(event)
    if error:
        log_rejection(body, error)
        return error
    error = validate(body)
    if error:
        log_rejection(body, error)
        return error
    velocity_exceeded = record_velocity(body)
    decision, reason_code, risk_score = decide(body, velocity_exceeded)
    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    logger.info("fraud decision", extra={"transaction_id": body["transaction_id"], "decision": decision, "reason_code": reason_code, "latency_ms": latency_ms})
    return respond(200, {"transaction_id": body["transaction_id"], "decision": decision, "reason_code": reason_code, "risk_score": risk_score})
