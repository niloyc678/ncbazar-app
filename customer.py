import streamlit as st
import requests
import json
import time
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import links

# 1. NcBazar Page Setup
st.set_page_config(page_title="NcBazar - Online Shopping Mega Store", page_icon="🛍️", layout="wide")

# 2. Call Links from links.py
API_URL = links.sheetsLink
SELLER_URL = getattr(links, "sellersLink", "#")

# 3. Load Shared Exact Daraz CSS from style.css
with open("style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# 100ms Instant Cache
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

# Auto-deduct stock from Products tab (Column 7 = Stock)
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

# 4. Persistent Session & Navigation State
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
    st.session_state.account_subpage = "menu"
if "bot_history" not in st.session_state:
    st.session_state.bot_history = [{"role": "bot", "text": "Hi! I am NcBot 🤖. Ask me about **Delivery**, **Payment**, **Returns**, or **Order Tracking**!"}]
if "pending_payment_order" not in st.session_state:
    st.session_state.pending_payment_order = None
if "lang" not in st.session_state:
    st.session_state.lang = "EN"

def go_to(target_page, subpage="menu"):
    st.session_state.page = target_page
    st.session_state.account_subpage = subpage
    st.rerun()

# 5. Parallel Load Store Data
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

# 6. EXACT DARAZ TOP UTILITY BAR (#F85606)
st.markdown(f"""
<div class="nc-top-utility">
    <span>SAVE MORE ON APP</span>
    <a href="{SELLER_URL}" target="_blank" style="color: #FFFFFF; text-decoration: none; font-weight: 700;">BECOME A SELLER</a>
    <span>HELP & SUPPORT</span>
    <span>CHANGE LANGUAGE</span>
</div>
""", unsafe_allow_html=True)

# 7. EXACT DARAZ ORANGE HEADER WITH CLICKABLE "NcBazar" LOGO
total_cart_qty = sum(st.session_state.cart.values())
st.markdown('<div class="nc-header-box">', unsafe_allow_html=True)
h_logo, h_search, h_cart, h_auth, h_lang = st.columns([1.8, 4.3, 1.1, 1.8, 1.0])

with h_logo:
    if st.button("🛍️ NcBazar", key="logo_home_btn", type="primary", use_container_width=True):
        if st.session_state.page == "home":
            st.cache_data.clear()
        st.session_state.page = "home"
        st.session_state.selected_cat = "All"
        st.rerun()

with h_search:
    search_q = st.text_input("Search", label_visibility="collapsed", placeholder="🔍 Search in NcBazar (Watch, Shoes, Electronics, Fashion)...")

with h_cart:
    if st.button(f"🛒 {total_cart_qty}", key="top_cart_btn", type="primary", use_container_width=True):
        if not st.session_state.cust_user:
            go_to("login")
        else:
            go_to("cart")

with h_auth:
    if st.session_state.cust_user:
        if st.button(f"👤 {str(st.session_state.cust_name)[:10]}", key="top_acc_btn", type="primary", use_container_width=True):
            go_to("account", "menu")
    else:
        b_l, b_s = st.columns(2)
        if b_l.button("LOGIN", key="top_login_btn", type="primary", use_container_width=True):
            go_to("login")
        if b_s.button("SIGN UP", key="top_reg_btn", type="secondary", use_container_width=True):
            go_to("register")

with h_lang:
    st.session_state.lang = st.selectbox("Lang", ["EN", "नेपाली", "বাংলা"], label_visibility="collapsed")
st.markdown('</div>', unsafe_allow_html=True)

# 8. MOBILE & DESKTOP QUICK NAVIGATION BAR
nav1, nav2, nav3, nav4 = st.columns(4)
with nav1:
    if st.button("🏠 Home", use_container_width=True, type="primary" if st.session_state.page == "home" else "secondary"):
        if st.session_state.page == "home":
            st.cache_data.clear()
        go_to("home")
with nav2:
    if st.button("📑 Categories", use_container_width=True, type="primary" if st.session_state.page == "categories" else "secondary"):
        go_to("categories")
with nav3:
    if st.button(f"🛒 Cart ({total_cart_qty})", use_container_width=True, type="primary" if st.session_state.page == "cart" else "secondary"):
        if not st.session_state.cust_user:
            go_to("login")
        else:
            go_to("cart")
with nav4:
    if st.button("👤 Account", use_container_width=True, type="primary" if st.session_state.page == "account" else "secondary"):
        if not st.session_state.cust_user:
            go_to("login")
        else:
            go_to("account", "menu")

st.write("")

# ==============================================================================
# PAGE: LOGIN PAGE
# ==============================================================================
if st.session_state.page == "login":
    c1, c2, c3 = st.columns([1, 2.2, 1])
    with c2:
        with st.container(border=True):
            st.markdown("### 🔐 Welcome to NcBazar! Please login.")
            st.caption("Login with Phone/Email or one-click Social Auto-Login")
            
            with st.form("nc_login_form"):
                l_user = st.text_input("Please enter your Phone Number or Email *", placeholder="e.g., 98XXXXXXXX or email@example.com")
                l_pass = st.text_input("Please enter your password *", type="password", placeholder="Minimum 4 characters")
                if st.form_submit_button("LOGIN", type="primary", use_container_width=True):
                    st.cache_data.clear()
                    customers = fetch_sheet("Customers")
                    found = next((c for c in customers if (str(c.get("Username")) == l_user or str(c.get("Email")) == l_user) and str(c.get("Password")) == l_pass), None)
                    if found:
                        if found.get("Status") == "Active":
                            st.session_state.cust_user = found.get("Username")
                            st.session_state.cust_name = found.get("ShopName")
                            st.query_params["user"] = found.get("Username")
                            st.query_params["name"] = found.get("ShopName")
                            go_to("home")
                        else:
                            st.error("🚫 Your account is suspended. Contact Customer Care.")
                    else:
                        st.error("❌ Incorrect Phone/Email or Password!")

            st.markdown("<div style='text-align:center; color:#757575; font-size:12px; margin:8px 0;'>Or, login with</div>", unsafe_allow_html=True)
            g_col, f_col = st.columns(2)
            with g_col:
                if st.button("🇬 Continue with Google", use_container_width=True):
                    st.session_state.social_provider = "Google"
            with f_col:
                if st.button("🇫 Continue with Facebook", use_container_width=True):
                    st.session_state.social_provider = "Facebook"

            if st.session_state.get("social_provider"):
                prov = st.session_state.social_provider
                with st.form("social_auto_login_form"):
                    st.info(f"⚡ **{prov} Auto-Login:** Enter your {prov} Email to sign in or auto-create account instantly:")
                    s_email = st.text_input(f"{prov} Email Address *")
                    s_name = st.text_input("Your Display Name *", value="NcBazar Shopper")
                    if st.form_submit_button(f"✅ Continue with {prov}", type="primary", use_container_width=True):
                        if "@" not in s_email:
                            st.error("⚠️ Please enter a valid email address!")
                        else:
                            st.cache_data.clear()
                            customers = fetch_sheet("Customers")
                            existing = next((c for c in customers if str(c.get("Email")) == s_email or str(c.get("Username")) == s_email), None)
                            if existing:
                                st.session_state.cust_user = existing.get("Username")
                                st.session_state.cust_name = existing.get("ShopName")
                            else:
                                post_live_data({"sheet": "Customers", "action": "add", "row": [s_email, f"{prov}_AUTO", "Customer", s_name, "Active", s_email, "", "", ""]})
                                st.session_state.cust_user = s_email
                                st.session_state.cust_name = s_name
                            st.query_params["user"] = st.session_state.cust_user
                            st.query_params["name"] = st.session_state.cust_name
                            st.session_state.social_provider = None
                            go_to("home")

            st.divider()
            if st.button("New member? Register here.", use_container_width=True):
                go_to("register")

# ==============================================================================
# PAGE: REGISTER PAGE
# ==============================================================================
elif st.session_state.page == "register":
    c1, c2, c3 = st.columns([1, 2.4, 1])
    with c2:
        with st.container(border=True):
            st.markdown("### 📝 Create your NcBazar Account")
            with st.form("nc_register_form", clear_on_submit=True):
                rc1, rc2 = st.columns(2)
                with rc1:
                    r_phone = st.text_input("Phone Number *", placeholder="Please enter your phone number")
                    r_email = st.text_input("Email Address (Optional)", placeholder="email@example.com")
                    r_pass = st.text_input("Password *", type="password", placeholder="Minimum 4 characters")
                with rc2:
                    r_name = st.text_input("Full Name *", placeholder="Enter your first and last name")
                    r_gender = st.selectbox("Gender", ["Select", "Male", "Female", "Other"])
                    r_bday = st.date_input("Birthday", value=datetime(2000, 1, 1))
                st.checkbox("I'd like to receive exclusive offers and promotions via SMS & Email", value=True)
                
                if st.form_submit_button("SIGN UP", type="primary", use_container_width=True):
                    if not r_phone or not r_name or not r_pass:
                        st.error("⚠️ Please fill in Phone Number, Full Name, and Password!")
                    else:
                        st.cache_data.clear()
                        customers = fetch_sheet("Customers")
                        if any(str(c.get("Username")) == r_phone for c in customers):
                            st.error("❌ This Phone Number is already registered! Please Login.")
                        else:
                            row_data = [r_phone.strip(), r_pass.strip(), "Customer", r_name.strip(), "Active", r_email.strip(), r_gender, str(r_bday), ""]
                            if post_live_data({"sheet": "Customers", "action": "add", "row": row_data}):
                                st.success("🎉 Account Created Successfully! Redirecting to Login...")
                                time.sleep(1.2)
                                go_to("login")

            if st.button("Already member? Login here.", use_container_width=True):
                go_to("login")

# ==============================================================================
# PAGE: PRODUCT DETAIL PAGE
# ==============================================================================
elif st.session_state.page == "product_detail" and st.session_state.selected_pid in product_map:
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
                            go_to("login")
                        else:
                            st.session_state.direct_buy = {"pid": pid, "qty": int(qty_sel)}
                            st.session_state.applied_voucher = None
                            go_to("checkout")
                with b_add:
                    if st.button("Add to Cart", type="primary", use_container_width=True):
                        if not st.session_state.cust_user:
                            go_to("login")
                        else:
                            st.session_state.cart[pid] = min(avail_stock, st.session_state.cart.get(pid, 0) + int(qty_sel))
                            st.success("✅ Added to Cart!")
                            time.sleep(0.6)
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

# ==============================================================================
# PAGE: DARAZ CHECKOUT PAGE
# ==============================================================================
elif st.session_state.page == "checkout":
    if not st.session_state.cust_user:
        go_to("login")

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

# ==============================================================================
# PAGE: PAYMENT GATEWAY & 3-5 MIN AUTO-VERIFICATION
# ==============================================================================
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

# ==============================================================================
# PAGE: CART PAGE
# ==============================================================================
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

# ==============================================================================
# PAGE: MOBILE SPLIT-VIEW CATEGORIES PAGE
# ==============================================================================
elif st.session_state.page == "categories":
    st.markdown("### 📑 Categories")
    cat_left, cat_right = st.columns([1.2, 2.8])
    cats = ["All", "Electronics", "Fashion", "Home & Living", "Gadgets", "Accessories", "Beauty & Health"]
    with cat_left:
        for ct in cats:
            if st.button(ct, key=f"side_cat_{ct}", type="primary" if st.session_state.selected_cat == ct else "secondary", use_container_width=True):
                st.session_state.selected_cat = ct
                st.rerun()
    with cat_right:
        st.subheader(f"🏷️ {st.session_state.selected_cat}")
        cat_prods = [p for p in products if st.session_state.selected_cat == "All" or p.get("Category") == st.session_state.selected_cat]
        if len(cat_prods) == 0:
            st.info("No products in this category yet.")
        else:
            g_cols = st.columns(3)
            for idx, p in enumerate(cat_prods):
                with g_cols[idx % 3]:
                    with st.container(border=True):
                        img_s = str(p.get("Image", ""))
                        if img_s.startswith("data:image") or img_s.startswith("http"):
                            st.image(img_s, use_container_width=True)
                        st.write(f"**{p.get('Name')}**")
                        st.markdown(f"<div class='nc-price-orange'>{CURRENCY} {float(p.get('Price', 0)):,.0f}</div>", unsafe_allow_html=True)
                        if st.button("View", key=f"cat_v_{p['ID']}", use_container_width=True):
                            st.session_state.selected_pid = str(p["ID"])
                            go_to("product_detail")

# ==============================================================================
# PAGE: MY ACCOUNT & ALL MOBILE SUB-PAGES
# ==============================================================================
elif st.session_state.page == "account":
    if not st.session_state.cust_user:
        go_to("login")

    prof = get_my_profile()
    sub = st.session_state.account_subpage

    if sub != "menu":
        if st.button("← Back to My Account"):
            go_to("account", "menu")

    if sub == "menu":
        with st.container(border=True):
            a1, a2 = st.columns([4, 1])
            a1.markdown(f"### 👤 Hello, {st.session_state.cust_name}")
            a1.caption(f"Account ID: `{st.session_state.cust_user}` | Verified NcBazar Member")
            if a2.button("🚪 Logout", use_container_width=True):
                st.session_state.cust_user = None
                st.session_state.cust_name = None
                st.query_params.clear()
                go_to("home")

        st.markdown("#### 📦 My Orders")
        o_c1, o_c2, o_c3, o_c4, o_c5 = st.columns(5)
        if o_c1.button("💳 To Pay", use_container_width=True): go_to("account", "orders")
        if o_c2.button("📦 To Ship", use_container_width=True): go_to("account", "orders")
        if o_c3.button("🚚 To Receive", use_container_width=True): go_to("account", "orders")
        if o_c4.button("⭐ To Review", use_container_width=True): go_to("account", "reviews")
        if o_c5.button("↩️ Returns", use_container_width=True): go_to("account", "returns")

        st.markdown("#### 🛠️ My Services & Settings")
        m1, m2, m3, m4 = st.columns(4)
        if m1.button("🤖 Message (NcBot)", use_container_width=True): go_to("account", "ncbot")
        if m2.button("🎟️ Vouchers", use_container_width=True): go_to("account", "vouchers")
        if m3.button("❤️ My Wishlist", use_container_width=True): go_to("account", "wishlist")
        if m4.button("📍 Address Book", use_container_width=True): go_to("account", "address")

        m5, m6, m7, m8 = st.columns(4)
        if m5.button("💳 Payment Options", use_container_width=True): go_to("account", "payments")
        if m6.button("👤 Account Info", use_container_width=True): go_to("account", "profile")
        if m7.button("🎧 Help Center", use_container_width=True): go_to("account", "help")
        if m8.button("📝 Feedback & Policies", use_container_width=True): go_to("account", "feedback")

    elif sub in ["orders", "returns"]:
        st.subheader("📦 My Orders & Cancellations")
        all_orders = fetch_sheet("Orders")
        my_orders = [o for o in all_orders if f"[@{st.session_state.cust_user}]" in str(o.get("CustomerName", ""))]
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

    elif sub == "ncbot":
        st.subheader("🤖 Virtual Assistant (NcBot)")
        with st.container(border=True):
            for msg in st.session_state.bot_history:
                if msg["role"] == "bot":
                    st.info(f"🤖 **NcBot:** {msg['text']}")
                else:
                    st.success(f"👤 **You:** {msg['text']}")
            q1, q2, q3 = st.columns(3)
            if q1.button("🚚 Delivery Time?", use_container_width=True):
                st.session_state.bot_history.append({"role": "user", "text": "What is the delivery time?"})
                st.session_state.bot_history.append({"role": "bot", "text": "Standard delivery takes 2–4 business days across Nepal, India & Bangladesh!"})
                st.rerun()
            if q2.button("💳 Payment Verification?", use_container_width=True):
                st.session_state.bot_history.append({"role": "user", "text": "How does Trx ID verification work?"})
                st.session_state.bot_history.append({"role": "bot", "text": "After sending payment, enter your SMS Trx ID. Our team verifies it within 3–5 minutes!"})
                st.rerun()
            if q3.button("↩️ Return Policy?", use_container_width=True):
                st.session_state.bot_history.append({"role": "user", "text": "How do I return an item?"})
                st.session_state.bot_history.append({"role": "bot", "text": "You can request a free return within 14 days from My Orders -> Returns!"})
                st.rerun()

    elif sub == "vouchers":
        st.subheader("🎟️ Available NcBazar Vouchers")
        if len(all_vouchers) == 0:
            st.info("There are no vouchers yet.")
        else:
            for v in all_vouchers:
                st.success(f"🎟️ Code: **`{v.get('Code')}`** — Save **{CURRENCY} {v.get('Discount')}** (Min Order: {CURRENCY} {v.get('MinOrder')})")

    elif sub == "wishlist":
        st.subheader("❤️ My Wishlist")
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

    elif sub in ["address", "profile"]:
        st.subheader("👤 Account Information & Address Book")
        with st.container(border=True):
            with st.form("update_profile_form"):
                u_name = st.text_input("Full Name", value=prof.get("ShopName") or st.session_state.cust_name)
                u_email = st.text_input("Email", value=prof.get("Email", ""))
                u_gender = st.selectbox("Gender", ["Male", "Female", "Other"], index=0)
                u_addr = st.text_area("Default Delivery & Billing Address", value=prof.get("Address", ""))
                if st.form_submit_button("💾 Save Changes", type="primary", use_container_width=True):
                    if prof.get("_rowIndex"):
                        post_live_data({"sheet": "Customers", "action": "updateCell", "rowIndex": prof["_rowIndex"], "colIndex": 4, "value": u_name})
                        post_live_data({"sheet": "Customers", "action": "updateCell", "rowIndex": prof["_rowIndex"], "colIndex": 6, "value": u_email})
                        post_live_data({"sheet": "Customers", "action": "updateCell", "rowIndex": prof["_rowIndex"], "colIndex": 9, "value": u_addr})
                        st.session_state.cust_name = u_name
                        st.success("✅ Profile & Address Updated!")

    elif sub == "payments":
        st.subheader("💳 Available Payment Methods")
        for pm in all_payments:
            st.info(f"**{pm.get('MethodName')} ({pm.get('Country')})** — {pm.get('AccountDetails')}")

    elif sub == "reviews":
        st.subheader("⭐ Write a Product Review")
        with st.form("submit_review_form", clear_on_submit=True):
            r_prod = st.selectbox("Select Product", [f"{p['ID']} - {p['Name']}" for p in products] if products else ["No products"])
            r_star = st.slider("Rating (Stars)", 1, 5, 5)
            r_comm = st.text_area("Write your review *")
            if st.form_submit_button("Submit Review", type="primary", use_container_width=True):
                if products and r_comm:
                    pid_sel = r_prod.split(" - ")[0]
                    post_live_data({"sheet": "Reviews", "action": "add", "row": ["ORD-REV", pid_sel, st.session_state.cust_name, str(r_star), r_comm, datetime.now().strftime("%Y-%m-%d")]})
                    st.success("🎉 Thank you for your review!")

    elif sub in ["help", "feedback"]:
        st.subheader("🎧 Help Center, Feedback & Privacy Policy")
        with st.form("support_ticket_form", clear_on_submit=True):
            s_type = st.selectbox("Topic", ["Order / Payment Issue", "App Feedback / Suggestion", "Return / Refund Help"])
            s_msg = st.text_area("Describe your issue or feedback *")
            if st.form_submit_button("Submit to Customer Care", type="primary", use_container_width=True):
                if s_msg:
                    cid = f"CASE-{datetime.now().strftime('%H%M%S')}"
                    post_live_data({"sheet": "Support", "action": "add", "row": [cid, st.session_state.cust_user, s_type, s_msg, "", "Open", datetime.now().strftime("%Y-%m-%d %H:%M")]})
                    st.success(f"✅ Submitted! Case ID: `{cid}`")
        with st.expander("📜 NcBazar Privacy Policy & Terms"):
            st.write("NcBazar protects your personal information, phone number, and delivery address strictly for order fulfillment and customer support.")

# ==============================================================================
# DEFAULT PAGE: EXACT DARAZ HOMEPAGE
# ==============================================================================
else:
    st.markdown("""
    <div class="nc-hero-card">
        <h1>🛍️ NcBazar MEGA SALE — UP TO 70% OFF!</h1>
        <p>Free Delivery • Genuine Brands • Cash on Delivery & Instant Digital Payments</p>
    </div>
    """, unsafe_allow_html=True)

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
                                    go_to("login")
                                else:
                                    st.session_state.cart[pid] = min(avail_stock, st.session_state.cart.get(pid, 0) + 1)
                                    st.rerun()

# ==============================================================================
# EXACT DARAZ FOOTER
# ==============================================================================
st.markdown("""
<div class="nc-footer-wrap">
    <div style="display:flex; flex-wrap:wrap; justify-content:space-between; gap:20px;">
        <div>
            <div class="nc-footer-title">Customer Care</div>
            <div>Help Center • How to Buy • Returns & Refunds • Contact Us</div>
        </div>
        <div>
            <div class="nc-footer-title">NcBazar</div>
            <div>About NcBazar • Careers • NcBazar Blog • Terms & Conditions • Privacy Policy</div>
        </div>
        <div>
            <div class="nc-footer-title">Payment Methods</div>
            <div>💵 Cash on Delivery • 📱 eSewa • 📱 Khalti • 🏦 Bank Transfer</div>
        </div>
    </div>
    <div style="margin-top:14px; font-size:12px; color:#757575;">© 2026 NcBazar Official — All Rights Reserved.</div>
</div>
""", unsafe_allow_html=True)
