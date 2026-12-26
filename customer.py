import streamlit as st
import requests
import json
import time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import links

st.set_page_config(page_title="NcBazar - Online Shopping Mega Store", page_icon="🛍️", layout="wide")

API_URL = links.sheetsLink
SELLER_URL = getattr(links, "sellersLink", "#")

with open("style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

@st.cache_data(ttl=60, show_spinner=False)
def fetch_sheet(sheet_name):
    try:
        res = requests.get(f"{API_URL}?sheet={sheet_name}", timeout=8)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return []

def fetch_sheet_fresh(sheet_name):
    try:
        res = requests.get(f"{API_URL}?sheet={sheet_name}", timeout=8)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return []

def fetch_all_parallel(sheet_list):
    with ThreadPoolExecutor(max_workers=len(sheet_list)) as executor:
        results = list(executor.map(fetch_sheet, sheet_list))
    return dict(zip(sheet_list, results))

def post_live_data(payload):
    try:
        res = requests.post(API_URL, data=json.dumps(payload), timeout=8)
        st.cache_data.clear()
        return res.status_code == 200
    except Exception:
        return False

def deduct_product_stocks(ordered_items_dict):
    fresh_products = fetch_sheet_fresh("Products")
    fresh_map = {str(p.get("ID")): p for p in fresh_products}
    for pid, bought_qty in ordered_items_dict.items():
        if pid in fresh_map:
            prod = fresh_map[pid]
            cur_stock = int(float(prod.get("Stock", 0)))
            new_stock = max(0, cur_stock - int(bought_qty))
            post_live_data({
                "sheet": "Products",
                "action": "updateCell",
                "rowIndex": prod["_rowIndex"],
                "colIndex": 7,
                "value": str(new_stock)
            })

if "cust_user" not in st.session_state:
    st.session_state.cust_user = st.query_params.get("user")
if "cust_name" not in st.session_state:
    st.session_state.cust_name = st.query_params.get("name")
if "page" not in st.session_state:
    st.session_state.page = "home"
if "selected_pid" not in st.session_state:
    st.session_state.selected_pid = None
if "selected_cat" not in st.session_state:
    st.session_state.selected_cat = "All"
if "cart" not in st.session_state:
    st.session_state.cart = {}
if "direct_buy" not in st.session_state:
    st.session_state.direct_buy = None
if "applied_voucher" not in st.session_state:
    st.session_state.applied_voucher = None
if "account_subpage" not in st.session_state:
    st.session_state.account_subpage = "manage"
if "bot_history" not in st.session_state:
    st.session_state.bot_history = [{"role": "bot", "text": "Hi! I am NcBot 🤖. Ask me about **Delivery**, **Payment**, **Returns**, or **Order Tracking**!"}]
if "pending_payment_order" not in st.session_state:
    st.session_state.pending_payment_order = None
if "lang" not in st.session_state:
    st.session_state.lang = "EN"

if getattr(st, "user", None) and getattr(st.user, "is_logged_in", False) and not st.session_state.cust_user:
    g_email = st.user.email
    g_name = getattr(st.user, "name", g_email.split("@")[0])
    customers = fetch_sheet("Customers")
    existing = next((c for c in customers if str(c.get("Email")) == g_email or str(c.get("Username")) == g_email), None)
    if not existing:
        post_live_data({"sheet": "Customers", "action": "add", "row": [g_email, "GOOGLE_OAUTH", "Customer", g_name, "Active", g_email, "", "", ""]})
    st.session_state.cust_user = g_email
    st.session_state.cust_name = g_name
    st.query_params["user"] = g_email
    st.query_params["name"] = g_name
    st.rerun()


def go_to(target_page, subpage="manage"):
    st.session_state.page = target_page
    st.session_state.account_subpage = subpage
    st.rerun()

@st.dialog("Welcome to NcBazar", width="small")
def open_auth_modal(default_mode="login"):
    if default_mode == "signup":
        with st.form("modal_signup_form", clear_on_submit=True):
            r_phone = st.text_input("Phone Number *", placeholder="Please enter your phone number")
            r_name = st.text_input("Full Name *", placeholder="Enter your first and last name")
            r_email = st.text_input("Email Address (Optional)", placeholder="email@example.com")
            r_pass = st.text_input("Password *", type="password", placeholder="Minimum 4 characters")
            if st.form_submit_button("SIGN UP", type="primary", use_container_width=True):
                if not r_phone or not r_name or not r_pass:
                    st.error("⚠️ Fill in Phone, Name, and Password!")
                else:
                    st.cache_data.clear()
                    customers = fetch_sheet("Customers")
                    if any(str(c.get("Username")) == r_phone.strip() for c in customers):
                        st.error("❌ Phone Number already registered!")
                    else:
                        row_data = [r_phone.strip(), r_pass.strip(), "Customer", r_name.strip(), "Active", r_email.strip(), "Select", "2000-01-01", ""]
                        if post_live_data({"sheet": "Customers", "action": "add", "row": row_data}):
                            st.session_state.cust_user = r_phone.strip()
                            st.session_state.cust_name = r_name.strip()
                            st.query_params["user"] = r_phone.strip()
                            st.query_params["name"] = r_name.strip()
                            st.rerun()
    else:
        tab_pwd, tab_ph = st.tabs(["Password", "Phone Number"])
        with tab_pwd:
            with st.form("modal_login_pwd"):
                l_user = st.text_input("Phone or Email", label_visibility="collapsed", placeholder="Please enter your Phone or Email")
                l_pass = st.text_input("Password", type="password", label_visibility="collapsed", placeholder="Please enter your password")
                if st.form_submit_button("LOGIN", type="primary", use_container_width=True):
                    st.cache_data.clear()
                    customers = fetch_sheet("Customers")
                    found = next((c for c in customers if (str(c.get("Username")) == l_user.strip() or str(c.get("Email")) == l_user.strip()) and str(c.get("Password")) == l_pass.strip()), None)
                    if found and found.get("Status") == "Active":
                        st.session_state.cust_user = found.get("Username")
                        st.session_state.cust_name = found.get("ShopName")
                        st.query_params["user"] = found.get("Username")
                        st.query_params["name"] = found.get("ShopName")
                        st.rerun()
                    else:
                        st.error("❌ Incorrect Phone/Email or Password!")

        with tab_ph:
            with st.form("modal_login_phone"):
                p_num = st.text_input("Mobile Number", label_visibility="collapsed", placeholder="Please enter your Phone Number")
                if st.form_submit_button("LOGIN WITH PHONE", type="primary", use_container_width=True):
                    if len(p_num.strip()) < 6:
                        st.error("⚠️ Enter a valid phone number!")
                    else:
                        st.cache_data.clear()
                        customers = fetch_sheet("Customers")
                        existing = next((c for c in customers if str(c.get("Username")) == p_num.strip()), None)
                        if existing:
                            st.session_state.cust_user = existing.get("Username")
                            st.session_state.cust_name = existing.get("ShopName")
                        else:
                            post_live_data({"sheet": "Customers", "action": "add", "row": [p_num.strip(), "OTP_LOGIN", "Customer", p_num.strip(), "Active", "", "", "", ""]})
                            st.session_state.cust_user = p_num.strip()
                            st.session_state.cust_name = p_num.strip()
                        st.query_params["user"] = st.session_state.cust_user
                        st.query_params["name"] = st.session_state.cust_name
                        st.rerun()

        st.markdown("<div style='text-align:center; color:#757575; font-size:12px; margin:8px 0 4px 0;'>Or, login with</div>", unsafe_allow_html=True)
        g_c, f_c = st.columns(2)
        with g_c:
            if st.button("🇬 Google", key="oauth_google_btn", use_container_width=True):
                try:
                    st.login("google")
                except Exception:
                    st.info("⚙️ Configure Google OAuth in Streamlit Secrets to enable 1-tap Gmail login.")
        with f_c:
            if st.button("🇫 Facebook", key="oauth_fb_btn", use_container_width=True):
                try:
                    st.login("facebook")
                except Exception:
                    st.info("⚙️ Configure Facebook OAuth in Streamlit Secrets.")


data_map = fetch_all_parallel(["Settings", "Products", "PaymentMethods", "Vouchers", "Wishlist", "Reviews"])
settings_dict = {str(item["Key"]): str(item["Value"]) for item in data_map["Settings"] if "Key" in item}

CURRENCY = settings_dict.get("currency", "Rs.")
DELIVERY_CHARGE = int(float(settings_dict.get("delivery_charge", 120)))
FREE_DELIVERY_LIMIT = int(float(settings_dict.get("free_delivery_limit", 2000)))
DEFAULT_PAY_COUNTRY = settings_dict.get("default_payment_country", "Nepal")

products = [p for p in data_map["Products"] if p.get("Status") == "Approved"]
product_map = {str(p.get("ID")): p for p in products}
all_payments = [pm for pm in data_map["PaymentMethods"] if pm.get("Status") == "Active"]
all_vouchers = [v for v in data_map["Vouchers"] if v.get("Status") == "Active"]
all_reviews = data_map["Reviews"]
my_wishlist = [str(w.get("ProductID")) for w in data_map["Wishlist"] if str(w.get("Username")) == str(st.session_state.cust_user)]

def get_my_profile():
    if not st.session_state.cust_user:
        return {}
    custs = fetch_sheet("Customers")
    return next((c for c in custs if str(c.get("Username")) == str(st.session_state.cust_user)), {})

st.markdown('<div class="nc-util-marker"></div>', unsafe_allow_html=True)
u_sp, u1, u2, u3, u4, u5 = st.columns([2.5, 1.4, 1.4, 1.4, 2.0, 1.3])
with u1:
    st.button("SAVE MORE ON APP", key="ut_app", use_container_width=True)
with u2:
    st.markdown(f'<div style="text-align:center; padding-top:2px;"><a href="{SELLER_URL}" target="_blank" style="color:#FFFFFF; text-decoration:none; font-size:11.5px; font-weight:500;">BECOME A SELLER</a></div>', unsafe_allow_html=True)
with u3:
    if st.button("HELP & SUPPORT", key="ut_help", use_container_width=True):
        if st.session_state.cust_user:
            go_to("account", "help")
        else:
            open_auth_modal("login")
with u4:
    if st.session_state.cust_user:
        acc_label = f"{str(st.session_state.cust_user).upper()}'S ACCOUNT"
        with st.popover(acc_label, use_container_width=True):
            if st.button("😊 Manage My Account", key="pop_manage", use_container_width=True):
                go_to("account", "manage")
            if st.button("📦 My Orders", key="pop_orders", use_container_width=True):
                go_to("account", "orders")
            if st.button("❤️ My Wishlist & Followed Stores", key="pop_wish", use_container_width=True):
                go_to("account", "wishlist")
            if st.button("⭐ My Reviews", key="pop_rev", use_container_width=True):
                go_to("account", "reviews")
            if st.button("❌ My Returns & Cancellations", key="pop_ret", use_container_width=True):
                go_to("account", "returns")
            st.divider()
            if st.button("🚪 Log out", key="pop_logout", use_container_width=True):
                st.session_state.cust_user = None
                st.session_state.cust_name = None
                st.query_params.clear()
                go_to("home")
    else:
        ul1, ul2 = st.columns(2)
        if ul1.button("LOGIN", key="ut_login", use_container_width=True):
            open_auth_modal("login")
        if ul2.button("SIGN UP", key="ut_signup", use_container_width=True):
            open_auth_modal("signup")
with u5:
    if st.button("भाषा परिवर्तन" if st.session_state.lang == "EN" else "CHANGE LANGUAGE", key="ut_lang", use_container_width=True):
        st.session_state.lang = "नेपाली" if st.session_state.lang == "EN" else "EN"
        st.rerun()

total_cart_qty = sum(st.session_state.cart.values())
st.markdown('<div class="nc-main-header-marker"></div>', unsafe_allow_html=True)
h_logo, h_search, h_sbtn, h_cart = st.columns([1.8, 5.8, 0.7, 1.2])

with h_logo:
    if st.button("🛍️ NcBazar", key="logo_home_btn", type="primary", use_container_width=True):
        if st.session_state.page == "home":
            st.cache_data.clear()
        st.session_state.page = "home"
        st.session_state.selected_cat = "All"
        st.rerun()

with h_search:
    search_q = st.text_input("Search", label_visibility="collapsed", placeholder="Search in NcBazar")

with h_sbtn:
    st.button("🔍", key="top_search_icon", type="secondary", use_container_width=True)

with h_cart:
    if st.button(f"🛒 {total_cart_qty}", key="top_cart_btn", type="primary", use_container_width=True):
        if not st.session_state.cust_user:
            open_auth_modal("login")
            st.markdown('<div class="nc-util-marker"></div>', unsafe_allow_html=True)
u_sp, u1, u2, u3, u4, u5 = st.columns([2.5, 1.4, 1.4, 1.4, 2.0, 1.3])
with u1:
    st.button("SAVE MORE ON APP", key="ut_app", use_container_width=True)
with u2:
    st.markdown(f'<div style="text-align:center; padding-top:2px;"><a href="{SELLER_URL}" target="_blank" style="color:#FFFFFF; text-decoration:none; font-size:11.5px; font-weight:500;">BECOME A SELLER</a></div>', unsafe_allow_html=True)
with u3:
    if st.button("HELP & SUPPORT", key="ut_help", use_container_width=True):
        if st.session_state.cust_user:
            go_to("account", "help")
        else:
            open_auth_modal("login")
with u4:
    if st.session_state.cust_user:
        acc_label = f"{str(st.session_state.cust_user).upper()}'S ACCOUNT"
        with st.popover(acc_label, use_container_width=True):
            if st.button("😊 Manage My Account", key="pop_manage", use_container_width=True):
                go_to("account", "manage")
            if st.button("📦 My Orders", key="pop_orders", use_container_width=True):
                go_to("account", "orders")
            if st.button("❤️ My Wishlist & Followed Stores", key="pop_wish", use_container_width=True):
                go_to("account", "wishlist")
            if st.button("⭐ My Reviews", key="pop_rev", use_container_width=True):
                go_to("account", "reviews")
            if st.button("❌ My Returns & Cancellations", key="pop_ret", use_container_width=True):
                go_to("account", "returns")
            st.divider()
            if st.button("🚪 Log out", key="pop_logout", use_container_width=True):
                st.session_state.cust_user = None
                st.session_state.cust_name = None
                st.query_params.clear()
                go_to("home")
    else:
        ul1, ul2 = st.columns(2)
        if ul1.button("LOGIN", key="ut_login", use_container_width=True):
            open_auth_modal("login")
        if ul2.button("SIGN UP", key="ut_signup", use_container_width=True):
            open_auth_modal("signup")
with u5:
    if st.button("भाषा परिवर्तन" if st.session_state.lang == "EN" else "CHANGE LANGUAGE", key="ut_lang", use_container_width=True):
        st.session_state.lang = "नेपाली" if st.session_state.lang == "EN" else "EN"
        st.rerun()

total_cart_qty = sum(st.session_state.cart.values())
st.markdown('<div class="nc-main-header-marker"></div>', unsafe_allow_html=True)
h_logo, h_search, h_sbtn, h_cart = st.columns([1.8, 5.8, 0.7, 1.2])

with h_logo:
    if st.button("🛍️ NcBazar", key="logo_home_btn", type="primary", use_container_width=True):
        if st.session_state.page == "home":
            st.cache_data.clear()
        st.session_state.page = "home"
        st.session_state.selected_cat = "All"
        st.rerun()

with h_search:
    search_q = st.text_input("Search", label_visibility="collapsed", placeholder="Search in NcBazar")

with h_sbtn:
    st.button("🔍", key="top_search_icon", type="secondary", use_container_width=True)

with h_cart:
    if st.button(f"🛒 {total_cart_qty}", key="top_cart_btn", type="primary", use_container_width=True):
        if not st.session_state.cust_user:
            open_auth_modal("login")
        else:
            go_to("cart")

if st.session_state.page == "product_detail" and st.session_state.selected_pid in product_map:
    prod = product_map[st.session_state.selected_pid]
    pid = str(prod.get("ID"))
    avail_stock = int(float(prod.get("Stock", 0)))
    old_p = float(prod.get("OldPrice", 0))
    new_p = float(prod.get("Price", 0))
    disc = int(((old_p - new_p) / old_p) * 100) if old_p > new_p else 0

    if st.button("← Back to Store"):
        go_to("home")

    with st.container(border=True):
        col_img, col_info, col_del = st.columns([1.4, 2.0, 1.3])
        with col_img:
            img_src = str(prod.get("Image", ""))
            if img_src.startswith("data:image") or img_src.startswith("http"):
                st.image(img_src, use_container_width=True)
            else:
                st.info("🖼️ Product Image")

        with col_info:
            st.markdown(f"### {prod.get('Name')}")
            prod_revs = [r for r in all_reviews if str(r.get("ProductID")) == pid]
            avg_star = sum(int(float(r.get("Rating", 5))) for r in prod_revs) / len(prod_revs) if prod_revs else 5.0
            st.markdown(f"<span class='nc-star-row'>{'★' * int(round(avg_star))}</span> <span class='nc-star-count'>({len(prod_revs)} Ratings) | Brand: <b>{prod.get('Seller')}</b></span>", unsafe_allow_html=True)
            st.divider()
            st.markdown(f"<div class='nc-price-orange'>{CURRENCY} {new_p:,.0f}</div>", unsafe_allow_html=True)
            if disc > 0:
                st.markdown(f"<span class='nc-old-price'>{CURRENCY} {old_p:,.0f}</span> <span class='nc-disc-text'>-{disc}%</span>", unsafe_allow_html=True)
            st.write("")
            st.write(f"**Category:** {prod.get('Category')} | **Available Stock:** {avail_stock} units")
            
            qty_sel = st.number_input("Quantity", min_value=1, max_value=max(1, avail_stock), value=1, key="pd_qty")
            st.write("")
            if avail_stock <= 0:
                st.button("🚫 Out of Stock", disabled=True, use_container_width=True)
            else:
                b_buy, b_add = st.columns(2)
                with b_buy:
                    if st.button("Buy Now", type="secondary", use_container_width=True):
                        if not st.session_state.cust_user:
                            open_auth_modal("login")
                        else:
                            st.session_state.direct_buy = {"pid": pid, "qty": int(qty_sel)}
                            st.session_state.applied_voucher = None
                            go_to("checkout")
                with b_add:
                    if st.button("Add to Cart", type="primary", use_container_width=True):
                        if not st.session_state.cust_user:
                            open_auth_modal("login")
                        else:
                            st.session_state.cart[pid] = min(avail_stock, st.session_state.cart.get(pid, 0) + int(qty_sel))
                            st.success("✅ Added to Cart!")
                            time.sleep(0.5)
                            st.rerun()

                if st.session_state.cust_user:
                    if pid in my_wishlist:
                        st.caption("❤️ Saved in your Wishlist")
                    else:
                        if st.button("🤍 Add to Wishlist", use_container_width=True):
                            post_live_data({"sheet": "Wishlist", "action": "add", "row": [st.session_state.cust_user, pid]})
                            st.rerun()

        with col_del:
            st.markdown("<div style='background:#FAFAFA; padding:12px; border-radius:6px; border:1px solid #EEE;'>", unsafe_allow_html=True)
            st.caption("DELIVERY OPTIONS")
            prof = get_my_profile()
            user_addr = prof.get("Address") or "Bagmati, Kathmandu, Kirtipur"
            st.write(f"📍 **{user_addr}**")
            est_date = (datetime.now() + timedelta(days=3)).strftime("%d %b")
            st.write(f"🚚 **Standard Delivery** ({CURRENCY} {DELIVERY_CHARGE}) — Guaranteed by {est_date}")
            st.write("💵 **Cash on Delivery Available**")
            st.divider()
            st.caption("RETURN & WARRANTY")
            st.write("🔄 **14 Days Free Returns**")
            st.write("🛡️ **100% Authentic Product**")
            st.markdown("</div>", unsafe_allow_html=True)

    with st.container(border=True):
        t_desc, t_rev = st.tabs(["📄 Product Details", f"⭐ Ratings & Reviews ({len(prod_revs)})"])
        with t_desc:
            st.write(prod.get("Desc"))
        with t_rev:
            if len(prod_revs) == 0:
                st.info("No reviews yet for this product.")
            else:
                for rv in reversed(prod_revs):
                    st.markdown(f"{'⭐' * int(float(rv.get('Rating', 5)))} — **{rv.get('Username')}** *({rv.get('Time')})*")
                    st.write(rv.get("Comment"))
                    st.divider()

elif st.session_state.page == "checkout":
    if not st.session_state.cust_user:
        open_auth_modal("login")
        st.stop()

    if st.session_state.direct_buy:
        d_pid = st.session_state.direct_buy["pid"]
        d_qty = st.session_state.direct_buy["qty"]
        checkout_items = {d_pid: d_qty} if d_pid in product_map else {}
    else:
        checkout_items = st.session_state.cart

    if len(checkout_items) == 0:
        go_to("home")

    st.markdown("### 🧾 Checkout")
    prof = get_my_profile()
    chk_left, chk_right = st.columns([2.2, 1.3])

    subtotal = 0
    target_country = DEFAULT_PAY_COUNTRY
    for pid, qty in checkout_items.items():
        if pid in product_map:
            it = product_map[pid]
            subtotal += float(it.get("Price", 0)) * qty
            p_reg = str(it.get("PaymentCountry", "Default"))
            if p_reg and p_reg not in ["Default", "None", ""]:
                target_country = p_reg

    shipping = 0 if subtotal >= FREE_DELIVERY_LIMIT else DELIVERY_CHARGE
    voucher_disc = 0
    if st.session_state.applied_voucher:
        v_obj = st.session_state.applied_voucher
        if subtotal >= float(v_obj.get("MinOrder", 0)):
            voucher_disc = float(v_obj.get("Discount", 0))

    grand_total = max(0.0, subtotal + shipping - voucher_disc)

    with chk_left:
        with st.container(border=True):
            st.markdown("**Shipping Address**")
            c_name = st.text_input("Recipient Full Name *", value=prof.get("ShopName") or st.session_state.cust_name)
            c_phone = st.text_input("Mobile Number *", value=st.session_state.cust_user if str(st.session_state.cust_user).isdigit() else "")
            c_city = st.text_input("City / Area *", value="Kathmandu")
            c_addr = st.text_input("Full Street Address *", value=prof.get("Address") or "Kirtipur, Ward 10")
            st.markdown(f"<span class='nc-home-badge'>HOME</span> <b>{c_name}</b> ({c_phone}) — {c_city}, {c_addr}", unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown("**Package 1 of 1** *(Fulfilled by NcBazar)*")
            est_date = (datetime.now() + timedelta(days=3)).strftime("%d %b")
            st.markdown(f"<div class='nc-delivery-box'><b>{CURRENCY} {shipping}</b> — Standard Delivery<br><small>Guaranteed by {est_date}</small></div>", unsafe_allow_html=True)
            st.write("")
            for pid, qty in checkout_items.items():
                if pid in product_map:
                    it = product_map[pid]
                    p1, p2, p3 = st.columns([1, 3.5, 1.5])
                    img_s = str(it.get("Image", ""))
                    if img_s.startswith("data:image") or img_s.startswith("http"):
                        p1.image(img_s, use_container_width=True)
                    p2.write(f"**{it.get('Name')}**")
                    p2.caption(f"Seller: {it.get('Seller')}")
                    p3.markdown(f"<div class='nc-price-orange'>{CURRENCY} {float(it.get('Price', 0)):,.0f}</div><small>Qty: {qty}</small>", unsafe_allow_html=True)

    with chk_right:
        with st.container(border=True):
            st.markdown("**Promotion**")
            v_col1, v_col2 = st.columns([2.5, 1.2])
            v_code_in = v_col1.text_input("Voucher Code", label_visibility="collapsed", placeholder="Enter Store/NcBazar Code")
            if v_col2.button("APPLY", type="secondary", use_container_width=True):
                matched_v = next((v for v in all_vouchers if str(v.get("Code", "")).strip().upper() == v_code_in.strip().upper()), None)
                if matched_v:
                    if subtotal >= float(matched_v.get("MinOrder", 0)):
                        st.session_state.applied_voucher = matched_v
                        st.success(f"🎉 Voucher `{matched_v['Code']}` applied!")
                        st.rerun()
                    else:
                        st.error(f"⚠️ Minimum order {CURRENCY} {matched_v['MinOrder']} required!")
                else:
                    st.error("❌ Invalid or expired voucher code!")

            st.divider()
            st.markdown("**Order Detail**")
            st.write(f"Items Total ({sum(checkout_items.values())} Items): **{CURRENCY} {subtotal:,.0f}**")
            st.write(f"Delivery Fee: **{CURRENCY} {shipping:,.0f}**")
            if voucher_disc > 0:
                st.write(f"Voucher Discount: **-{CURRENCY} {voucher_disc:,.0f}**")
            st.markdown(f"### Total: <span style='color:#F85606;'>{CURRENCY} {grand_total:,.0f}</span>", unsafe_allow_html=True)
            st.caption("VAT included, where applicable")

            st.divider()
            applicable_gateways = [pm for pm in all_payments if str(pm.get("Country")).lower() == target_country.lower()]
            gateway_map = {f"{pm['MethodName']}": pm for pm in applicable_gateways}
            payment_options = ["Cash on Delivery (COD)"] + list(gateway_map.keys())
            pay_m = st.radio(f"Select Payment Method ({target_country})", payment_options)

            if st.button("Proceed to Pay", type="primary", use_container_width=True):
                if not c_name or not c_phone or not c_city or not c_addr:
                    st.error("⚠️ Please fill in all shipping address fields!")
                else:
                    seller_groups = {}
                    ordered_qty_snapshot = dict(checkout_items)
                    for p, q in ordered_qty_snapshot.items():
                        if p in product_map:
                            prod = product_map[p]
                            s_name = str(prod.get("Seller", "NcBazar"))
                            if s_name not in seller_groups:
                                seller_groups[s_name] = {"items": [], "sub": 0}
                            seller_groups[s_name]["items"].append(f"{prod['Name']} (x{q})")
                            seller_groups[s_name]["sub"] += float(prod["Price"]) * q

                    seller_orders = {}
                    idx_count = 1
                    for s_name, data in seller_groups.items():
                        s_ship = shipping if idx_count == 1 else 0
                        s_disc = voucher_disc if idx_count == 1 else 0
                        seller_orders[s_name] = {
                            "order_id": f"NCB-{datetime.now().strftime('%H%M%S')}-{idx_count}",
                            "items_str": ", ".join(data["items"]),
                            "total": max(0.0, data["sub"] + s_ship - s_disc)
                        }
                        idx_count += 1

                    cust_tag = f"{c_name} [@{st.session_state.cust_user}]"
                    time_now = datetime.now().strftime("%Y-%m-%d %H:%M")

                    if pay_m == "Cash on Delivery (COD)":
                        for s_id, o_info in seller_orders.items():
                            row_data = [o_info["order_id"], cust_tag, c_phone, c_city, c_addr, o_info["items_str"], o_info["total"], "Cash on Delivery (COD)", "Pending", time_now, s_id]
                            post_live_data({"sheet": "Orders", "action": "add", "row": row_data})
                        deduct_product_stocks(ordered_qty_snapshot)
                        st.session_state.direct_buy = None
                        st.session_state.cart = {}
                        st.session_state.applied_voucher = None
                        st.balloons()
                        st.success("🎉 **Order Placed Successfully!**")
                        time.sleep(1.5)
                        go_to("account", "orders")
                    else:
                        st.session_state.pending_payment_order = {
                            "gateway_info": gateway_map[pay_m],
                            "grand_total": float(grand_total),
                            "paid_so_far": 0.0,
                            "verified_trxs": [],
                            "pay_alert_msg": "",
                            "pay_alert_type": "",
                            "cust_tag": cust_tag,
                            "phone": c_phone, "city": c_city, "addr": c_addr, "time": time_now,
                            "seller_orders": seller_orders,
                            "ordered_qty": ordered_qty_snapshot
                        }
                        go_to("payment_gateway")
elif st.session_state.page == "payment_gateway" and st.session_state.pending_payment_order:
    p_data = st.session_state.pending_payment_order
    pm_info = p_data["gateway_info"]
    paid_so_far = float(p_data.get("paid_so_far", 0.0))
    remaining_due = max(0.0, float(p_data["grand_total"]) - paid_so_far)

    st.markdown(f"### 💳 Complete Payment via {pm_info['MethodName']} ({pm_info['Country']})")

    if p_data.get("pay_alert_msg"):
        if p_data.get("pay_alert_type") == "partial":
            st.warning(p_data["pay_alert_msg"])
        elif p_data.get("pay_alert_type") == "overpaid":
            st.error(p_data["pay_alert_msg"])

    pay_c1, pay_c2 = st.columns([1.5, 2.5])
    with pay_c1:
        with st.container(border=True):
            qr_link = str(pm_info.get("QR_Image", ""))
            if qr_link.startswith("http") or qr_link.startswith("data:image"):
                st.image(qr_link, caption=f"Scan to Pay via {pm_info['MethodName']}", use_container_width=True)
            else:
                st.warning("📷 No QR Image uploaded for this method.")
            st.success(f"**Receiving Account Details:**\n\n{pm_info['AccountDetails']}")
            if len(p_data.get("verified_trxs", [])) > 0:
                st.info(f"✅ **Verified Trx:** {', '.join(p_data['verified_trxs'])}")

    with pay_c2:
        with st.container(border=True):
            st.subheader(f"Payable Due: {CURRENCY} {remaining_due:,.0f}")
            st.write(f"1. Send exactly **{CURRENCY} {remaining_due:,.0f}** to the NcBazar account shown on the left.")
            st.write("2. Enter your **Transaction ID / UTR** below (Verification takes **3 to 5 minutes**):")
            trx_code = st.text_input(f"Enter Trx ID for {CURRENCY} {remaining_due:,.0f} *", placeholder="e.g., 0A9B8C7D6E", key=f"trx_box_{len(p_data.get('verified_trxs', []))}")
            b_p1, b_p2 = st.columns(2)
            if b_p1.button("✅ Verify Payment & Confirm", type="primary", use_container_width=True):
                clean_input = trx_code.strip().upper()
                if len(clean_input) < 4:
                    st.error("⚠️ Please enter a valid Transaction ID!")
                else:
                    status_box = st.empty()
                    prog_bar = st.progress(0)
                    matched_row = None
                    max_wait_sec = 300
                    check_interval = 10
                    for elapsed in range(0, max_wait_sec + 1, check_interval):
                        rem_sec = max_wait_sec - elapsed
                        mins, secs = divmod(rem_sec, 60)
                        status_box.warning(f"⏳ **Verifying Transaction `{clean_input}` with NcBazar HQ...** Please wait **3 to 5 minutes** (**{mins:02d}:{secs:02d}** remaining)")
                        prog_bar.progress(min(int((elapsed / max_wait_sec) * 100), 100))
                        all_trx = fetch_sheet_fresh("Transactions")
                        for tx in all_trx:
                            if str(tx.get("TrxID", "")).strip().upper() == clean_input and str(tx.get("Status", "")).strip() == "Unused":
                                matched_row = tx
                                break
                        if matched_row is not None:
                            break
                        if elapsed < max_wait_sec:
                            time.sleep(check_interval)
                    prog_bar.empty()

                    if matched_row is not None:
                        raw_amt = str(matched_row.get("Amount", "0")).strip()
                        db_amt = float(raw_amt) if raw_amt.replace('.', '', 1).isdigit() else 0.0
                        actual_paid = remaining_due if db_amt == 0 else db_amt

                        if actual_paid > remaining_due + 0.01:
                            p_data["pay_alert_msg"] = f"❌ Your Trx amount ({CURRENCY} {actual_paid:,.0f}) does not match the payable amount ({CURRENCY} {remaining_due:,.0f}). Please contact Customer Care!"
                            p_data["pay_alert_type"] = "overpaid"
                            st.session_state.pending_payment_order = p_data
                            st.rerun()
                        elif actual_paid < remaining_due - 0.01:
                            first_order_id = list(p_data["seller_orders"].values())[0]["order_id"]
                            post_live_data({"sheet": "Transactions", "action": "updateCell", "rowIndex": matched_row["_rowIndex"], "colIndex": 4, "value": "Used"})
                            post_live_data({"sheet": "Transactions", "action": "updateCell", "rowIndex": matched_row["_rowIndex"], "colIndex": 5, "value": f"{first_order_id} (Partial)"})
                            new_paid = paid_so_far + actual_paid
                            new_due = float(p_data["grand_total"]) - new_paid
                            p_data["paid_so_far"] = new_paid
                            p_data["verified_trxs"].append(f"{clean_input} ({CURRENCY} {actual_paid:,.0f})")
                            p_data["pay_alert_msg"] = f"⚠️ You paid {CURRENCY} {new_paid:,.0f}. Remaining due is {CURRENCY} {new_due:,.0f}. Please pay the remaining {CURRENCY} {new_due:,.0f} and enter the new Trx ID below!"
                            p_data["pay_alert_type"] = "partial"
                            st.session_state.pending_payment_order = p_data
                            st.rerun()
                        else:
                            first_order_id = list(p_data["seller_orders"].values())[0]["order_id"]
                            post_live_data({"sheet": "Transactions", "action": "updateCell", "rowIndex": matched_row["_rowIndex"], "colIndex": 4, "value": "Used"})
                            post_live_data({"sheet": "Transactions", "action": "updateCell", "rowIndex": matched_row["_rowIndex"], "colIndex": 5, "value": first_order_id})
                            all_trxs_list = p_data.get("verified_trxs", []) + [f"{clean_input} ({CURRENCY} {actual_paid:,.0f})"]
                            trx_summary = " + ".join(all_trxs_list)
                            for s_id, o_info in p_data["seller_orders"].items():
                                row_data = [o_info["order_id"], p_data["cust_tag"], p_data["phone"], p_data["city"], p_data["addr"], o_info["items_str"], o_info["total"], f"{pm_info['MethodName']} (Paid | Trx: {trx_summary})", "Confirmed", p_data["time"], s_id]
                                post_live_data({"sheet": "Orders", "action": "add", "row": row_data})
                            deduct_product_stocks(p_data.get("ordered_qty", {}))
                            st.session_state.direct_buy = None
                            st.session_state.cart = {}
                            st.session_state.applied_voucher = None
                            st.session_state.pending_payment_order = None
                            st.balloons()
                            st.success("🎉 **Payment Verified & Order Confirmed!**")
                            time.sleep(1.5)
                            go_to("account", "orders")
                    else:
                        status_box.error(f"❌ **Invalid Trx ID (`{clean_input}`) or Timeout!** No matching payment found within 5 minutes.")
            if b_p2.button("❌ Cancel Payment", use_container_width=True):
                st.session_state.pending_payment_order = None
                go_to("checkout")

elif st.session_state.page == "cart":
    st.markdown(f"### 🛒 My Cart ({total_cart_qty})")
    if total_cart_qty == 0:
        with st.container(border=True):
            st.markdown("<div style='text-align:center; padding:25px;'><h4>There are no items in this cart</h4></div>", unsafe_allow_html=True)
            if st.button("CONTINUE SHOPPING", type="primary", use_container_width=True):
                go_to("home")
    else:
        with st.container(border=True):
            sub = 0
            for pid, qty in list(st.session_state.cart.items()):
                if pid in product_map:
                    it = product_map[pid]
                    max_s = int(float(it.get("Stock", 0)))
                    p_tot = float(it.get("Price", 0)) * qty
                    sub += p_tot
                    c1, c2, c3, c4, c5 = st.columns([3.5, 1.5, 0.8, 0.8, 0.8])
                    c1.write(f"**{it.get('Name')}**")
                    c2.markdown(f"<span class='nc-price-orange'>{CURRENCY} {p_tot:,.0f}</span>", unsafe_allow_html=True)
                    if c3.button("➖", key=f"cm_{pid}"):
                        if st.session_state.cart[pid] > 1:
                            st.session_state.cart[pid] -= 1
                        else:
                            del st.session_state.cart[pid]
                        st.rerun()
                    c4.write(f"**{qty}**")
                    if c5.button("➕", key=f"cp_{pid}", disabled=(qty >= max_s)):
                        st.session_state.cart[pid] += 1
                        st.rerun()
                    st.divider()
            st.markdown(f"### Subtotal: <span style='color:#F85606;'>{CURRENCY} {sub:,.0f}</span>", unsafe_allow_html=True)
            if st.button("PROCEED TO CHECKOUT", type="primary", use_container_width=True):
                st.session_state.direct_buy = None
                go_to("checkout")
elif st.session_state.page == "account":
    if not st.session_state.cust_user:
        open_auth_modal("login")
        st.stop()

    prof = get_my_profile()
    sub = st.session_state.account_subpage
    all_orders = fetch_sheet("Orders")
    my_orders = [o for o in all_orders if f"[@{st.session_state.cust_user}]" in str(o.get("CustomerName", ""))]

    side_col, main_col = st.columns([1.1, 3.4])

    with side_col:
        st.markdown(f"**Hello, {st.session_state.cust_user}**")
        st.success("✓ Verified Account")

        if st.button("Manage My Account", key="sb_manage", type="secondary" if sub == "manage" else "primary", use_container_width=True):
            go_to("account", "manage")
        if st.button("My Profile", key="sb_profile", use_container_width=True):
            go_to("account", "profile")
        if st.button("Address Book", key="sb_address", use_container_width=True):
            go_to("account", "address")
        if st.button("My Payment Options", key="sb_pay", use_container_width=True):
            go_to("account", "payments")

        st.markdown("**My Orders**")
        if st.button("All Orders", key="sb_orders", use_container_width=True):
            go_to("account", "orders")
        if st.button("My Returns", key="sb_returns", use_container_width=True):
            go_to("account", "returns")
        if st.button("My Cancellations", key="sb_cancel", use_container_width=True):
            go_to("account", "returns")

        if st.button("My Reviews", key="sb_reviews", use_container_width=True):
            go_to("account", "reviews")
        if st.button("My Wishlist & Followed Stores", key="sb_wish", use_container_width=True):
            go_to("account", "wishlist")
        st.link_button("Sell On NcBazar", SELLER_URL, use_container_width=True)

    with main_col:
        if sub == "manage":
            st.markdown("### Manage My Account")
            top_c1, top_c2 = st.columns([1.2, 2.2])
            with top_c1:
                with st.container(border=True):
                    p_h1, p_h2 = st.columns([3, 1])
                    p_h1.markdown("**Personal Profile**")
                    if p_h2.button("EDIT", key="edit_prof_btn"):
                        go_to("account", "profile")
                    st.write(f"**{prof.get('ShopName') or st.session_state.cust_name}**")
                    st.write(f"{st.session_state.cust_user}")
                    st.checkbox("Receive marketing SMS", value=True, key="mkt_sms_chk")

            with top_c2:
                with st.container(border=True):
                    a_h1, a_h2 = st.columns([4, 1])
                    a_h1.markdown("**Address Book**")
                    if a_h2.button("EDIT", key="edit_addr_btn"):
                        go_to("account", "address")
                    ab1, ab2 = st.columns(2)
                    saved_addr = prof.get("Address") or "Bagmati Province - Kathmandu - Kirtipur"
                    with ab1:
                        st.caption("DEFAULT SHIPPING ADDRESS")
                        st.write(f"**{prof.get('ShopName') or st.session_state.cust_name}**")
                        st.caption(saved_addr)
                        st.caption(f"(+977) {st.session_state.cust_user}")
                    with ab2:
                        st.caption("DEFAULT BILLING ADDRESS")
                        st.write(f"**{prof.get('ShopName') or st.session_state.cust_name}**")
                        st.caption(saved_addr)
                        st.caption(f"(+977) {st.session_state.cust_user}")

            with st.container(border=True):
                st.markdown("**Recent Orders**")
                if len(my_orders) == 0:
                    st.info("No recent orders yet.")
                else:
                    rh1, rh2, rh3, rh4, rh5 = st.columns([1.8, 1.3, 2.5, 1.2, 1.0])
                    rh1.caption("Order #")
                    rh2.caption("Placed On")
                    rh3.caption("Items")
                    rh4.caption("Total")
                    rh5.caption("Status")
                    st.divider()
                    for o in reversed(my_orders[-5:]):
                        r1, r2, r3, r4, r5 = st.columns([1.8, 1.3, 2.5, 1.2, 1.0])
                        r1.write(f"`{o.get('OrderID')}`")
                        r2.write(str(o.get("Time", ""))[:10])
                        r3.write(str(o.get("Items", ""))[:35])
                        r4.write(f"**{CURRENCY} {o.get('Total')}**")
                        r5.write(f"**{o.get('Status')}**")

        elif sub in ["orders", "returns"]:
            st.markdown("### 📦 My Orders, Returns & Cancellations")
            if len(my_orders) == 0:
                st.info("There are no orders placed yet.")
            else:
                for o in reversed(my_orders):
                    with st.container(border=True):
                        st.write(f"**Order ID:** `{o.get('OrderID')}` | **Status:** **{o.get('Status')}**")
                        st.write(f"🛍️ {o.get('Items')} — **{CURRENCY} {o.get('Total')}** ({o.get('Payment')})")
                        st.caption(f"📍 {o.get('City')}, {o.get('Address')} | 🕒 {o.get('Time')}")
                        if o.get("Status") == "Pending":
                            if st.button("❌ Cancel Order", key=f"cncl_{o['_rowIndex']}"):
                                post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": "Cancelled"})
                                st.rerun()

        elif sub in ["address", "profile"]:
            st.markdown("### 👤 My Profile & Address Book")
            with st.container(border=True):
                with st.form("update_profile_form"):
                    u_name = st.text_input("Full Name", value=prof.get("ShopName") or st.session_state.cust_name)
                    u_email = st.text_input("Email", value=prof.get("Email", ""))
                    u_addr = st.text_area("Default Delivery & Billing Address", value=prof.get("Address", ""))
                    if st.form_submit_button("💾 Save Changes", type="primary", use_container_width=True):
                        if prof.get("_rowIndex"):
                            post_live_data({"sheet": "Customers", "action": "updateCell", "rowIndex": prof["_rowIndex"], "colIndex": 4, "value": u_name})
                            post_live_data({"sheet": "Customers", "action": "updateCell", "rowIndex": prof["_rowIndex"], "colIndex": 6, "value": u_email})
                            post_live_data({"sheet": "Customers", "action": "updateCell", "rowIndex": prof["_rowIndex"], "colIndex": 9, "value": u_addr})
                            st.session_state.cust_name = u_name
                            st.success("✅ Profile & Address Updated!")
                            time.sleep(0.8)
                            go_to("account", "manage")

        elif sub == "payments":
            st.markdown("### 💳 My Payment Options")
            for pm in all_payments:
                st.info(f"**{pm.get('MethodName')} ({pm.get('Country')})** — {pm.get('AccountDetails')}")

        elif sub == "wishlist":
            st.markdown("### ❤️ My Wishlist & Followed Stores")
            w_prods = [p for p in products if str(p.get("ID")) in my_wishlist]
            if len(w_prods) == 0:
                st.info("Your wishlist is empty.")
            else:
                for p in w_prods:
                    with st.container(border=True):
                        st.write(f"**{p.get('Name')}** — {CURRENCY} {p.get('Price')}")
                        if st.button("View Product", key=f"wv_{p['ID']}"):
                            st.session_state.selected_pid = str(p["ID"])
                            go_to("product_detail")

        elif sub == "reviews":
            st.markdown("### ⭐ My Reviews")
            with st.form("submit_review_form", clear_on_submit=True):
                r_prod = st.selectbox("Select Product", [f"{p['ID']} - {p['Name']}" for p in products] if products else ["No products"])
                r_star = st.slider("Rating (Stars)", 1, 5, 5)
                r_comm = st.text_area("Write your review *")
                if st.form_submit_button("Submit Review", type="primary", use_container_width=True):
                    if products and r_comm:
                        pid_sel = r_prod.split(" - ")[0]
                        post_live_data({"sheet": "Reviews", "action": "add", "row": ["ORD-REV", pid_sel, st.session_state.cust_name, str(r_star), r_comm, datetime.now().strftime("%Y-%m-%d")]})
                        st.success("🎉 Thank you for your review!")

        elif sub == "help":
            st.markdown("### 🎧 Help Center & NcBot Support")
            with st.container(border=True):
                for msg in st.session_state.bot_history:
                    if msg["role"] == "bot":
                        st.info(f"🤖 **NcBot:** {msg['text']}")
                    else:
                        st.success(f"👤 **You:** {msg['text']}")
                with st.form("support_ticket_form", clear_on_submit=True):
                    s_msg = st.text_input("Ask NcBot or send a message to Customer Care...")
                    if st.form_submit_button("Send", type="primary"):
                        if s_msg:
                            cid = f"CASE-{datetime.now().strftime('%H%M%S')}"
                            post_live_data({"sheet": "Support", "action": "add", "row": [cid, st.session_state.cust_user, "General Help", s_msg, "", "Open", datetime.now().strftime("%Y-%m-%d %H:%M")]})
                            st.session_state.bot_history.append({"role": "user", "text": s_msg})
                            st.session_state.bot_history.append({"role": "bot", "text": f"Ticket `{cid}` created! Our support agent will reply shortly."})
                            st.rerun()

else:
    pad_l, main_body, pad_r = st.columns([0.3, 9.4, 0.3])
    with main_body:
        b_col, app_col = st.columns([4.2, 1.1])
        with b_col:
            st.markdown("""
            <div style="background: linear-gradient(120deg, #6A0DAD 0%, #F85606 55%, #FF8C00 100%); color: white; padding: 34px 32px; border-radius: 6px; min-height: 235px;">
                <span style="background:#FFFFFF; color:#F85606; font-weight:800; font-size:12px; padding:4px 10px; border-radius:3px;">NCBAZAR #1 MEGA SALE</span>
                <h1 style="color:white; font-size:36px; font-weight:900; margin:12px 0 6px 0;">MEGA DEALS — UP TO 70% OFF</h1>
                <p style="color:#FFF3EC; font-size:15px; margin-bottom:16px;">Free Delivery • Genuine Brands • Cash on Delivery & Instant Digital Payments</p>
                <span style="background:#F85606; border:2px solid #FFFFFF; color:white; font-weight:700; padding:8px 20px; border-radius:20px; font-size:13px;">Shop Now ➔</span>
            </div>
            """, unsafe_allow_html=True)
        with app_col:
            st.markdown("""
            <div style="background: linear-gradient(180deg, #FFF0E8 0%, #FFFFFF 100%); border: 1px solid #FFD6C2; border-radius: 6px; padding: 12px; min-height: 235px; text-align: center;">
                <div style="font-weight:700; color:#424242; font-size:13px; margin-bottom:6px;">🛍️ Download the App</div>
                <div style="background:#F85606; color:white; border-radius:6px; padding:8px; font-size:11px; margin-bottom:8px;">
                    <b>⭐ 4.8 Rated</b><br>🚚 Free Delivery • ⏳ Limited Time
                </div>
                <div style="font-size:11px; color:#212121; font-weight:600;">📲 App Store & Google Play</div>
                <div style="font-size:10px; color:#757575; margin-top:4px;">Download the App Now!</div>
            </div>
            """, unsafe_allow_html=True)

        st.write("")
        q_cols = st.columns(5)
        quick_items = [
            ("💎 Earn Gems", "All"), ("🛍️ Buy Any 3", "Fashion"), ("💄 Beauty Station", "Beauty & Health"),
            ("🏬 NcBazarMall", "Electronics"), ("🚚 Free Delivery", "All")
        ]
        for idx, (label, cat_target) in enumerate(quick_items):
            with q_cols[idx]:
                if st.button(label, key=f"q_btn_{idx}", use_container_width=True):
                    st.session_state.selected_cat = cat_target
                    st.rerun()

        c_filter, c_sort = st.columns([4, 1.5])
        with c_filter:
            selected_category = st.radio("Category", ["All", "Electronics", "Fashion", "Home & Living", "Gadgets", "Accessories", "Beauty & Health"], horizontal=True, label_visibility="collapsed")
        with c_sort:
            sort_by = st.selectbox("Sort By:", ["Recommended", "Price: Low to High", "Price: High to Low"])

        filtered_products = [
            p for p in products
            if (selected_category == "All" or p.get("Category") == selected_category)
            and (search_q.lower() in str(p.get("Name", "")).lower())
        ]

        if sort_by == "Price: Low to High":
            filtered_products.sort(key=lambda x: float(x.get("Price", 0)))
        elif sort_by == "Price: High to Low":
            filtered_products.sort(key=lambda x: float(x.get("Price", 0)), reverse=True)

        st.markdown('<div class="nc-category-banner">🔥 JUST FOR YOU — FLASH DEALS & TOP PICKS</div>', unsafe_allow_html=True)

        if len(filtered_products) == 0:
            st.info("🛍️ Products are being added to NcBazar. Check back shortly!")
        else:
            cols = st.columns(4)
            for index, product in enumerate(filtered_products):
                with cols[index % 4]:
                    with st.container(border=True):
                        img_src = str(product.get("Image", ""))
                        if img_src.startswith("data:image") or img_src.startswith("http"):
                            st.image(img_src, use_container_width=True)
                        else:
                            st.write("🖼️ No Image")

                        st.markdown("<span class='nc-free-ship'>FREE DELIVERY</span>", unsafe_allow_html=True)
                        st.markdown(f"**{product.get('Name')}**")

                        old_p = float(product.get("OldPrice", 0))
                        new_p = float(product.get("Price", 0))
                        st.markdown(f"<div class='nc-price-orange'>{CURRENCY} {new_p:,.0f}</div>", unsafe_allow_html=True)
                        if old_p > new_p:
                            disc = int(((old_p - new_p) / old_p) * 100)
                            st.markdown(f"<span class='nc-old-price'>{CURRENCY} {old_p:,.0f}</span> <span class='nc-disc-text'>-{disc}%</span>", unsafe_allow_html=True)

                        st.markdown("<span class='nc-star-row'>★★★★★</span> <span class='nc-star-count'>(Verified)</span>", unsafe_allow_html=True)
                        st.write("")

                        pid = str(product.get("ID"))
                        avail_stock = int(float(product.get("Stock", 0)))
                        if avail_stock <= 0:
                            st.button("🚫 Out of Stock", disabled=True, key=f"h_oos_{pid}", use_container_width=True)
                        else:
                            b1, b2 = st.columns(2)
                            with b1:
                                if st.button("Buy Now", type="secondary", key=f"h_buy_{pid}", use_container_width=True):
                                    st.session_state.selected_pid = pid
                                    go_to("product_detail")
                            with b2:
                                if st.button("🛒 Cart", type="primary", key=f"h_cart_{pid}", use_container_width=True):
                                    if not st.session_state.cust_user:
                                        open_auth_modal("login")
                                    else:
                                        st.session_state.cart[pid] = min(avail_stock, st.session_state.cart.get(pid, 0) + 1)
                                        st.rerun()

st.divider()
st.caption("© 2026 NcBazar Official — Customer Care | Help Center | Returns & Refunds | Terms & Conditions | Privacy Policy")
