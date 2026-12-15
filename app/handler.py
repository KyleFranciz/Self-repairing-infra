"""NOTE: This file has a slow endpoint that I will use to help w/ creating an problem the agent has to create a solution to"""

import json
import os
import time
import uuid

import boto3

TABLE_NAME = os.environ["TABLE_NAME"]
table = boto3.resource("dynamodb").Table(TABLE_NAME)


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body),
    }


def handler(event, _context):
    method = event.get("requestContext", {}).get("http", {}).get("method")
    path = event.get("rawPath", "/")

    if method == "GET" and path == "/slow":
        # This delay is longer than the demo's one-second timeout on purpose.
        time.sleep(2)
        return response(200, {"message": "slow endpoint completed"})

    if method == "GET" and path == "/notes":
        result = table.scan()
        return response(200, {"notes": result.get("Items", [])})

    if method == "POST" and path == "/notes":
        try:
            body = json.loads(event.get("body") or "{}")
            text = str(body["text"]).strip()
        except (KeyError, TypeError, json.JSONDecodeError):
            return response(400, {"error": "body must contain text"})

        if not text:
            return response(400, {"error": "text cannot be empty"})

        note = {"id": str(uuid.uuid4()), "text": text}
        table.put_item(Item=note)
        return response(201, note)

    return response(404, {"error": "route not found"})
