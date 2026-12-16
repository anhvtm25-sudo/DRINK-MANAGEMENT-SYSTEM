import os
from datetime import date, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "development-only-change-me")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("COOKIE_SECURE", "false").lower() == "true"

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not all([SUPABASE_URL, SUPABASE_ANON_KEY, SERVICE_KEY]):
    print("WARNING: Supabase environment variables are missing. Add them to .env before running.")

sb_admin = create_client(SUPABASE_URL, SERVICE_KEY) if (SERVICE_KEY and SUPABASE_URL) else None


def is_db_configured():
    return bool(sb_admin and SUPABASE_URL and SUPABASE_ANON_KEY)


def make_auth_client():
    """Tạo auth client riêng cho từng request để tránh xung đột session giữa các user."""
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)


def require_db(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_db_configured():
            msg = "Chưa cấu hình Supabase. Hãy tạo file .env theo .env.example."
            if request.path.startswith("/api/"):
                return jsonify({"error": msg}), 503
            flash(msg, "error")
            # Tránh vòng lặp redirect vô hạn nếu đang ở trang login
            if request.endpoint == "login":
                return render_template("login.html"), 503
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def current_user():
    return session.get("user")


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            if request.path.startswith("/api/"):
                return jsonify({"error": "Vui lòng đăng nhập."}), 401
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def owner_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        u = current_user()
        if not u:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Vui lòng đăng nhập."}), 401
            return redirect(url_for("login"))
        if u.get("role") != "owner":
            if request.path.startswith("/api/"):
                return jsonify({"error": "Bạn không có quyền truy cập khu vực quản trị."}), 403
            flash("Bạn không có quyền truy cập khu vực quản trị.", "error")
            return redirect(url_for("pos"))
        return fn(*args, **kwargs)
    return wrapper


def profile_for(user_id):
    r = sb_admin.table("profiles").select("id,full_name,role,is_active").eq("id", user_id).maybe_single().execute()
    return r.data if r else None


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


@app.get("/")
def index():
    return redirect(url_for("pos") if current_user() else url_for("login"))


@app.route("/login", methods=["GET", "POST"])
@require_db
def login():
    if request.method == "POST":
        email = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        sb_auth = make_auth_client()
        try:
            auth = sb_auth.auth.sign_in_with_password({"email": email, "password": password})
            prof = profile_for(auth.user.id)
            if not prof or not prof.get("is_active", True):
                sb_auth.auth.sign_out()
                flash("Tài khoản chưa được cấp quyền hoặc đã bị khóa.", "error")
                return render_template("login.html")
            session.clear()
            session["access_token"] = auth.session.access_token
            session["refresh_token"] = auth.session.refresh_token
            session["user"] = {
                "id": auth.user.id,
                "email": auth.user.email,
                "name": prof.get("full_name") or auth.user.email,
                "role": prof["role"],
            }
            return redirect(url_for("dashboard") if prof["role"] == "owner" else url_for("pos"))
        except Exception:
            flash("Thông tin đăng nhập không chính xác.", "error")
    return render_template("login.html")


@app.get("/logout")
def logout():
    try:
        if is_db_configured() and session.get("access_token") and session.get("refresh_token"):
            sb_auth = make_auth_client()
            sb_auth.auth.set_session(session["access_token"], session["refresh_token"])
            sb_auth.auth.sign_out()
    except Exception:
        pass
    session.clear()
    flash("Bạn đã đăng xuất.", "success")
    return redirect(url_for("login"))


@app.get("/pos")
@login_required
@require_db
def pos():
    products = sb_admin.table("products").select("*").eq("is_active", True).order("name").execute().data or []
    return render_template("pos.html", products=products)


@app.get("/api/products")
@login_required
@require_db
def api_products():
    data = sb_admin.table("products").select("id,name,price,image_url,is_active").eq("is_active", True).order("name").execute().data or []
    return jsonify(data)


@app.post("/api/orders")
@login_required
@require_db
def create_order():
    payload = request.get_json(silent=True) or {}
    items = payload.get("items")
    note = str(payload.get("note") or "")[:500]
    client_key = str(payload.get("client_key") or "").strip()[:80]

    if not isinstance(items, list) or not items or not client_key:
        return jsonify({"error": "Giỏ hàng trống hoặc thiếu mã xác nhận."}), 400

    try:
        # Server tự đọc lại giá; không tin tưởng tổng tiền hay giá từ trình duyệt gửi lên.
        clean = []
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("Dữ liệu sản phẩm không hợp lệ.")
            pid = str(item.get("product_id") or "").strip()
            qty = int(item.get("quantity", 0))
            if not pid or qty < 1 or qty > 99:
                raise ValueError("Số lượng mỗi món phải từ 1 đến 99.")

            res = sb_admin.table("products").select("id,name,price,is_active").eq("id", pid).maybe_single().execute()
            p = res.data if res else None
            if not p or not p.get("is_active"):
                raise ValueError("Có sản phẩm không tồn tại hoặc không còn kinh doanh.")

            clean.append({
                "product_id": p["id"],
                "product_name": p["name"],
                "unit_price": int(p["price"]),
                "quantity": qty,
            })

        result = sb_admin.rpc("create_order_atomic", {
            "p_idempotency_key": client_key,
            "p_staff_id": current_user()["id"],
            "p_note": note,
            "p_items": clean,
        }).execute()
        row = result.data[0] if isinstance(result.data, list) and result.data else result.data
        return jsonify({"ok": True, "order": row}), 201
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400
    except Exception:
        app.logger.exception("Create order failed")
        return jsonify({"error": "Không thể lưu đơn hàng. Vui lòng thử lại."}), 500


@app.get("/owner")
@owner_required
@require_db
def dashboard():
    return render_template("dashboard.html")


@app.get("/api/analytics")
@owner_required
@require_db
def analytics():
    start_str = request.args.get("start") or date.today().isoformat()
    end_str = request.args.get("end") or date.today().isoformat()
    try:
        start_d = date.fromisoformat(start_str)
        end_d = date.fromisoformat(end_str)
    except ValueError:
        return jsonify({"error": "Định dạng ngày không hợp lệ (YYYY-MM-DD)."}), 400

    try:
        orders = (
            sb_admin.table("orders")
            .select("id,order_code,created_at,total_amount,total_cups,status,staff_id,profiles(full_name),order_items(product_name,quantity,line_total)")
            .gte("created_at", start_d.isoformat() + "T00:00:00")
            .lt("created_at", (end_d + timedelta(days=1)).isoformat() + "T00:00:00")
            .order("created_at", desc=True)
            .execute()
            .data or []
        )
        active = [o for o in orders if o.get("status") == "confirmed"]
        revenue = sum(int(o["total_amount"]) for o in active)
        cups = sum(int(o["total_cups"]) for o in active)
        count = len(active)
        product_stats = {}
        daily = {}
        for o in active:
            day = o["created_at"][:10]
            daily[day] = daily.get(day, 0) + int(o["total_amount"])
            for it in o.get("order_items", []):
                n = it["product_name"]
                s = product_stats.setdefault(n, {"name": n, "cups": 0, "revenue": 0})
                s["cups"] += int(it["quantity"])
                s["revenue"] += int(it["line_total"])

        products = sorted(product_stats.values(), key=lambda x: x["cups"], reverse=True)
        return jsonify({
            "revenue": revenue,
            "cups": cups,
            "orders": count,
            "average": round(revenue / count) if count else 0,
            "products": products,
            "daily": [{"day": k, "revenue": v} for k, v in sorted(daily.items())],
            "history": orders,
        })
    except Exception:
        app.logger.exception("Analytics failed")
        return jsonify({"error": "Không tải được báo cáo."}), 500


@app.get("/owner/orders")
@owner_required
@require_db
def orders_page():
    return render_template("orders.html")


@app.get("/api/owner/orders")
@owner_required
@require_db
def api_orders():
    try:
        q = sb_admin.table("orders").select("*,profiles(full_name),order_items(*)").order("created_at", desc=True).limit(500)
        if request.args.get("date"):
            d = date.fromisoformat(request.args["date"])
            q = q.gte("created_at", d.isoformat() + "T00:00:00").lt("created_at", (d + timedelta(days=1)).isoformat() + "T00:00:00")
        if request.args.get("staff"):
            q = q.eq("staff_id", request.args["staff"])
        if request.args.get("search"):
            q = q.ilike("order_code", "%" + request.args["search"] + "%")
        return jsonify(q.execute().data or [])
    except ValueError:
        return jsonify({"error": "Định dạng ngày không hợp lệ (YYYY-MM-DD)."}), 400
    except Exception:
        app.logger.exception("Fetch orders failed")
        return jsonify({"error": "Không tải được danh sách đơn hàng."}), 500


@app.post("/api/owner/orders/<order_id>/cancel")
@owner_required
@require_db
def cancel_order(order_id):
    try:
        payload = request.get_json(silent=True) or {}
        reason = str(payload.get("reason") or "Hủy bởi chủ cửa hàng").strip()[:300]
        sb_admin.rpc("cancel_order_atomic", {
            "p_order_id": order_id,
            "p_actor_id": current_user()["id"],
            "p_reason": reason,
        }).execute()
        return jsonify({"ok": True})
    except Exception:
        app.logger.exception("Cancel order failed")
        return jsonify({"error": "Không thể hủy đơn hàng."}), 500


@app.get("/owner/products")
@owner_required
@require_db
def products_page():
    products = sb_admin.table("products").select("*").order("name").execute().data or []
    return render_template("products.html", products=products)


@app.post("/api/owner/products")
@owner_required
@require_db
def save_product():
    data = request.get_json(silent=True) or {}
    try:
        name = str(data.get("name") or "").strip()
        price = int(data.get("price", -1))
        if not name or price < 0 or price > 100_000_000:
            raise ValueError()
        row = {
            "name": name,
            "price": price,
            "image_url": str(data.get("image_url") or "")[:1000],
            "is_active": bool(data.get("is_active", True)),
        }
        pid = data.get("id")
        if pid:
            sb_admin.table("products").update(row).eq("id", pid).execute()
        else:
            sb_admin.table("products").insert(row).execute()
        return jsonify({"ok": True})
    except (ValueError, TypeError):
        return jsonify({"error": "Vui lòng kiểm tra tên và giá sản phẩm."}), 400
    except Exception:
        app.logger.exception("Save product failed")
        return jsonify({"error": "Không thể lưu sản phẩm."}), 500


@app.delete("/api/owner/products/<pid>")
@owner_required
@require_db
def delete_product(pid):
    try:
        # Soft delete để giữ tham chiếu cho lịch sử đơn hàng cũ.
        sb_admin.table("products").update({"is_active": False}).eq("id", pid).execute()
        return jsonify({"ok": True})
    except Exception:
        return jsonify({"error": "Không thể ngừng kinh doanh sản phẩm."}), 500


@app.get("/owner/staff")
@owner_required
@require_db
def staff_page():
    staff = sb_admin.table("profiles").select("id,full_name,role,is_active").order("full_name").execute().data or []
    return render_template("staff.html", staff=staff)


@app.post("/api/owner/staff")
@owner_required
@require_db
def create_staff():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email") or "").strip()
    password = str(data.get("password") or "")
    name = str(data.get("full_name") or "").strip()
    if not email or len(password) < 10 or not name:
        return jsonify({"error": "Nhập tên, email và mật khẩu tối thiểu 10 ký tự."}), 400

    created_uid = None
    try:
        user = sb_admin.auth.admin.create_user({"email": email, "password": password, "email_confirm": True})
        created_uid = user.user.id
        sb_admin.table("profiles").insert({
            "id": created_uid,
            "full_name": name,
            "role": "staff",
            "is_active": True,
        }).execute()
        return jsonify({"ok": True})
    except Exception:
        # Rollback tài khoản Auth nếu tạo profile thất bại
        if created_uid:
            try:
                sb_admin.auth.admin.delete_user(created_uid)
            except Exception:
                app.logger.exception("Rollback auth user failed")
        app.logger.exception("Create staff failed")
        return jsonify({"error": "Không tạo được tài khoản. Kiểm tra email có thể đã tồn tại."}), 400


@app.patch("/api/owner/staff/<uid>")
@owner_required
@require_db
def update_staff(uid):
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name") or "").strip()[:120]
    if not full_name:
        return jsonify({"error": "Tên nhân viên không được để trống."}), 400
    try:
        sb_admin.table("profiles").update({
            "full_name": full_name,
            "is_active": bool(data.get("is_active", True)),
        }).eq("id", uid).eq("role", "staff").execute()
        return jsonify({"ok": True})
    except Exception:
        return jsonify({"error": "Không cập nhật được nhân viên."}), 400


@app.errorhandler(404)
def not_found(_):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Không tìm thấy API."}), 404
    return render_template("error.html", message="Không tìm thấy trang."), 404


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )