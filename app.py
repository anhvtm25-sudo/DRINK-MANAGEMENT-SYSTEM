import os
import uuid
import random
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from supabase import create_client, Client

# ============================================================================
# 1. CẤU HÌNH TRANG & BIẾN MÔI TRƯỜNG
# ============================================================================
load_dotenv()

st.set_page_config(
    page_title="DRINK MANAGEMENT SYSTEM",
    page_icon="🧋",
    layout="wide",
    initial_sidebar_state="expanded",
)

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

FALLBACK_DRINK_SVG = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300' viewBox='0 0 400 300'>"
    "<rect width='400' height='300' fill='%23E8EFE6'/>"
    "<circle cx='200' cy='150' r='82' fill='%23789879' opacity='0.22'/>"
    "<path d='M155 95 L245 95 L233 225 C232 234 224 240 215 240 L185 240 C176 240 168 234 167 225 Z' "
    "fill='%23FFFFFF' stroke='%23527B55' stroke-width='6'/>"
    "<rect x='148' y='83' width='104' height='14' rx='7' fill='%23527B55'/>"
    "<path d='M212 83 L228 45 L240 49 L223 83 Z' fill='%23B99B7B'/>"
    "<circle cx='188' cy='198' r='7' fill='%23527B55'/>"
    "<circle cx='208' cy='208' r='7' fill='%23527B55'/>"
    "<circle cx='198' cy='180' r='6' fill='%23B99B7B'/>"
    "</svg>"
)


def get_config(key: str) -> str:
    """Đọc cấu hình ưu tiên từ st.secrets (Streamlit Cloud) sau đó đến biến môi trường (.env)."""
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return str(os.getenv(key, "")).strip()


SUPABASE_URL = get_config("SUPABASE_URL")
SUPABASE_ANON_KEY = get_config("SUPABASE_ANON_KEY")


# ============================================================================
# 2. CSS TÙY CHỈNH GIAO DIỆN (XANH LÁ NHẠT, TRẮNG KEM, NÂU NHẠT, RESPONSIVE)
# ============================================================================
def inject_custom_css():
    st.markdown(
        """
        <style>
        /* Nền tổng thể & font chữ */
        .stApp {
            background-color: #F7F8F2;
            color: #243326;
        }
        [data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E3E8DF;
        }
        /* Header thương hiệu */
        .brand-banner {
            background: linear-gradient(135deg, #527B55 0%, #789879 100%);
            color: #FFFFFF;
            padding: 1rem 1.35rem;
            border-radius: 14px;
            margin-bottom: 1.1rem;
            box-shadow: 0 4px 14px rgba(82, 123, 85, 0.16);
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.5rem;
        }
        .brand-banner h1 {
            margin: 0;
            font-size: 1.45rem;
            font-weight: 800;
            letter-spacing: 0.4px;
            color: #FFFFFF;
        }
        .brand-banner p {
            margin: 0.15rem 0 0 0;
            font-size: 0.88rem;
            color: #F2F6F1;
        }
        .role-pill {
            background-color: rgba(255, 255, 255, 0.2);
            border: 1px solid rgba(255, 255, 255, 0.35);
            padding: 0.35rem 0.85rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            color: #FFFFFF;
        }
        /* Thẻ sản phẩm */
        .drink-card {
            background-color: #FFFFFF;
            border: 1px solid #E4EAE1;
            border-radius: 14px;
            padding: 0.75rem;
            box-shadow: 0 3px 10px rgba(82, 123, 85, 0.07);
            transition: transform 0.15s ease, box-shadow 0.15s ease;
            margin-bottom: 0.4rem;
        }
        .drink-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(82, 123, 85, 0.14);
            border-color: #789879;
        }
        .drink-img-wrap {
            width: 100%;
            height: 145px;
            border-radius: 10px;
            overflow: hidden;
            background-color: #EEF3EC;
            margin-bottom: 0.6rem;
        }
        .drink-img-wrap img {
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
        }
        .drink-title {
            font-weight: 700;
            font-size: 0.98rem;
            color: #243326;
            line-height: 1.3;
            min-height: 2.55rem;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }
        .drink-price {
            font-weight: 800;
            font-size: 1.02rem;
            color: #527B55;
            margin-top: 0.2rem;
        }
        /* Thẻ giỏ hàng & khung trắng */
        .panel-box {
            background-color: #FFFFFF;
            border: 1px solid #E4EAE1;
            border-radius: 14px;
            padding: 1rem 1.15rem;
            box-shadow: 0 3px 12px rgba(82, 123, 85, 0.07);
            margin-bottom: 0.85rem;
        }
        .cart-header {
            font-size: 1.12rem;
            font-weight: 800;
            color: #527B55;
            border-bottom: 2px solid #EEF3EC;
            padding-bottom: 0.55rem;
            margin-bottom: 0.75rem;
        }
        .qty-badge {
            text-align: center;
            font-weight: 800;
            font-size: 1rem;
            color: #243326;
            background-color: #F7F8F2;
            border: 1px solid #DCE4D8;
            border-radius: 8px;
            padding: 0.32rem 0.2rem;
        }
        .accent-tag {
            display: inline-block;
            background-color: #B99B7B;
            color: #FFFFFF;
            font-size: 0.76rem;
            font-weight: 700;
            padding: 0.18rem 0.55rem;
            border-radius: 6px;
        }
        /* Nút bấm chính */
        .stButton > button[kind="primary"] {
            background-color: #527B55 !important;
            border-color: #527B55 !important;
            color: #FFFFFF !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #426645 !important;
            border-color: #426645 !important;
        }
        .stButton > button {
            border-radius: 10px !important;
        }
        /* Metric cards */
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E4EAE1;
            border-left: 5px solid #527B55;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            box-shadow: 0 2px 8px rgba(82, 123, 85, 0.06);
        }
        /* Responsive: Mobile lưới 2 cột cho danh sách sản phẩm, giỏ hàng tự xuống dưới */
        @media (max-width: 768px) {
            .drink-img-wrap {
                height: 115px;
            }
            .drink-title {
                font-size: 0.9rem;
                min-height: 2.35rem;
            }
            .product-grid-marker + div [data-testid="stHorizontalBlock"] {
                flex-direction: row !important;
                flex-wrap: wrap !important;
                gap: 0.5rem !important;
            }
            .product-grid-marker + div [data-testid="stHorizontalBlock"] > [data-testid="column"] {
                width: calc(50% - 0.3rem) !important;
                flex: 0 0 calc(50% - 0.3rem) !important;
                min-width: calc(50% - 0.3rem) !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ============================================================================
# 3. TIỆN ÍCH ĐỊNH DẠNG & THỜI GIAN VIỆT NAM
# ============================================================================
def format_vnd(amount) -> str:
    try:
        val = int(round(float(amount or 0)))
    except (ValueError, TypeError):
        val = 0
    return f"{val:,}".replace(",", ".") + "đ"


def now_vn() -> datetime:
    return datetime.now(VN_TZ)


def to_vn_time(iso_str: str) -> datetime:
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo("UTC"))
    return dt.astimezone(VN_TZ)


def generate_order_code() -> str:
    stamp = now_vn().strftime("%Y%m%d-%H%M%S")
    rand_part = random.randint(100, 999)
    return f"DH-{stamp}-{rand_part}"


# ============================================================================
# 4. KẾT NỐI SUPABASE & QUẢN LÝ PHIÊN ĐĂNG NHẬP (RBAC + RLS)
# ============================================================================
def create_anon_client() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)


def get_authed_client() -> Client:
    """Trả về Supabase client gắn JWT của user hiện tại trong session_state để RLS thực thi."""
    client = create_anon_client()
    access_token = st.session_state.get("access_token")
    refresh_token = st.session_state.get("refresh_token")
    if access_token and refresh_token:
        try:
            client.auth.set_session(access_token, refresh_token)
            sess = client.auth.get_session()
            if sess and sess.access_token:
                st.session_state["access_token"] = sess.access_token
                st.session_state["refresh_token"] = sess.refresh_token
        except Exception:
            pass
    return client


def clear_auth_session():
    keys_to_clear = [
        "access_token",
        "refresh_token",
        "user_profile",
        "cart",
        "order_code",
        "order_note",
        "checkout_idempotency_key",
        "sidebar_navigation",
    ]
    for k in keys_to_clear:
        st.session_state.pop(k, None)


def logout_user():
    try:
        if st.session_state.get("access_token"):
            client = get_authed_client()
            client.auth.sign_out()
    except Exception:
        pass
    clear_auth_session()
    st.rerun()


def sync_current_profile() -> dict | None:
    """Tải lại profile từ database trên mỗi lần tải trang để kiểm tra khóa tài khoản tức thì."""
    access_token = st.session_state.get("access_token")
    cached_prof = st.session_state.get("user_profile")
    if not access_token or not cached_prof:
        return None
    try:
        client = get_authed_client()
        res = (
            client.table("profiles")
            .select("id,email,full_name,role,is_active,created_at")
            .eq("id", cached_prof["id"])
            .maybe_single()
            .execute()
        )
        prof = res.data if res else None
        if not prof or not prof.get("is_active", False):
            clear_auth_session()
            st.error("Tài khoản của bạn đã bị khóa hoặc không còn tồn tại. Vui lòng liên hệ chủ cửa hàng.")
            st.stop()
        st.session_state["user_profile"] = prof
        return prof
    except Exception:
        return cached_prof


def init_cart_state():
    if "cart" not in st.session_state:
        st.session_state["cart"] = {}
    if "order_code" not in st.session_state or not st.session_state["order_code"]:
        st.session_state["order_code"] = generate_order_code()
    if "order_note" not in st.session_state:
        st.session_state["order_note"] = ""
    if "checkout_idempotency_key" not in st.session_state:
        st.session_state["checkout_idempotency_key"] = str(uuid.uuid4())


def reset_cart_after_success():
    st.session_state["cart"] = {}
    st.session_state["order_note"] = ""
    st.session_state["order_code"] = generate_order_code()
    st.session_state["checkout_idempotency_key"] = str(uuid.uuid4())


def update_cart_qty(product_id: str, delta: int):
    cart = st.session_state.setdefault("cart", {})
    new_qty = cart.get(product_id, 0) + delta
    if new_qty <= 0:
        cart.pop(product_id, None)
    else:
        cart[product_id] = min(new_qty, 999)


# ============================================================================
# 5. TRANG ĐĂNG NHẬP
# ============================================================================
def render_login_page():
    st.markdown(
        """
        <div class="brand-banner">
            <div>
                <h1>🧋 DRINK MANAGEMENT SYSTEM</h1>
                <p>Hệ thống quản lý bán hàng & điều hành cửa hàng đồ uống chuyên nghiệp</p>
            </div>
            <span class="role-pill">Cổng đăng nhập nội bộ</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, col_center, _ = st.columns([1, 1.35, 1])
    with col_center:
        st.markdown('<div class="panel-box">', unsafe_allow_html=True)
        st.subheader("Đăng nhập hệ thống")
        st.caption("Sử dụng tài khoản Nhân viên (STAFF) hoặc Chủ cửa hàng (OWNER) được cấp.")

        with st.form("login_form", clear_on_submit=False):
            email = st.text_input("Email đăng nhập", placeholder="nhanvien@cuahang.vn")
            password = st.text_input("Mật khẩu", type="password", placeholder="••••••••••")
            submitted = st.form_submit_button("Đăng nhập", type="primary", use_container_width=True)

            if submitted:
                clean_email = email.strip()
                if not clean_email or not password:
                    st.warning("Vui lòng nhập đầy đủ email và mật khẩu.")
                else:
                    with st.spinner("Đang xác thực tài khoản..."):
                        try:
                            client = create_anon_client()
                            auth_res = client.auth.sign_in_with_password(
                                {"email": clean_email, "password": password}
                            )
                            if not auth_res or not auth_res.user or not auth_res.session:
                                st.error("Đăng nhập không thành công. Vui lòng thử lại.")
                            else:
                                client.auth.set_session(
                                    auth_res.session.access_token,
                                    auth_res.session.refresh_token,
                                )
                                prof_res = (
                                    client.table("profiles")
                                    .select("id,email,full_name,role,is_active,created_at")
                                    .eq("id", auth_res.user.id)
                                    .maybe_single()
                                    .execute()
                                )
                                prof = prof_res.data if prof_res else None
                                if not prof:
                                    client.auth.sign_out()
                                    st.error("Tài khoản chưa được thiết lập hồ sơ phân quyền trong hệ thống.")
                                elif not prof.get("is_active", False):
                                    client.auth.sign_out()
                                    st.error("Tài khoản của bạn đã bị khóa. Vui lòng liên hệ chủ cửa hàng.")
                                else:
                                    st.session_state["access_token"] = auth_res.session.access_token
                                    st.session_state["refresh_token"] = auth_res.session.refresh_token
                                    st.session_state["user_profile"] = prof
                                    init_cart_state()
                                    st.rerun()
                        except Exception:
                            st.error("Email hoặc mật khẩu không chính xác, hoặc tài khoản chưa được xác nhận.")
        st.markdown("</div>", unsafe_allow_html=True)


# ============================================================================
# 6. THÀNH PHẦN GIỎ HÀNG & XÁC NHẬN ĐƠN HÀNG
# ============================================================================
def render_cart_panel(products_map: dict, client: Client, compact: bool = True):
    init_cart_state()
    cart: dict = st.session_state["cart"]

    st.markdown('<div class="panel-box">', unsafe_allow_html=True)
    st.markdown('<div class="cart-header">🛒 Giỏ hàng hiện tại</div>', unsafe_allow_html=True)

    # Mã đơn hàng (tự động tạo, cho phép chỉnh sửa nếu cần)
    col_code, col_regen = st.columns([4, 1])
    with col_code:
        st.session_state["order_code"] = st.text_input(
            "Mã đơn hàng",
            value=st.session_state["order_code"],
            key=f"order_code_input_{compact}",
            help="Mã đơn được tạo tự động, có thể chỉnh sửa nếu cần.",
        )
    with col_regen:
        st.markdown("<div style='height: 1.72rem'></div>", unsafe_allow_html=True)
        if st.button("🔄", key=f"regen_code_{compact}", help="Tạo mã đơn mới"):
            st.session_state["order_code"] = generate_order_code()
            st.rerun()

    # Lọc các sản phẩm còn hợp lệ trong giỏ
    valid_items = []
    stale_ids = []
    for pid, qty in cart.items():
        prod = products_map.get(pid)
        if not prod or not prod.get("is_active", True):
            stale_ids.append(pid)
        elif qty > 0:
            valid_items.append((prod, int(qty)))

    if stale_ids:
        for sid in stale_ids:
            cart.pop(sid, None)
        st.warning("Một số món đã ngừng kinh doanh nên đã được tự động loại khỏi giỏ hàng.")

    if not valid_items:
        st.info("Chưa có đồ uống nào trong giỏ. Hãy chọn món từ thực đơn.")
        st.markdown("</div>", unsafe_allow_html=True)
        return

    total_cups = 0
    total_amount = 0

    for prod, qty in valid_items:
        pid = prod["id"]
        unit_price = int(prod["price"])
        line_total = unit_price * qty
        total_cups += qty
        total_amount += line_total

        c_name, c_ctrl, c_sub = st.columns([2.4, 1.8, 1.3])
        with c_name:
            st.markdown(f"**{prod['name']}**")
            st.caption(f"Đơn giá: {format_vnd(unit_price)}")
        with c_ctrl:
            b1, b2, b3, b4 = st.columns([1, 1, 1, 1])
            if b1.button("−", key=f"c_dec_{compact}_{pid}", use_container_width=True):
                update_cart_qty(pid, -1)
                st.rerun()
            b2.markdown(f"<div class='qty-badge'>{qty}</div>", unsafe_allow_html=True)
            if b3.button("+", key=f"c_inc_{compact}_{pid}", use_container_width=True):
                update_cart_qty(pid, 1)
                st.rerun()
            if b4.button("🗑️", key=f"c_del_{compact}_{pid}", help="Xóa món", use_container_width=True):
                cart.pop(pid, None)
                st.rerun()
        with c_sub:
            st.markdown(
                f"<div style='text-align:right; font-weight:700; color:#527B55; padding-top:0.35rem;'>{format_vnd(line_total)}</div>",
                unsafe_allow_html=True,
            )
        st.markdown("<hr style='margin:0.4rem 0; border-color:#EEF3EC;'>", unsafe_allow_html=True)

    # Tổng kết số ly & tổng tiền
    m1, m2 = st.columns(2)
    m1.metric("Tổng số ly", f"{total_cups} ly")
    m2.metric("Tổng tiền đơn hàng", format_vnd(total_amount))

    st.session_state["order_note"] = st.text_area(
        "Ghi chú đơn hàng",
        value=st.session_state["order_note"],
        key=f"note_input_{compact}",
        placeholder="Ví dụ: Ít đá, 50% đường, mang đi...",
        height=72,
    )

    btn_confirm, btn_clear = st.columns([2.4, 1])
    confirm_clicked = btn_confirm.button(
        "✅ XÁC NHẬN ĐƠN HÀNG",
        type="primary",
        key=f"confirm_order_{compact}",
        use_container_width=True,
    )
    clear_clicked = btn_clear.button(
        "Xóa giỏ",
        key=f"clear_cart_{compact}",
        use_container_width=True,
    )

    if clear_clicked:
        st.session_state["cart"] = {}
        st.session_state["order_note"] = ""
        st.rerun()

    if confirm_clicked:
        clean_code = str(st.session_state.get("order_code", "")).strip()
        if not clean_code:
            st.error("Mã đơn hàng không được để trống.")
        else:
            items_payload = [
                {"product_id": prod["id"], "quantity": int(qty)}
                for prod, qty in valid_items
            ]
            with st.spinner("Đang lưu đơn hàng vào hệ thống..."):
                try:
                    rpc_res = client.rpc(
                        "create_order_atomic",
                        {
                            "p_idempotency_key": st.session_state["checkout_idempotency_key"],
                            "p_order_code": clean_code,
                            "p_note": st.session_state["order_note"],
                            "p_items": items_payload,
                        },
                    ).execute()
                    created = (
                        rpc_res.data[0]
                        if isinstance(rpc_res.data, list) and rpc_res.data
                        else rpc_res.data
                    )
                    saved_code = created.get("order_code", clean_code) if isinstance(created, dict) else clean_code
                    saved_amt = format_vnd(created.get("total_amount", total_amount)) if isinstance(created, dict) else format_vnd(total_amount)
                    reset_cart_after_success()
                    st.session_state["last_order_success"] = (
                        f"Đã xác nhận thành công đơn hàng **{saved_code}** — Tổng thu: **{saved_amt}**!"
                    )
                    st.rerun()
                except Exception as exc:
                    err_msg = str(exc)
                    if "đã tồn tại" in err_msg:
                        st.error(f"Mã đơn hàng '{clean_code}' đã tồn tại. Vui lòng đổi mã đơn rồi thử lại.")
                    elif "ngừng kinh doanh" in err_msg:
                        st.error("Có sản phẩm vừa ngừng kinh doanh. Vui lòng kiểm tra lại giỏ hàng.")
                    elif "bị khóa" in err_msg:
                        st.error("Tài khoản của bạn đã bị khóa.")
                    else:
                        st.error(f"Không thể lưu đơn hàng (giỏ hàng vẫn được giữ nguyên): {err_msg}")

    st.markdown("</div>", unsafe_allow_html=True)


# ============================================================================
# 7. TRANG ĐẶT MÓN (POS - NHÂN VIÊN & CHỦ CỬA HÀNG)
# ============================================================================
def render_pos_page(profile: dict, client: Client):
    init_cart_state()

    if st.session_state.get("last_order_success"):
        st.success(st.session_state.pop("last_order_success"))

    try:
        prod_res = (
            client.table("products")
            .select("id,name,price,image_url,is_active")
            .eq("is_active", True)
            .order("name")
            .execute()
        )
        products = prod_res.data or []
    except Exception as exc:
        st.error(f"Không tải được danh sách đồ uống: {exc}")
        return

    products_map = {p["id"]: p for p in products}

    col_menu, col_cart = st.columns([1.85, 1.15], gap="large")

    with col_menu:
        search_q = st.text_input(
            "🔍 Tìm kiếm đồ uống",
            placeholder="Nhập tên đồ uống (ví dụ: Trà sữa, Matcha, Nước ép cam...)",
        ).strip().lower()

        filtered = [p for p in products if search_q in p["name"].lower()] if search_q else products

        if not filtered:
            st.info("Không tìm thấy đồ uống phù hợp với từ khóa tìm kiếm.")
        else:
            st.markdown('<div class="product-grid-marker"></div>', unsafe_allow_html=True)
            cols_per_row = 3
            for idx in range(0, len(filtered), cols_per_row):
                row_items = filtered[idx : idx + cols_per_row]
                cols = st.columns(cols_per_row, gap="small")
                for col, prod in zip(cols, row_items):
                    pid = prod["id"]
                    qty = st.session_state["cart"].get(pid, 0)
                    img_url = prod.get("image_url") or FALLBACK_DRINK_SVG
                    with col:
                        st.markdown(
                            f"""
                            <div class="drink-card">
                                <div class="drink-img-wrap">
                                    <img src="{img_url}" alt="{prod['name']}" onerror="this.onerror=null;this.src='{FALLBACK_DRINK_SVG}';"/>
                                </div>
                                <div class="drink-title">{prod['name']}</div>
                                <div class="drink-price">{format_vnd(prod['price'])}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                        b_dec, b_qty, b_inc = st.columns([1, 1.1, 1])
                        if b_dec.button("−", key=f"pos_dec_{pid}", use_container_width=True):
                            update_cart_qty(pid, -1)
                            st.rerun()
                        b_qty.markdown(f"<div class='qty-badge'>{qty}</div>", unsafe_allow_html=True)
                        if b_inc.button("+", key=f"pos_inc_{pid}", type="primary", use_container_width=True):
                            update_cart_qty(pid, 1)
                            st.rerun()

    with col_cart:
        render_cart_panel(products_map, client, compact=True)

    # Hiển thị nhanh đơn hàng của chính nhân viên trong ngày (RLS tự động lọc chỉ đơn của staff_id = auth.uid())
    if profile.get("role") == "staff":
        with st.expander("📋 Đơn hàng của tôi hôm nay", expanded=False):
            try:
                today_start = now_vn().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
                my_orders_res = (
                    client.table("orders")
                    .select("order_code,created_at,total_quantity,total_amount,status,note,order_items(product_name,quantity,unit_price,line_total)")
                    .gte("created_at", today_start)
                    .order("created_at", desc=True)
                    .execute()
                )
                my_orders = my_orders_res.data or []
                if not my_orders:
                    st.caption("Bạn chưa tạo đơn hàng nào trong hôm nay.")
                else:
                    for o in my_orders:
                        t_str = to_vn_time(o["created_at"]).strftime("%H:%M:%S")
                        status_label = "✅ Đã xác nhận" if o["status"] == "confirmed" else "❌ Đã hủy"
                        items_desc = ", ".join(
                            f"{it['product_name']} (x{it['quantity']})" for it in o.get("order_items", [])
                        )
                        st.markdown(
                            f"- **{o['order_code']}** ({t_str}) — {o['total_quantity']} ly — **{format_vnd(o['total_amount'])}** — {status_label}  \n"
                            f"  <span style='color:#5A6B5C; font-size:0.86rem;'>{items_desc}</span>",
                            unsafe_allow_html=True,
                        )
            except Exception as exc:
                st.error(f"Không tải được lịch sử đơn cá nhân: {exc}")


def render_cart_only_page(client: Client):
    """Trang Giỏ hàng chuyên biệt (tiện thao tác nhanh trên điện thoại)."""
    try:
        prod_res = (
            client.table("products")
            .select("id,name,price,image_url,is_active")
            .eq("is_active", True)
            .order("name")
            .execute()
        )
        products_map = {p["id"]: p for p in (prod_res.data or [])}
    except Exception as exc:
        st.error(f"Không tải được dữ liệu sản phẩm: {exc}")
        return

    _, col_mid, _ = st.columns([0.2, 2.6, 0.2])
    with col_mid:
        render_cart_panel(products_map, client, compact=False)


# ============================================================================
# 8. TIỆN ÍCH LỌC THỜI GIAN & TẢI DỮ LIỆU BÁO CÁO (CHỈ OWNER)
# ============================================================================
def render_date_range_selector(key_prefix: str) -> tuple[date, date]:
    today = now_vn().date()
    preset = st.selectbox(
        "Khoảng thời gian thống kê (Múi giờ Việt Nam)",
        [
            "Hôm nay",
            "Hôm qua",
            "7 ngày gần nhất",
            "30 ngày gần nhất",
            "Tháng hiện tại",
            "Tùy chỉnh ngày bắt đầu và kết thúc",
        ],
        key=f"{key_prefix}_preset",
    )
    if preset == "Hôm nay":
        return today, today
    if preset == "Hôm qua":
        yest = today - timedelta(days=1)
        return yest, yest
    if preset == "7 ngày gần nhất":
        return today - timedelta(days=6), today
    if preset == "30 ngày gần nhất":
        return today - timedelta(days=29), today
    if preset == "Tháng hiện tại":
        return today.replace(day=1), today

    c1, c2 = st.columns(2)
    start_d = c1.date_input("Từ ngày", value=today - timedelta(days=6), key=f"{key_prefix}_start")
    end_d = c2.date_input("Đến ngày", value=today, key=f"{key_prefix}_end")
    if start_d > end_d:
        st.warning("Ngày bắt đầu lớn hơn ngày kết thúc, hệ thống tự động hoán đổi.")
        return end_d, start_d
    return start_d, end_d


def fetch_orders_in_range(client: Client, start_d: date, end_d: date) -> list[dict]:
    start_dt = datetime(start_d.year, start_d.month, start_d.day, 0, 0, 0, tzinfo=VN_TZ)
    end_dt = datetime(end_d.year, end_d.month, end_d.day, 0, 0, 0, tzinfo=VN_TZ) + timedelta(days=1)
    res = (
        client.table("orders")
        .select(
            "id,order_code,staff_id,staff_name,note,total_quantity,total_amount,status,"
            "created_at,cancelled_at,cancelled_by,cancel_reason,"
            "order_items(id,product_id,product_name,unit_price,quantity,line_total)"
        )
        .gte("created_at", start_dt.isoformat())
        .lt("created_at", end_dt.isoformat())
        .order("created_at", desc=True)
        .execute()
    )
    return res.data or []


# ============================================================================
# 9. DASHBOARD CHỦ CỬA HÀNG & QUẢN LÝ DOANH THU
# ============================================================================
def render_dashboard_page(client: Client, is_revenue_detail: bool = False):
    title = "💰 Quản lý doanh thu chi tiết" if is_revenue_detail else "📊 Tổng quan kinh doanh (Dashboard)"
    st.subheader(title)

    start_d, end_d = render_date_range_selector("dash" if not is_revenue_detail else "rev")

    try:
        orders = fetch_orders_in_range(client, start_d, end_d)
    except Exception as exc:
        st.error(f"Không thể tải dữ liệu báo cáo: {exc}")
        return

    confirmed = [o for o in orders if o.get("status") == "confirmed"]
    cancelled = [o for o in orders if o.get("status") == "cancelled"]

    total_rev = sum(int(o["total_amount"]) for o in confirmed)
    total_cups = sum(int(o["total_quantity"]) for o in confirmed)
    total_orders = len(confirmed)
    avg_order = round(total_rev / total_orders) if total_orders > 0 else 0

    label_suffix = "hôm nay" if (start_d == end_d == now_vn().date()) else f"({start_d.strftime('%d/%m')} - {end_d.strftime('%d/%m')})"

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(f"Tổng doanh thu {label_suffix}", format_vnd(total_rev))
    k2.metric("Tổng số ly đã bán", f"{total_cups:,}".replace(",", ".") + " ly")
    k3.metric("Tổng số đơn hàng", f"{total_orders} đơn")
    k4.metric("Giá trị trung bình / đơn", format_vnd(avg_order))

    if cancelled:
        cancelled_val = sum(int(o["total_amount"]) for o in cancelled)
        st.caption(
            f"ℹ️ Đã loại trừ {len(cancelled)} đơn hàng bị hủy (tổng giá trị hủy: {format_vnd(cancelled_val)}) khỏi doanh thu."
        )

    st.markdown("---")

    if not confirmed:
        st.info("Chưa có đơn hàng đã xác nhận nào trong khoảng thời gian đã chọn.")
        return

    rows = []
    for o in confirmed:
        dt_vn = to_vn_time(o["created_at"])
        iso_cal = dt_vn.isocalendar()
        rows.append(
            {
                "Ngày": dt_vn.strftime("%Y-%m-%d"),
                "Ngày hiển thị": dt_vn.strftime("%d/%m/%Y"),
                "Tuần": f"Tuần {iso_cal.week:02d}/{iso_cal.year}",
                "Tháng": dt_vn.strftime("%m/%Y"),
                "Doanh thu": int(o["total_amount"]),
                "Số ly": int(o["total_quantity"]),
                "Số đơn": 1,
            }
        )
    df = pd.DataFrame(rows)

    chart_mode = st.radio(
        "Chế độ xem biểu đồ doanh thu",
        [
            "Doanh thu theo ngày",
            "Doanh thu theo tuần",
            "Doanh thu theo tháng",
            "So sánh doanh thu giữa các ngày",
        ],
        horizontal=True,
        key=f"chart_mode_{is_revenue_detail}",
    )

    if chart_mode == "Doanh thu theo ngày":
        agg = df.groupby(["Ngày", "Ngày hiển thị"], as_index=False).agg(
            {"Doanh thu": "sum", "Số ly": "sum", "Số đơn": "sum"}
        ).sort_values("Ngày")
        fig = px.area(
            agg,
            x="Ngày hiển thị",
            y="Doanh thu",
            markers=True,
            title="Xu hướng doanh thu theo ngày",
            color_discrete_sequence=["#527B55"],
        )
        fig.update_traces(fillcolor="rgba(120, 152, 121, 0.25)")
    elif chart_mode == "Doanh thu theo tuần":
        agg = df.groupby("Tuần", as_index=False).agg(
            {"Doanh thu": "sum", "Số ly": "sum", "Số đơn": "sum"}
        ).sort_values("Tuần")
        fig = px.bar(
            agg,
            x="Tuần",
            y="Doanh thu",
            text_auto=True,
            title="Doanh thu tổng hợp theo tuần",
            color_discrete_sequence=["#789879"],
        )
    elif chart_mode == "Doanh thu theo tháng":
        agg = df.groupby("Tháng", as_index=False).agg(
            {"Doanh thu": "sum", "Số ly": "sum", "Số đơn": "sum"}
        ).sort_values("Tháng")
        fig = px.bar(
            agg,
            x="Tháng",
            y="Doanh thu",
            text_auto=True,
            title="Doanh thu tổng hợp theo tháng",
            color_discrete_sequence=["#527B55"],
        )
    else:
        agg = df.groupby(["Ngày", "Ngày hiển thị"], as_index=False).agg(
            {"Doanh thu": "sum", "Số ly": "sum", "Số đơn": "sum"}
        ).sort_values("Ngày")
        fig = px.bar(
            agg,
            x="Ngày hiển thị",
            y="Doanh thu",
            color="Doanh thu",
            color_continuous_scale=["#B99B7B", "#789879", "#527B55"],
            title="So sánh doanh thu giữa các ngày",
        )

    fig.update_layout(
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        font=dict(color="#243326"),
        yaxis_title="Doanh thu (VNĐ)",
        xaxis_title="",
        margin=dict(l=20, r=20, t=50, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)

    if is_revenue_detail:
        st.markdown("#### Bảng tổng hợp doanh thu chi tiết")
        summary_df = df.groupby(["Ngày", "Ngày hiển thị"], as_index=False).agg(
            {"Số đơn": "sum", "Số ly": "sum", "Doanh thu": "sum"}
        ).sort_values("Ngày", ascending=False)
        summary_df["Doanh thu (VNĐ)"] = summary_df["Doanh thu"].apply(format_vnd)
        st.dataframe(
            summary_df[["Ngày hiển thị", "Số đơn", "Số ly", "Doanh thu (VNĐ)"]],
            use_container_width=True,
            hide_index=True,
        )
        csv_bytes = summary_df[["Ngày hiển thị", "Số đơn", "Số ly", "Doanh thu"]].to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "📥 Xuất báo cáo doanh thu (.CSV)",
            data=csv_bytes,
            file_name=f"bao_cao_doanh_thu_{start_d}_{end_d}.csv",
            mime="text/csv",
        )


# ============================================================================
# 10. THỐNG KÊ SẢN PHẨM (CHỈ OWNER)
# ============================================================================
def render_product_analytics_page(client: Client):
    st.subheader("🥤 Thống kê hiệu quả sản phẩm")
    start_d, end_d = render_date_range_selector("prod_stat")

    try:
        orders = fetch_orders_in_range(client, start_d, end_d)
        all_prods_res = client.table("products").select("id,name,is_active").execute()
        all_prods = {p["id"]: p for p in (all_prods_res.data or [])}
    except Exception as exc:
        st.error(f"Không tải được dữ liệu thống kê sản phẩm: {exc}")
        return

    confirmed = [o for o in orders if o.get("status") == "confirmed"]
    if not confirmed:
        st.info("Chưa có dữ liệu đơn hàng trong khoảng thời gian đã chọn để thống kê sản phẩm.")
        return

    stats_map: dict[str, dict] = {}
    grand_revenue = 0

    for o in confirmed:
        for it in o.get("order_items", []):
            pid = it.get("product_id") or it.get("product_name")
            p_info = all_prods.get(it.get("product_id"), {})
            is_active = p_info.get("is_active", True)
            display_name = it["product_name"] if is_active else f"{it['product_name']} (Ngừng KD)"

            entry = stats_map.setdefault(
                pid,
                {
                    "Tên sản phẩm": display_name,
                    "Số ly đã bán": 0,
                    "Doanh thu": 0,
                },
            )
            qty = int(it["quantity"])
            rev = int(it["line_total"])
            entry["Số ly đã bán"] += qty
            entry["Doanh thu"] += rev
            grand_revenue += rev

    if not stats_map:
        st.info("Chưa có dữ liệu sản phẩm bán ra.")
        return

    df_prod = pd.DataFrame(list(stats_map.values())).sort_values(
        by=["Số ly đã bán", "Doanh thu"], ascending=[False, False]
    )
    df_prod["Tỷ lệ đóng góp (%)"] = df_prod["Doanh thu"].apply(
        lambda r: round((r / grand_revenue) * 100, 2) if grand_revenue > 0 else 0.0
    )

    display_df = df_prod.copy()
    display_df["Doanh thu (VNĐ)"] = display_df["Doanh thu"].apply(format_vnd)
    display_df["Tỷ lệ đóng góp doanh thu"] = display_df["Tỷ lệ đóng góp (%)"].apply(lambda x: f"{x:.2f}%")

    st.markdown("#### Bảng xếp hạng sản phẩm (Sắp xếp theo số ly bán giảm dần)")
    st.dataframe(
        display_df[["Tên sản phẩm", "Số ly đã bán", "Doanh thu (VNĐ)", "Tỷ lệ đóng góp doanh thu"]],
        use_container_width=True,
        hide_index=True,
    )

    c_top, c_low = st.columns(2)
    with c_top:
        top5 = df_prod.head(5).sort_values("Số ly đã bán", ascending=True)
        fig_top = px.bar(
            top5,
            x="Số ly đã bán",
            y="Tên sản phẩm",
            orientation="h",
            text_auto=True,
            title="🏆 Top 5 sản phẩm bán chạy nhất",
            color_discrete_sequence=["#527B55"],
        )
        fig_top.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig_top, use_container_width=True)

    with c_low:
        bottom5 = df_prod.tail(5).sort_values("Số ly đã bán", ascending=False)
        fig_low = px.bar(
            bottom5,
            x="Số ly đã bán",
            y="Tên sản phẩm",
            orientation="h",
            text_auto=True,
            title="📉 Nhóm sản phẩm bán ít nhất",
            color_discrete_sequence=["#B99B7B"],
        )
        fig_low.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=10, r=10, t=45, b=10))
        st.plotly_chart(fig_low, use_container_width=True)

    fig_rev = px.bar(
        df_prod,
        x="Tên sản phẩm",
        y="Doanh thu",
        text_auto=True,
        title="💵 Doanh thu đóng góp theo từng sản phẩm",
        color="Doanh thu",
        color_continuous_scale=["#B99B7B", "#789879", "#527B55"],
    )
    fig_rev.update_layout(
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        yaxis_title="Doanh thu (VNĐ)",
        xaxis_title="",
        margin=dict(l=10, r=10, t=45, b=20),
    )
    st.plotly_chart(fig_rev, use_container_width=True)


# ============================================================================
# 11. QUẢN LÝ LỊCH SỬ ĐƠN HÀNG & HỦY ĐƠN AN TOÀN (CHỈ OWNER)
# ============================================================================
def render_order_history_page(client: Client):
    st.subheader("🧾 Quản lý lịch sử đơn hàng")

    try:
        staff_res = client.table("profiles").select("id,full_name,email").order("full_name").execute()
        staff_list = staff_res.data or []
    except Exception:
        staff_list = []

    f1, f2, f3, f4 = st.columns([1.4, 1.2, 1.3, 1.1])
    search_code = f1.text_input("Tìm theo mã đơn hàng", placeholder="Ví dụ: DH-2026...")
    filter_by_date = f2.checkbox("Lọc theo ngày cụ thể", value=False)
    selected_date = f3.date_input("Chọn ngày", value=now_vn().date(), disabled=not filter_by_date)

    staff_options = {"ALL": "Tất cả nhân viên"}
    for s in staff_list:
        staff_options[s["id"]] = f"{s['full_name']} ({s['email']})"
    selected_staff = f4.selectbox(
        "Lọc theo nhân viên",
        options=list(staff_options.keys()),
        format_func=lambda k: staff_options[k],
    )

    try:
        query = (
            client.table("orders")
            .select(
                "id,order_code,staff_id,staff_name,note,total_quantity,total_amount,status,"
                "created_at,cancelled_at,cancelled_by,cancel_reason,"
                "order_items(id,product_name,unit_price,quantity,line_total)"
            )
            .order("created_at", desc=True)
            .limit(300)
        )
        if filter_by_date:
            s_dt = datetime(selected_date.year, selected_date.month, selected_date.day, 0, 0, 0, tzinfo=VN_TZ)
            e_dt = s_dt + timedelta(days=1)
            query = query.gte("created_at", s_dt.isoformat()).lt("created_at", e_dt.isoformat())
        if selected_staff != "ALL":
            query = query.eq("staff_id", selected_staff)
        if search_code.strip():
            query = query.ilike("order_code", f"%{search_code.strip()}%")

        orders = query.execute().data or []
    except Exception as exc:
        st.error(f"Không thể tải lịch sử đơn hàng: {exc}")
        return

    if not orders:
        st.info("Không tìm thấy đơn hàng nào khớp với điều kiện lọc.")
        return

    st.caption(f"Hiển thị {len(orders)} đơn hàng gần nhất.")

    for o in orders:
        oid = o["id"]
        created_vn = to_vn_time(o["created_at"]).strftime("%d/%m/%Y %H:%M:%S")
        is_confirmed = o["status"] == "confirmed"
        badge = "🟢 Đã xác nhận" if is_confirmed else "🔴 Đã hủy"
        header = (
            f"{badge} | **{o['order_code']}** — {created_vn} — NV: **{o['staff_name']}** — "
            f"{o['total_quantity']} ly — **{format_vnd(o['total_amount'])}**"
        )
        with st.expander(header, expanded=False):
            c_info, c_action = st.columns([2.2, 1.3])
            with c_info:
                st.markdown(f"- **Mã đơn:** `{o['order_code']}`")
                st.markdown(f"- **Thời gian đặt:** {created_vn}")
                st.markdown(f"- **Nhân viên thực hiện:** {o['staff_name']}")
                if o.get("note"):
                    st.markdown(f"- **Ghi chú:** {o['note']}")

                items = o.get("order_items", [])
                if items:
                    df_items = pd.DataFrame(
                        [
                            {
                                "Tên sản phẩm": it["product_name"],
                                "Số lượng": it["quantity"],
                                "Đơn giá": format_vnd(it["unit_price"]),
                                "Thành tiền": format_vnd(it["line_total"]),
                            }
                            for it in items
                        ]
                    )
                    st.dataframe(df_items, use_container_width=True, hide_index=True)

            with c_action:
                if is_confirmed:
                    st.markdown("##### Hủy đơn hàng")
                    with st.form(f"cancel_form_{oid}"):
                        reason = st.text_input(
                            "Lý do hủy đơn (*)",
                            placeholder="Ví dụ: Khách đổi ý, nhập nhầm món...",
                        )
                        submit_cancel = st.form_submit_button("❌ Xác nhận hủy đơn", use_container_width=True)
                        if submit_cancel:
                            if not reason.strip():
                                st.warning("Vui lòng nhập lý do hủy đơn.")
                            else:
                                with st.spinner("Đang xử lý hủy đơn..."):
                                    try:
                                        client.rpc(
                                            "cancel_order_atomic",
                                            {"p_order_id": oid, "p_reason": reason.strip()},
                                        ).execute()
                                        st.success(f"Đã hủy đơn {o['order_code']} và cập nhật lại doanh thu.")
                                        st.rerun()
                                    except Exception as exc:
                                        st.error(f"Không thể hủy đơn: {exc}")
                else:
                    cancel_time = to_vn_time(o["cancelled_at"]).strftime("%d/%m/%Y %H:%M:%S") if o.get("cancelled_at") else "N/A"
                    st.error(
                        f"**Đơn hàng đã bị hủy**\n\n"
                        f"- Thời gian hủy: {cancel_time}\n"
                        f"- Lý do hủy: {o.get('cancel_reason') or 'Không ghi rõ'}"
                    )

            try:
                logs_res = (
                    client.table("audit_logs")
                    .select("action,details,created_at,profiles(full_name)")
                    .eq("entity_id", oid)
                    .order("created_at", desc=False)
                    .execute()
                )
                logs = logs_res.data or []
                if logs:
                    st.markdown("**📜 Lịch sử thao tác (Audit Log):**")
                    for lg in logs:
                        t_lg = to_vn_time(lg["created_at"]).strftime("%d/%m/%Y %H:%M:%S")
                        actor_name = (lg.get("profiles") or {}).get("full_name", "Hệ thống")
                        st.caption(f"• [{t_lg}] **{lg['action']}** bởi **{actor_name}** — Chi tiết: `{lg.get('details')}`")
            except Exception:
                pass


# ============================================================================
# 12. QUẢN LÝ SẢN PHẨM (CHỈ OWNER)
# ============================================================================
def render_product_management_page(client: Client):
    st.subheader("🍹 Quản lý danh mục đồ uống")

    tab_list, tab_add = st.tabs(["📋 Danh sách & Chỉnh sửa", "➕ Thêm đồ uống mới"])

    with tab_add:
        with st.form("add_product_form", clear_on_submit=True):
            new_name = st.text_input("Tên đồ uống (*)", placeholder="Ví dụ: Trà ô long kem cheese")
            new_price = st.number_input("Giá bán (VNĐ) (*)", min_value=0, max_value=100_000_000, step=1000, value=25000)
            new_img = st.text_input(
                "Đường dẫn hình ảnh (URL công khai)",
                placeholder="https://images.unsplash.com/...",
            )
            new_active = st.checkbox("Mở bán ngay", value=True)
            submitted_add = st.form_submit_button("Lưu sản phẩm mới", type="primary")

            if submitted_add:
                if not new_name.strip():
                    st.warning("Tên đồ uống không được để trống.")
                else:
                    try:
                        client.table("products").insert(
                            {
                                "name": new_name.strip(),
                                "price": int(new_price),
                                "image_url": new_img.strip(),
                                "is_active": bool(new_active),
                            }
                        ).execute()
                        st.success(f"Đã thêm món **{new_name.strip()}** thành công!")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Không thể thêm sản phẩm: {exc}")

    with tab_list:
        try:
            res = client.table("products").select("*").order("name").execute()
            products = res.data or []
        except Exception as exc:
            st.error(f"Không tải được danh sách sản phẩm: {exc}")
            return

        if not products:
            st.info("Chưa có sản phẩm nào trong hệ thống.")
            return

        st.caption("Lưu ý: Thay đổi giá bán chỉ áp dụng cho đơn hàng mới, không làm thay đổi lịch sử đơn hàng cũ.")

        for p in products:
            pid = p["id"]
            status_txt = "🟢 Đang bán" if p["is_active"] else "⏸️ Tạm ngừng"
            with st.expander(f"{status_txt} | **{p['name']}** — {format_vnd(p['price'])}", expanded=False):
                col_img, col_form = st.columns([1, 2.5])
                with col_img:
                    img_src = p.get("image_url") or FALLBACK_DRINK_SVG
                    st.markdown(
                        f"""
                        <div class="drink-img-wrap" style="height:160px;">
                            <img src="{img_src}" alt="{p['name']}" onerror="this.onerror=null;this.src='{FALLBACK_DRINK_SVG}';"/>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with col_form:
                    with st.form(f"edit_prod_{pid}"):
                        ed_name = st.text_input("Tên đồ uống", value=p["name"])
                        ed_price = st.number_input(
                            "Giá bán (VNĐ)",
                            min_value=0,
                            max_value=100_000_000,
                            step=1000,
                            value=int(p["price"]),
                        )
                        ed_img = st.text_input("URL hình ảnh", value=p.get("image_url") or "")
                        ed_active = st.checkbox("Đang kinh doanh (bỏ chọn để tạm ngừng)", value=bool(p["is_active"]))
                        save_btn = st.form_submit_button("💾 Lưu thay đổi", type="primary")

                        if save_btn:
                            if not ed_name.strip():
                                st.warning("Tên sản phẩm không được để trống.")
                            else:
                                try:
                                    client.table("products").update(
                                        {
                                            "name": ed_name.strip(),
                                            "price": int(ed_price),
                                            "image_url": ed_img.strip(),
                                            "is_active": bool(ed_active),
                                        }
                                    ).eq("id", pid).execute()
                                    st.success(f"Đã cập nhật **{ed_name.strip()}**.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Lỗi cập nhật sản phẩm: {exc}")


# ============================================================================
# 13. QUẢN LÝ NHÂN VIÊN (CHỈ OWNER - KHÔNG DÙNG SERVICE_ROLE KEY)
# ============================================================================
def render_staff_management_page(client: Client):
    st.subheader("👥 Quản lý tài khoản & hiệu suất nhân viên")

    try:
        prof_res = (
            client.table("profiles")
            .select("id,email,full_name,role,is_active,created_at")
            .order("created_at", desc=False)
            .execute()
        )
        profiles = prof_res.data or []

        orders_res = (
            client.table("orders")
            .select("id,order_code,staff_id,total_quantity,total_amount,status,created_at")
            .order("created_at", desc=True)
            .execute()
        )
        all_orders = orders_res.data or []
    except Exception as exc:
        st.error(f"Không tải được dữ liệu nhân viên: {exc}")
        return

    perf_map: dict[str, dict] = {}
    for o in all_orders:
        if o.get("status") == "confirmed":
            sid = o["staff_id"]
            st_entry = perf_map.setdefault(sid, {"orders": 0, "cups": 0, "revenue": 0})
            st_entry["orders"] += 1
            st_entry["cups"] += int(o["total_quantity"])
            st_entry["revenue"] += int(o["total_amount"])

    tab_overview, tab_create = st.tabs(["📊 Danh sách & Quản lý", "➕ Tạo tài khoản nhân viên"])

    with tab_create:
        st.info(
            "Tài khoản nhân viên được tạo trực tiếp qua Supabase Authentication với vai trò mặc định **STAFF** "
            "(an toàn, không lộ khóa quản trị)."
        )
        with st.form("create_staff_form", clear_on_submit=True):
            s_name = st.text_input("Họ và tên nhân viên (*)", placeholder="Nguyễn Văn A")
            s_email = st.text_input("Email đăng nhập (*)", placeholder="nva@cuahang.vn")
            s_pass = st.text_input("Mật khẩu khởi tạo (tối thiểu 8 ký tự) (*)", type="password")
            create_btn = st.form_submit_button("Tạo tài khoản nhân viên", type="primary")

            if create_btn:
                clean_name = s_name.strip()
                clean_email = s_email.strip()
                if not clean_name or not clean_email or len(s_pass) < 8:
                    st.warning("Vui lòng nhập họ tên, email hợp lệ và mật khẩu tối thiểu 8 ký tự.")
                else:
                    with st.spinner("Đang khởi tạo tài khoản..."):
                        try:
                            isolated_client = create_anon_client()
                            sign_res = isolated_client.auth.sign_up(
                                {
                                    "email": clean_email,
                                    "password": s_pass,
                                    "options": {"data": {"full_name": clean_name}},
                                }
                            )
                            new_user = sign_res.user if sign_res else None
                            if not new_user:
                                st.error("Không thể tạo tài khoản. Vui lòng thử lại.")
                            elif hasattr(new_user, "identities") and new_user.identities is not None and len(new_user.identities) == 0:
                                st.error("Email này đã tồn tại trong hệ thống.")
                            else:
                                client.rpc(
                                    "owner_sync_staff_profile",
                                    {
                                        "p_user_id": new_user.id,
                                        "p_email": clean_email,
                                        "p_full_name": clean_name,
                                    },
                                ).execute()
                                st.success(f"Đã tạo tài khoản nhân viên **{clean_name}** ({clean_email}) thành công!")
                                st.rerun()
                        except Exception as exc:
                            st.error(f"Lỗi khi tạo tài khoản nhân viên: {exc}")

    with tab_overview:
        summary_rows = []
        for p in profiles:
            p_stat = perf_map.get(p["id"], {"orders": 0, "cups": 0, "revenue": 0})
            summary_rows.append(
                {
                    "Tên nhân viên": p["full_name"],
                    "Email": p["email"],
                    "Vai trò": "Chủ cửa hàng" if p["role"] == "owner" else "Nhân viên",
                    "Trạng thái": "Hoạt động" if p["is_active"] else "Đã khóa",
                    "Ngày tạo": to_vn_time(p["created_at"]).strftime("%d/%m/%Y"),
                    "Số đơn đã thực hiện": p_stat["orders"],
                    "Tổng số ly đã bán": p_stat["cups"],
                }
            )
        st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

        st.markdown("#### Thao tác quản lý từng nhân viên")
        for p in profiles:
            if p["role"] != "staff":
                continue
            uid = p["id"]
            st_badge = "🟢 Đang hoạt động" if p["is_active"] else "🔒 Đã khóa"
            p_stat = perf_map.get(uid, {"orders": 0, "cups": 0})
            with st.expander(
                f"{st_badge} | **{p['full_name']}** ({p['email']}) — {p_stat['orders']} đơn / {p_stat['cups']} ly",
                expanded=False,
            ):
                c_edit, c_hist = st.columns([1.2, 1.8])
                with c_edit:
                    with st.form(f"staff_edit_{uid}"):
                        upd_name = st.text_input("Họ và tên", value=p["full_name"])
                        upd_active = st.checkbox("Cho phép hoạt động (bỏ chọn để khóa tài khoản)", value=bool(p["is_active"]))
                        if st.form_submit_button("Lưu thông tin", type="primary", use_container_width=True):
                            if not upd_name.strip():
                                st.warning("Tên nhân viên không được để trống.")
                            else:
                                try:
                                    client.table("profiles").update(
                                        {
                                            "full_name": upd_name.strip(),
                                            "is_active": bool(upd_active),
                                        }
                                    ).eq("id", uid).execute()
                                    st.success("Đã cập nhật trạng thái nhân viên.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Lỗi cập nhật: {exc}")

                with c_hist:
                    st.markdown("**Lịch sử đơn hàng của nhân viên (15 đơn gần nhất):**")
                    staff_orders = [o for o in all_orders if o["staff_id"] == uid][:15]
                    if not staff_orders:
                        st.caption("Nhân viên này chưa phát sinh đơn hàng nào.")
                    else:
                        for so in staff_orders:
                            t_str = to_vn_time(so["created_at"]).strftime("%d/%m %H:%M")
                            s_lbl = "✅" if so["status"] == "confirmed" else "❌"
                            st.caption(
                                f"{s_lbl} **{so['order_code']}** ({t_str}) — {so['total_quantity']} ly — {format_vnd(so['total_amount'])}"
                            )


# ============================================================================
# 14. TRANG CÀI ĐẶT HỆ THỐNG (OWNER)
# ============================================================================
def render_settings_page(profile: dict, client: Client):
    st.subheader("⚙️ Cài đặt hệ thống & Bảo mật tài khoản")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="panel-box">', unsafe_allow_html=True)
        st.markdown("#### Thông tin tài khoản quản trị")
        st.write(f"**Họ tên:** {profile['full_name']}")
        st.write(f"**Email:** {profile['email']}")
        st.write(f"**Vai trò:** `{profile['role'].upper()}`")
        st.write("**Múi giờ báo cáo:** `Asia/Ho_Chi_Minh (UTC+7)`")
        st.write("**Trạng thái kết nối Supabase:** 🟢 Đang hoạt động (RLS Enabled)")
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="panel-box">', unsafe_allow_html=True)
        st.markdown("#### Đổi mật khẩu đăng nhập")
        with st.form("change_pw_form", clear_on_submit=True):
            new_pw = st.text_input("Mật khẩu mới (tối thiểu 8 ký tự)", type="password")
            confirm_pw = st.text_input("Nhập lại mật khẩu mới", type="password")
            if st.form_submit_button("Cập nhật mật khẩu", type="primary"):
                if len(new_pw) < 8:
                    st.warning("Mật khẩu mới phải có ít nhất 8 ký tự.")
                elif new_pw != confirm_pw:
                    st.error("Mật khẩu xác nhận không khớp.")
                else:
                    try:
                        client.auth.update_user({"password": new_pw})
                        st.success("Đổi mật khẩu thành công!")
                    except Exception as exc:
                        st.error(f"Không thể đổi mật khẩu: {exc}")
        st.markdown("</div>", unsafe_allow_html=True)


# ============================================================================
# 15. ĐIỀU PHỐI ỨNG DỤNG CHÍNH
# ============================================================================
def main():
    inject_custom_css()

    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        st.error(
            "⚠️ Thiếu cấu hình kết nối Supabase (`SUPABASE_URL` và `SUPABASE_ANON_KEY`). "
            "Vui lòng thiết lập trong `.streamlit/secrets.toml` hoặc biến môi trường `.env`."
        )
        st.stop()

    profile = sync_current_profile()
    if not profile:
        render_login_page()
        return

    client = get_authed_client()
    role = profile.get("role", "staff")
    init_cart_state()

    total_cart_cups = sum(st.session_state.get("cart", {}).values())
    cart_label = f"Giỏ hàng ({total_cart_cups})" if total_cart_cups > 0 else "Giỏ hàng"

    with st.sidebar:
        st.markdown("### 🧋 DRINK MANAGEMENT")
        role_display = "👑 Chủ cửa hàng (OWNER)" if role == "owner" else "🧑‍🍳 Nhân viên (STAFF)"
        st.info(f"**{profile['full_name']}**\n\n{role_display}")

        if role == "owner":
            menu_items = [
                "Tổng quan",
                "Đặt món",
                "Quản lý doanh thu",
                "Thống kê sản phẩm",
                "Lịch sử đơn hàng",
                "Quản lý sản phẩm",
                "Quản lý nhân viên",
                "Cài đặt",
                "Đăng xuất",
            ]
        else:
            menu_items = [
                "Đặt món",
                cart_label,
                "Đăng xuất",
            ]

        selected = st.radio(
            "Danh mục chức năng",
            options=menu_items,
            key="sidebar_navigation",
        )

    if selected == "Đăng xuất":
        logout_user()
        return

    role_badge_txt = "CHỦ CỬA HÀNG" if role == "owner" else "NHÂN VIÊN BÁN HÀNG"
    st.markdown(
        f"""
        <div class="brand-banner">
            <div>
                <h1>DRINK MANAGEMENT SYSTEM</h1>
                <p>Xin chào, {profile['full_name']} • Thời gian hệ thống: {now_vn().strftime('%d/%m/%Y %H:%M')}</p>
            </div>
            <span class="role-pill">{role_badge_txt}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if role != "owner":
        if selected.startswith("Giỏ hàng"):
            render_cart_only_page(client)
        else:
            render_pos_page(profile, client)
    else:
        if selected == "Tổng quan":
            render_dashboard_page(client, is_revenue_detail=False)
        elif selected == "Đặt món":
            render_pos_page(profile, client)
        elif selected == "Quản lý doanh thu":
            render_dashboard_page(client, is_revenue_detail=True)
        elif selected == "Thống kê sản phẩm":
            render_product_analytics_page(client)
        elif selected == "Lịch sử đơn hàng":
            render_order_history_page(client)
        elif selected == "Quản lý sản phẩm":
            render_product_management_page(client)
        elif selected == "Quản lý nhân viên":
            render_staff_management_page(client)
        elif selected == "Cài đặt":
            render_settings_page(profile, client)


if __name__ == "__main__":
    main()
