from flask import Flask, request, jsonify
from models import db, Payment
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

with app.app_context():
    db.create_all()

@app.route("/health")
def health():
    return {"status": "UP"}, 200


@app.route("/v1/payments/charge", methods=["POST"])
def charge():
    data = request.json
    idempotency_key = request.headers.get("Idempotency-Key")

    if not idempotency_key:
        return {"error": "Idempotency-Key required"}, 400

    existing = Payment.query.filter_by(idempotency_key=idempotency_key).first()
    if existing:
        return {"payment_id": existing.id, "status": existing.status}, 200

    payment = Payment(
        order_id=data["order_id"],
        amount=data["amount"],
        status="SUCCESS",
        idempotency_key=idempotency_key
    )

    db.session.add(payment)
    db.session.commit()

    return {"payment_id": payment.id, "status": payment.status}, 201


@app.route("/v1/payments/refund", methods=["POST"])
def refund():
    payment = Payment.query.get(request.json["payment_id"])

    if not payment:
        return {"error": "Not found"}, 404

    payment.status = "REFUNDED"
    db.session.commit()

    return {"status": "REFUNDED"}, 200


if __name__ == "__main__":
    app.run(port=5003, debug=True)