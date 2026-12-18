"""
Capture Moments - AWS-Powered Photographer Booking System
Backend: Python Flask + Boto3 (Amazon DynamoDB, Amazon SNS, AWS IAM, Amazon EC2)
"""

import os
import uuid
from datetime import datetime
from decimal import Decimal

import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "capture-moments-dev-secret")

# ---------------------------------------------------------------------------
# AWS Configuration
# ---------------------------------------------------------------------------
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")

# DynamoDB Table Names
PHOTOGRAPHERS_TABLE = os.environ.get(
    "PHOTOGRAPHERS_TABLE", "CaptureMoments_Photographers"
)
BOOKINGS_TABLE = os.environ.get("BOOKINGS_TABLE", "CaptureMoments_Bookings")
REVIEWS_TABLE = os.environ.get("REVIEWS_TABLE", "CaptureMoments_Reviews")
SCHEDULES_TABLE = os.environ.get("SCHEDULES_TABLE", "CaptureMoments_Schedules")

# Initialize Boto3 Clients / Resources
# On Amazon EC2, Boto3 automatically uses the attached IAM Role.
# Locally, it uses ~/.aws/credentials or AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY.
try:
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    sns_client = boto3.client("sns", region_name=AWS_REGION)
    sts_client = boto3.client("sts", region_name=AWS_REGION)
    photographers_table = dynamodb.Table(PHOTOGRAPHERS_TABLE)
    bookings_table = dynamodb.Table(BOOKINGS_TABLE)
    reviews_table = dynamodb.Table(REVIEWS_TABLE)
    schedules_table = dynamodb.Table(SCHEDULES_TABLE)
    AWS_INITIALIZED = True
except Exception:
    dynamodb = None
    sns_client = None
    sts_client = None
    photographers_table = None
    bookings_table = None
    reviews_table = None
    schedules_table = None
    AWS_INITIALIZED = False

# ---------------------------------------------------------------------------
# Local Demo Fallback Data (used when AWS credentials/tables are not yet set)
# ---------------------------------------------------------------------------
DEMO_PHOTOGRAPHERS = [
    {
        "photographer_id": "ph-101",
        "name": "Aarav Sharma",
        "specialty": "Wedding",
        "location": "Jaipur, Rajasthan",
        "price_per_hour": 5000,
        "rating": 4.9,
        "bio": "Royal Indian wedding & mandap storyteller capturing timeless rituals, lehengas, and heritage palace celebrations.",
        "image": "https://images.unsplash.com/photo-1583939003579-730e3918a45a?auto=format&fit=crop&w=800&q=80",
        "available": True,
    },
    {
        "photographer_id": "ph-102",
        "name": "Priya Reddy",
        "specialty": "Portrait",
        "location": "Hyderabad, Telangana",
        "price_per_hour": 2500,
        "rating": 4.8,
        "bio": "Traditional Indian portrait & family photographer specializing in sarees, silk attire, and temple-backdrop shoots.",
        "image": "https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=800&q=80",
        "available": True,
    },
    {
        "photographer_id": "ph-103",
        "name": "Arjun Kumar",
        "specialty": "Event",
        "location": "Bengaluru, Karnataka",
        "price_per_hour": 3500,
        "rating": 4.9,
        "bio": "Vibrant Indian festival, sangeet, birthday, and corporate celebration photography with same-week delivery.",
        "image": "https://images.unsplash.com/photo-1519741497674-611481863552?auto=format&fit=crop&w=800&q=80",
        "available": True,
    },
    {
        "photographer_id": "ph-104",
        "name": "Ananya Sharma",
        "specialty": "Fashion",
        "location": "Mumbai, Maharashtra",
        "price_per_hour": 4000,
        "rating": 4.8,
        "bio": "Editorial fashion, bridal couture, and pre-wedding shoots across Indian forts, ghats, and heritage architecture.",
        "image": "https://images.unsplash.com/photo-1595476108010-b4d1f102b1b1?auto=format&fit=crop&w=800&q=80",
        "available": True,
    },
]

DEMO_BOOKINGS = []
DEMO_REVIEWS = [
    {
        "review_id": "rev-1",
        "photographer_id": "ph-101",
        "customer_name": "Rohan & Meera",
        "rating": 5,
        "comment": "Aarav captured every phera and emotion of our Jaipur palace wedding beautifully!",
        "created_at": "2026-11-10T14:30:00",
    }
]

DEMO_SCHEDULES = [
    {
        "schedule_id": "sch-101",
        "photographer_id": "ph-101",
        "photographer_name": "Aarav Sharma",
        "date": "2026-12-20",
        "time_slot": "09:00 AM - 01:00 PM",
        "status": "Available",
        "notes": "Morning mandap & haldi ceremony availability",
    },
    {
        "schedule_id": "sch-102",
        "photographer_id": "ph-102",
        "photographer_name": "Priya Reddy",
        "date": "2026-12-21",
        "time_slot": "04:00 PM - 07:00 PM",
        "status": "Available",
        "notes": "Golden hour heritage portrait slot in Hyderabad",
    },
    {
        "schedule_id": "sch-103",
        "photographer_id": "ph-103",
        "photographer_name": "Arjun Kumar",
        "date": "2026-12-22",
        "time_slot": "06:00 PM - 10:00 PM",
        "status": "Booked",
        "notes": "Sangeet & family celebration in Bengaluru",
    },
]


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------
def decimal_to_native(obj):
    """Convert DynamoDB Decimal objects to int or float for JSON responses."""
    if isinstance(obj, list):
        return [decimal_to_native(i) for i in obj]
    if isinstance(obj, dict):
        return {k: decimal_to_native(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    return obj


def send_sns_notification(subject, message):
    """Publish a booking notification to Amazon SNS."""
    if not AWS_INITIALIZED or not sns_client or not SNS_TOPIC_ARN:
        return {"sent": False, "reason": "SNS_TOPIC_ARN not configured (demo mode)"}
    try:
        response = sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject[:100],
            Message=message,
        )
        return {"sent": True, "message_id": response.get("MessageId")}
    except (BotoCoreError, ClientError, NoCredentialsError) as exc:
        return {"sent": False, "reason": str(exc)}


def get_aws_identity_status():
    """Verify AWS IAM / STS identity for EC2 IAM Role or local credentials."""
    if not AWS_INITIALIZED or not sts_client:
        return {"connected": False, "mode": "demo", "identity": None}
    try:
        identity = sts_client.get_caller_identity()
        return {
            "connected": True,
            "mode": "aws",
            "account": identity.get("Account"),
            "arn": identity.get("Arn"),
        }
    except (BotoCoreError, ClientError, NoCredentialsError):
        return {"connected": False, "mode": "demo", "identity": None}


# ---------------------------------------------------------------------------
# Page Routes (HTML Templates)
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/book")
def book_page():
    return render_template("book.html")


@app.route("/bookings")
def bookings_page():
    return render_template("bookings.html")


@app.route("/schedules")
def schedules_page():
    return render_template("schedules.html")


# ---------------------------------------------------------------------------
# REST API Endpoints
# ---------------------------------------------------------------------------
@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint for Amazon EC2 / Load Balancer and AWS IAM status."""
    aws_status = get_aws_identity_status()
    return jsonify(
        {
            "status": "healthy",
            "service": "Capture Moments Photographer Booking System",
            "region": AWS_REGION,
            "aws": aws_status,
            "tables": {
                "photographers": PHOTOGRAPHERS_TABLE,
                "bookings": BOOKINGS_TABLE,
                "reviews": REVIEWS_TABLE,
            },
            "sns_configured": bool(SNS_TOPIC_ARN),
        }
    )


@app.route("/api/photographers", methods=["GET"])
def list_photographers():
    """Fetch all photographers from DynamoDB (or demo fallback)."""
    specialty = request.args.get("specialty", "").strip().lower()
    if AWS_INITIALIZED and photographers_table is not None:
        try:
            response = photographers_table.scan()
            items = decimal_to_native(response.get("Items", []))
            if not items:
                items = DEMO_PHOTOGRAPHERS
        except (BotoCoreError, ClientError, NoCredentialsError):
            items = DEMO_PHOTOGRAPHERS
    else:
        items = DEMO_PHOTOGRAPHERS

    if specialty and specialty != "all":
        items = [p for p in items if p.get("specialty", "").lower() == specialty]

    return jsonify({"photographers": items})


@app.route("/api/bookings", methods=["GET"])
def list_bookings():
    """Fetch all bookings from DynamoDB (or demo fallback)."""
    if AWS_INITIALIZED and bookings_table is not None:
        try:
            response = bookings_table.scan()
            items = decimal_to_native(response.get("Items", []))
            items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return jsonify({"bookings": items, "source": "dynamodb"})
        except (BotoCoreError, ClientError, NoCredentialsError):
            pass

    sorted_demo = sorted(
        DEMO_BOOKINGS, key=lambda x: x.get("created_at", ""), reverse=True
    )
    return jsonify({"bookings": sorted_demo, "source": "demo"})


@app.route("/api/bookings", methods=["POST"])
def create_booking():
    """Create a new photographer booking in DynamoDB and notify via Amazon SNS."""
    data = request.get_json(silent=True) or {}
    required_fields = [
        "photographer_id",
        "photographer_name",
        "customer_name",
        "customer_email",
        "event_date",
    ]
    missing = [f for f in required_fields if not str(data.get(f, "")).strip()]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    hours = int(data.get("hours", 2))
    price_per_hour = float(data.get("price_per_hour", 2500))
    total_price = round(hours * price_per_hour, 2)

    booking = {
        "booking_id": f"bk-{uuid.uuid4().hex[:8]}",
        "photographer_id": data["photographer_id"].strip(),
        "photographer_name": data["photographer_name"].strip(),
        "customer_name": data["customer_name"].strip(),
        "customer_email": data["customer_email"].strip(),
        "customer_phone": str(data.get("customer_phone", "")).strip(),
        "event_type": str(data.get("event_type", "Photography Session")).strip(),
        "event_date": data["event_date"].strip(),
        "hours": hours,
        "total_price": Decimal(str(total_price)),
        "notes": str(data.get("notes", "")).strip(),
        "status": "Confirmed",
        "created_at": datetime.utcnow().isoformat(),
    }

    saved_to = "demo"
    if AWS_INITIALIZED and bookings_table is not None:
        try:
            bookings_table.put_item(Item=booking)
            saved_to = "dynamodb"
        except (BotoCoreError, ClientError, NoCredentialsError):
            DEMO_BOOKINGS.append(decimal_to_native(booking))
    else:
        DEMO_BOOKINGS.append(decimal_to_native(booking))

    sns_message = (
        f"New Booking Confirmed!\n"
        f"Booking ID: {booking['booking_id']}\n"
        f"Photographer: {booking['photographer_name']}\n"
        f"Client: {booking['customer_name']} ({booking['customer_email']})\n"
        f"Event: {booking['event_type']} on {booking['event_date']} ({hours} hrs)\n"
        f"Total: INR {total_price}"
    )
    sns_result = send_sns_notification(
        subject=f"Capture Moments: New Booking {booking['booking_id']}",
        message=sns_message,
    )

    return (
        jsonify(
            {
                "message": "Booking created successfully",
                "booking": decimal_to_native(booking),
                "saved_to": saved_to,
                "sns": sns_result,
            }
        ),
        201,
    )


@app.route("/api/bookings/<booking_id>", methods=["GET"])
def get_booking(booking_id):
    """Track a specific reservation by booking_id."""
    if AWS_INITIALIZED and bookings_table is not None:
        try:
            resp = bookings_table.get_item(Key={"booking_id": booking_id})
            item = resp.get("Item")
            if item:
                return jsonify({"booking": decimal_to_native(item), "source": "dynamodb"})
        except (BotoCoreError, ClientError, NoCredentialsError):
            pass

    for b in DEMO_BOOKINGS:
        if b["booking_id"] == booking_id:
            return jsonify({"booking": b, "source": "demo"})

    return jsonify({"error": "Reservation not found"}), 404


@app.route("/api/bookings/<booking_id>/status", methods=["PATCH"])
def update_booking_status(booking_id):
    """Update booking status (Confirmed / Completed / Cancelled) in DynamoDB or demo store."""
    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "").strip()
    if new_status not in ("Confirmed", "Completed", "Cancelled", "Pending"):
        return jsonify({"error": "Invalid status"}), 400

    if AWS_INITIALIZED and bookings_table is not None:
        try:
            bookings_table.update_item(
                Key={"booking_id": booking_id},
                UpdateExpression="SET #s = :val",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":val": new_status},
            )
            send_sns_notification(
                subject=f"Capture Moments: Booking {booking_id} {new_status}",
                message=f"Booking {booking_id} status updated to {new_status}.",
            )
            return jsonify({"booking_id": booking_id, "status": new_status})
        except (BotoCoreError, ClientError, NoCredentialsError):
            pass

    for b in DEMO_BOOKINGS:
        if b["booking_id"] == booking_id:
            b["status"] = new_status
            return jsonify({"booking_id": booking_id, "status": new_status})

    return jsonify({"error": "Booking not found"}), 404


@app.route("/api/reviews", methods=["GET", "POST"])
def handle_reviews():
    """List or create photographer reviews."""
    if request.method == "GET":
        if AWS_INITIALIZED and reviews_table is not None:
            try:
                resp = reviews_table.scan()
                return jsonify({"reviews": decimal_to_native(resp.get("Items", []))})
            except (BotoCoreError, ClientError, NoCredentialsError):
                pass
        return jsonify({"reviews": DEMO_REVIEWS})

    data = request.get_json(silent=True) or {}
    review = {
        "review_id": f"rev-{uuid.uuid4().hex[:8]}",
        "photographer_id": str(data.get("photographer_id", "ph-101")),
        "customer_name": str(data.get("customer_name", "Anonymous")).strip(),
        "rating": int(data.get("rating", 5)),
        "comment": str(data.get("comment", "")).strip(),
        "created_at": datetime.utcnow().isoformat(),
    }
    if AWS_INITIALIZED and reviews_table is not None:
        try:
            reviews_table.put_item(Item=review)
            return jsonify({"review": review}), 201
        except (BotoCoreError, ClientError, NoCredentialsError):
            pass

    DEMO_REVIEWS.append(review)
    return jsonify({"review": review}), 201


@app.route("/api/schedules", methods=["GET", "POST"])
def handle_schedules():
    """List or create photographer schedule slots."""
    if request.method == "GET":
        photographer_id = request.args.get("photographer_id", "").strip()
        items = DEMO_SCHEDULES
        if AWS_INITIALIZED and schedules_table is not None:
            try:
                resp = schedules_table.scan()
                db_items = decimal_to_native(resp.get("Items", []))
                if db_items:
                    items = db_items
            except (BotoCoreError, ClientError, NoCredentialsError):
                pass
        if photographer_id and photographer_id != "all":
            items = [s for s in items if s.get("photographer_id") == photographer_id]
        items = sorted(items, key=lambda x: x.get("date", ""))
        return jsonify({"schedules": items})

    data = request.get_json(silent=True) or {}
    if not data.get("photographer_id") or not data.get("date") or not data.get("time_slot"):
        return jsonify({"error": "photographer_id, date, and time_slot are required"}), 400

    slot = {
        "schedule_id": f"sch-{uuid.uuid4().hex[:8]}",
        "photographer_id": data["photographer_id"].strip(),
        "photographer_name": str(data.get("photographer_name", "Photographer")).strip(),
        "date": data["date"].strip(),
        "time_slot": data["time_slot"].strip(),
        "status": str(data.get("status", "Available")).strip(),
        "notes": str(data.get("notes", "")).strip(),
    }

    if AWS_INITIALIZED and schedules_table is not None:
        try:
            schedules_table.put_item(Item=slot)
            return jsonify({"schedule": slot}), 201
        except (BotoCoreError, ClientError, NoCredentialsError):
            pass

    DEMO_SCHEDULES.append(slot)
    return jsonify({"schedule": slot}), 201


@app.route("/api/schedules/<schedule_id>", methods=["PATCH", "DELETE"])
def update_or_delete_schedule(schedule_id):
    """Update schedule slot status or delete a slot."""
    if request.method == "DELETE":
        if AWS_INITIALIZED and schedules_table is not None:
            try:
                schedules_table.delete_item(Key={"schedule_id": schedule_id})
                return jsonify({"deleted": schedule_id})
            except (BotoCoreError, ClientError, NoCredentialsError):
                pass
        global DEMO_SCHEDULES
        DEMO_SCHEDULES = [s for s in DEMO_SCHEDULES if s["schedule_id"] != schedule_id]
        return jsonify({"deleted": schedule_id})

    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "").strip()
    if new_status not in ("Available", "Booked", "Blocked"):
        return jsonify({"error": "Invalid schedule status"}), 400

    if AWS_INITIALIZED and schedules_table is not None:
        try:
            schedules_table.update_item(
                Key={"schedule_id": schedule_id},
                UpdateExpression="SET #s = :val",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":val": new_status},
            )
            return jsonify({"schedule_id": schedule_id, "status": new_status})
        except (BotoCoreError, ClientError, NoCredentialsError):
            pass

    for s in DEMO_SCHEDULES:
        if s["schedule_id"] == schedule_id:
            s["status"] = new_status
            return jsonify({"schedule_id": schedule_id, "status": new_status})

    return jsonify({"error": "Schedule slot not found"}), 404


if __name__ == "__main__":
    # Host 0.0.0.0 allows Amazon EC2 public access on port 5000
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
