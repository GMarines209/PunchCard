import cache, database, utils, render, live

from flask import Flask, jsonify, request
from flask import render_template
from flask import send_from_directory, abort
from flask import send_file 

import glob, os, socket
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
active_fighter = None
VALID_PAGES = {"physical", "striking", "grappling"}

@app.route("/")
def index():
    return render_template('index.html')

def _get_lan_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return None


@app.route("/qr")
def qr():
    url = os.environ.get("PUNCHCARD_PUBLIC_URL", "").strip().rstrip("/")
    if not url:
        host = request.host.split(":")[0]
        if host in ("127.0.0.1", "localhost"):
            lan_ip = _get_lan_ip()
            if lan_ip:
                port = request.host.split(":", 1)[1] if ":" in request.host else ""
                scheme = request.scheme or "http"
                url = f"{scheme}://{lan_ip}" + (f":{port}" if port else "")
        if not url:
            url = request.host_url.rstrip("/")
    buf = render.render_qr(url)
    return send_file(buf, mimetype="image/png")
    

@app.route("/live") 
def live_results():
    l = live.live()
    return jsonify(l)

@app.route("/upcoming")
def upcoming():
    event_id = live.get_upcomming()
    return jsonify(event_id)

@app.route("/current")
def current():
    return jsonify({"active_fighter_id": active_fighter})

@app.route("/display")
def display_fighter():
    global active_fighter
    fighter_id = request.args.get("id")
    mode = request.args.get("mode")

    if not fighter_id:
        return jsonify({"error": "Missing 'id' parameter"}), 400

    full_stats = cache.get_stats(fighter_id)
    if not full_stats:
        return jsonify({"error": "Fighter not found"}), 404

    active_fighter = fighter_id
    return jsonify({"success": True, "name": full_stats.get("name", "fighter")})

@app.route("/render")
def render_fighter():
    fighter_id = request.args.get("id") or active_fighter
    if not fighter_id:
        return jsonify({"error": "No fighter selected"}), 404
    if not utils.validate_hex(fighter_id):
        return jsonify({"error": "Improper 'id' parameter"}), 400

    stat_type = request.args.get("type") or "physical"
    if stat_type not in VALID_PAGES:
        return jsonify({"error": "Invalid 'type' parameter"}), 400
    pi = request.args.get("view") == "pi"

    full_stats = cache.get_stats(fighter_id)
    if full_stats is None:
        return jsonify({"error": "Fighter not found"}), 404

    full_stats["weightclass"] = utils.normalize_weight(full_stats["weight"])
    full_stats["age"] = utils.normalize_age(full_stats["dob"])
    full_stats["height"] = utils.normalize_height(full_stats["height"])

    return render_template("fighter_showcase.html", fighter=full_stats, stat_page=stat_type, pi=pi)

@app.route("/serve")
def serve_render():
    stat_page = request.args.get("page") or "physical"
    if stat_page not in VALID_PAGES:
        return jsonify({"error": "Invalid 'page' parameter"}), 400
    fighter_id = request.args.get("id")
    if not fighter_id:
        return jsonify({"error": "Missing 'id' parameter"}), 400
    if not utils.validate_hex(fighter_id):
        return jsonify({"error": "Improper 'id' parameter"}), 400
    if not cache.get_stats(fighter_id):
        return jsonify({"error": "Fighter not found"}), 404

    render.main(fighter_id)
    matches = glob.glob(f"renders/{fighter_id}_{stat_page}_*.png")
    if not matches:
        return jsonify({"error": "Render failed"}), 500
    return send_from_directory("renders", os.path.basename(max(matches)))

@app.route("/fighter") # combined with set_acive so it returns stats and sets current
def fighter_stats():
    global active_fighter
    fighter_id = request.args.get("id")
    
    if not fighter_id:
        return jsonify({"error": "Missing 'id' parameter"}), 400
    
    full_stats = cache.get_stats(fighter_id)
    if not full_stats:
        return jsonify({"error": "Fighter not found"}), 404
    
    active_fighter = fighter_id
    
    # return jsonify({"success": True, "now_displaying": active_fighter}) 
    return jsonify(full_stats)

@app.route("/fighters")
def fighters_list():
    fighter_name = request.args.get("name")
    if not fighter_name:
        return jsonify({"error": "Missing 'name' parameter"}), 400
    names = database.search_fighters(fighter_name)

    return jsonify(names)

@app.route("/fighters/deep")
def deep_search():
    fighter_name = request.args.get("name")
    if not fighter_name:
        return jsonify({"error": "Missing 'name' parameter"}), 400
    names = cache.handle_deep_search(fighter_name)
    return jsonify(names) 

@app.route("/images/<fighterid>")
def serve_image(fighterid):
    fid = fighterid.removesuffix(".png")
    if(fid == "default"):
        return send_from_directory("images", f"{fid}.png")
    
    if not (utils.validate_hex(fid)):
        abort(404)

    if not os.path.isfile(os.path.join("images", f"{fid}.png")):
        return send_from_directory("images", "default.png", max_age=0)

    return send_from_directory("images", f"{fid}.png")