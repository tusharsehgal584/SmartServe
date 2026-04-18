from flask import Flask, request, jsonify, render_template
import json
import os
import uuid

from scoring_engine import score_and_rank
from orchestration_engine import init_workflow, confirm_step, get_status

app = Flask(__name__)


# Load mock data once at startup
def load_data(filename):
    path = os.path.join("data", filename)
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


PROVIDERS = load_data("providers.json")
WORKFLOWS = load_data("workflows.json")

# In-memory session store (fine for hackathon demo)
SESSIONS = {}


# Page Routes
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/orchestration")
def orchestration_page():
    return render_template("orchestration.html", workflows=WORKFLOWS)


@app.route("/dashboard/<session_id>")
def dashboard(session_id):
    return render_template("dashboard.html", session_id=session_id)


# API: Recommend a Provider
@app.route("/recommend", methods=["POST"])
def recommend():
    data = request.get_json(silent=True) or {}

    service_type = data.get("service_type")
    urgency = int(data.get("urgency", 3))
    max_budget = float(data.get("max_budget", 999))
    user_district = data.get("district", "")

    filtered = [
        p for p in PROVIDERS
        if p.get("service_type") == service_type
        and p.get("available")
        and float(p.get("price_per_hour", 0)) <= max_budget
    ]

    if not filtered:
        return jsonify({
            "error": "No providers found for your criteria. Try increasing your budget."
        }), 404

    ranked = score_and_rank(filtered, urgency, max_budget, user_district)

    return jsonify({
        "top_pick": ranked[0],
        "alternatives": ranked[1:],
        "total_found": len(ranked),
        "weights_used": _get_weights_info(urgency)
    })


def _get_weights_info(urgency):
    if urgency <= 2:
        return {"mode": "Cost-Optimised", "emphasis": "Rating & Price"}
    elif urgency == 3:
        return {"mode": "Balanced", "emphasis": "All factors equal"}
    else:
        return {"mode": "Emergency", "emphasis": "Speed & Distance"}


# API: Start Orchestration Workflow
@app.route("/start-orchestration", methods=["POST"])
def start_orchestration():
    data = request.get_json(silent=True) or {}

    workflow_key = data.get("workflow")
    urgency = int(data.get("urgency", 3))
    budget = float(data.get("budget", 500))
    district = data.get("district", "Koramangala")

    if workflow_key not in WORKFLOWS:
        return jsonify({"error": "Unknown workflow"}), 400

    session_id = str(uuid.uuid4())[:8]
    SESSIONS[session_id] = init_workflow(
        WORKFLOWS[workflow_key],
        PROVIDERS,
        urgency,
        budget,
        district
    )

    return jsonify({"session_id": session_id})


# API: Confirm Step Complete
@app.route("/confirm-step", methods=["POST"])
def confirm_step_route():
    data = request.get_json(silent=True) or {}

    session_id = data.get("session_id")
    step_id = int(data.get("step_id"))

    if session_id not in SESSIONS:
        return jsonify({"error": "Session not found"}), 404

    SESSIONS[session_id] = confirm_step(SESSIONS[session_id], step_id)
    return jsonify({"status": "ok", "session": SESSIONS[session_id]})


# API: Get Pipeline Status
@app.route("/status/<session_id>", methods=["GET"])
def status_route(session_id):
    if session_id not in SESSIONS:
        return jsonify({"error": "Session not found"}), 404

    # If you want, you can also call get_status(SESSIONS[session_id]) here
    return jsonify(SESSIONS[session_id])


# API: List all active sessions
@app.route("/sessions", methods=["GET"])
def list_sessions():
    return jsonify({
        "count": len(SESSIONS),
        "ids": list(SESSIONS.keys())
    })


if __name__ == "__main__":
    app.run(debug=True)