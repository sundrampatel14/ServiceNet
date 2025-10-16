import os
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from auth import login_manager, User
from models import (
    create_service, list_services, create_user, list_users, get_user, delete_user,
    user_offers_service, user_stops_offering, request_service, list_requests_for_user,
    respond_to_request, remove_expired_service_relationships, get_user_connections, driver, get_graph_data
)
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
from apscheduler.schedulers.background import BackgroundScheduler

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = os.environ.get("FLASK_SECRET", "dev-secret")
login_manager.init_app(app)

# Scheduler to remove expired service relationships every minute
scheduler = BackgroundScheduler()
scheduler.add_job(func=remove_expired_service_relationships, trigger="interval", minutes=1)
scheduler.start()

# ----- Home route -----
@app.route("/")
def index():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("dashboard"))
        else:
            return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

# ----- Login / Logout -----
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        rec = get_user(username)
        if not rec or not check_password_hash(rec["password"], password):
            flash("Invalid username/password", "danger")
            return redirect(url_for("login"))
        user = User(rec["username"], rec["password"], is_admin=rec.get("is_admin", False))
        login_user(user)
        flash("Logged in", "success")
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out", "info")
    return redirect(url_for("login"))

# ----- Dashboard -----
@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.is_admin:
        users = list_users()
        return render_template("admin_dashboard.html", users=users)
    else:
        services = list_services()
        connections = get_user_connections(current_user.username)
        requests = list_requests_for_user(current_user.username)
        return render_template("user_dashboard.html", services=services, connections=connections, requests=requests)

# ----- Admin Graph Data -----
# @app.route("/graph_data")
# @login_required
# def graph_data():
#     if not current_user.is_admin:
#         return jsonify({"error": "forbidden"}), 403
#     return jsonify(get_graph_data())

@app.route("/graph_data")
@login_required
def graph_data():
    if not current_user.is_admin:
        return jsonify({"error": "forbidden"}), 403

    with driver.session() as session:
        nodes = []
        edges = []

        # Add users as nodes
        result = session.run("MATCH (u:User) RETURN u.username AS username, u.is_admin AS is_admin")
        for r in result:
            nodes.append({
                "id": r["username"],
                "label": r["username"],
                "group": "admin" if r["is_admin"] else "user"
            })

        # Add services as nodes
        result = session.run("MATCH (s:Service) RETURN s.name AS name")
        for r in result:
            nodes.append({
                "id": r["name"],
                "label": r["name"],
                "group": "service"
            })

        # SERVICE_PROVIDED edges
        result = session.run(
            "MATCH (u:User)-[r:SERVICE_PROVIDED]->(s:Service) "
            "RETURN u.username AS from_user, s.name AS to_service"
        )
        for r in result:
            edges.append({
                "from": r["from_user"],
                "to": r["to_service"],
                "label": "provides",
                "color": "green"
            })

        # SERVICE_REQUESTED edges
        result = session.run(
            "MATCH (u:User)-[r:SERVICE_REQUESTED]->(v:User) "
            "RETURN u.username AS from_user, v.username AS to_user, r.service AS service"
        )
        for r in result:
            edges.append({
                "from": r["from_user"],
                "to": r["to_user"],
                "label": f"requests: {r['service']}",
                "color": "red"
            })

    return jsonify({"nodes": nodes, "edges": edges})


# ----- Admin user management -----
@app.route("/admin/add_user", methods=["POST"])
@login_required
def admin_add_user():
    if not current_user.is_admin:
        flash("Forbidden", "danger")
        return redirect(url_for("dashboard"))
    username = request.form["username"]
    password = request.form["password"]
    is_admin = bool(request.form.get("is_admin"))
    create_user(username, generate_password_hash(password), is_admin=is_admin)
    flash(f"User {username} created", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/delete_user/<username>", methods=["POST"])
@login_required
def admin_delete_user(username):
    if not current_user.is_admin:
        flash("Forbidden", "danger")
        return redirect(url_for("dashboard"))
    delete_user(username)
    flash(f"User {username} deleted", "info")
    return redirect(url_for("dashboard"))

# ----- Services management -----
@app.route("/services", methods=["GET", "POST"])
@login_required
def services():
    if request.method == "POST":
        svc = request.form["service_name"]
        create_service(svc)
        flash("Service created", "success")
        return redirect(url_for("services"))
    services_list = list_services()
    return render_template("services.html", services=services_list)

@app.route("/offer_service", methods=["POST"])
@login_required
def offer_service():
    svc = request.form["service"]
    action = request.form.get("action", "offer")
    if action == "offer":
        user_offers_service(current_user.username, svc)
        flash(f"You are now offering {svc}", "success")
    else:
        user_stops_offering(current_user.username, svc)
        flash(f"Stopped offering {svc}", "info")
    return redirect(url_for("dashboard"))

# ----- Service requests -----
@app.route("/request_service", methods=["POST"])
@login_required
def request_service_route():
    target = request.form["target_user"]
    service = request.form["service"]
    duration = int(request.form.get("duration", 60))  # minutes
    request_service(current_user.username, target, service, duration_minutes=duration)
    flash("Request sent", "success")
    return redirect(url_for("dashboard"))

@app.route("/requests")
@login_required
def my_requests():
    requests_for_user = list_requests_for_user(current_user.username)
    return render_template("requests.html", requests=requests_for_user)

@app.route("/respond_request", methods=["POST"])
@login_required
def respond_request():
    from_user = request.form["from_user"]
    service = request.form["service"]
    approve = request.form.get("approve") == "true"
    respond_to_request(from_user, current_user.username, service, approve)
    flash("Response recorded", "success")
    return redirect(url_for("dashboard"))

# Graceful shutdown
@app.teardown_appcontext
def shutdown_scheduler(exc):
    try:
        scheduler.shutdown(wait=False)
    except Exception:
        pass

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
