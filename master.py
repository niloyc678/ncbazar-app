import streamlit as st
import requests
import json
import base64
from PIL import Image
import io
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import links

# 1. Master Admin Page Setup
st.set_page_config(page_title="NcBazar Master Admin HQ", page_icon="👑", layout="wide")

# 2. Google Apps Script URL (links.py theke asche)
API_URL = links.sheetsLink

# 3. Shared Daraz CSS load kora
try:
    with open("style.css") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass

# Google Sheet theke data anar function
@st.cache_data(ttl=60, show_spinner=False)
def fetch_sheet(sheet_name):
    try:
        res = requests.get(f"{API_URL}?sheet={sheet_name}", timeout=10)
        if res.status_code == 200:
            data = res.json()
            if isinstance(data, list):
                return data
    except Exception as e:
        st.session_state["last_api_error"] = str(e)
    return []

# Shob sheet ekshathe fast load korar function
def fetch_all_parallel(sheet_list):
    with ThreadPoolExecutor(max_workers=len(sheet_list)) as executor:
        results = list(executor.map(fetch_sheet, sheet_list))
    return dict(zip(sheet_list, results))

# Google Sheet-e data pathano/update korar function
def post_live_data(payload):
    try:
        res = requests.post(API_URL, data=json.dumps(payload), timeout=10)
        st.cache_data.clear()
        return res.status_code == 200
    except Exception:
        return False

# QR Code image choto kore Base64 banano
def process_qr_image(uploaded_file):
    img = Image.open(uploaded_file)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((280, 280))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=75)
    b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64_str}"

# 4. Persistent Master Admin Login (Safe & Debug-Friendly)
if "master_logged_in" not in st.session_state:
    st.session_state.master_logged_in = (st.query_params.get("m_auth") == "1")

if not st.session_state.master_logged_in:
    st.markdown('<div class="nc-header-box"><h2 style="color:white; margin:0;">👑 NcBazar Master Admin Portal</h2><p style="color:#FFF3EC; margin:4px 0 0 0;">Restricted Access: Platform Owner HQ Only</p></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        with st.container(border=True):
            with st.form("master_login"):
                u_name = st.text_input("Master Username", placeholder="master")
                u_pass = st.text_input("Master Password", type="password", placeholder="1234")
                if st.form_submit_button("🔐 Login to Master HQ", type="primary", use_container_width=True):
                    st.cache_data.clear()
                    users = fetch_sheet("Users")
                    
                    clean_u = u_name.strip()
                    clean_p = u_pass.strip()

                    if len(users) == 0:
                        st.error("⚠️ Google Sheet 'Users' tab theke kono data asche na! `links.py`-er `sheetsLink` check koro (Apps Script 'Anyone' access diye deploy kora ache kina dekho).")
                    else:
                        valid = any(
                            str(u.get("Username", "")).strip() == clean_u
                            and str(u.get("Password", "")).strip() == clean_p
                            and str(u.get("Role", "")).strip() == "MasterAdmin"
                            and str(u.get("Status", "")).strip() == "Active"
                            for u in users
                        )
                        if valid:
                            st.session_state.master_logged_in = True
                            st.query_params["m_auth"] = "1"
                            st.rerun()
                        else:
                            st.error("❌ Invalid Master Admin Credentials! Username/Password ba Google Sheet-e Role='MasterAdmin' & Status='Active' check koro.")
    st.stop()

# 5. Header, Portal Links, Sync & Logout
h1, h2, h3 = st.columns([4.8, 1.1, 1.1])
with h1:
    st.markdown('<div class="nc-header-box"><h2 style="color:white; margin:0;">👑 NcBazar Master Admin HQ</h2><p style="color:#FFF3EC; margin:4px 0 0 0;">Platform Control Center | Verify Trx IDs, Vouchers, Accounts & Staff</p></div>', unsafe_allow_html=True)
with h2:
    st.write("")
    if st.button("🔄 Sync Live", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
with h3:
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.master_logged_in = False
        st.query_params.clear()
        st.rerun()

# Shob site-e direct jawar quick link bar
st.markdown(
    f"🔗 **Quick Portals:** "
    f"[🛍️ Customer Store]({links.customersLink}) | "
    f"[🏪 Seller Center]({links.sellersLink}) | "
    f"[🛡️ Admin Panel]({links.adminsLink})"
)

# 6. Fast Parallel Load (Shob sheet data load)
data_map = fetch_all_parallel(["Settings", "Users", "Customers", "Products", "Orders", "PaymentMethods", "Transactions", "Vouchers", "Support"])
settings_data = data_map["Settings"]
users_data = data_map["Users"]
customers_data = data_map["Customers"]
products_data = data_map["Products"]
orders_data = data_map["Orders"]
payments_data = data_map["PaymentMethods"]
trx_data = data_map["Transactions"]
vouchers_data = data_map["Vouchers"]
support_data = data_map["Support"]

settings_dict = {str(item["Key"]): str(item["Value"]) for item in settings_data if "Key" in item}
curr = settings_dict.get("currency", "Rs.")
default_country = settings_dict.get("default_payment_country", "Nepal")

# Top Metrics
m1, m2, m3, m4 = st.columns(4)
total_rev = sum(float(o.get("Total", 0)) for o in orders_data if str(o.get("Total", "")).replace('.','',1).isdigit())
m1.metric("🛍️ Registered Customers", len(customers_data))
m2.metric("🏪 Sellers & Admins", len(users_data))
m3.metric("📦 Total Products", len(products_data))
m4.metric("💰 Total Sales", f"{curr} {total_rev:,.0f}")

st.divider()

tab_trx, tab1, tab_vouch, tab2, tab3, tab4, tab5 = st.tabs([
    "💳 Verify Trx IDs",
    "🏦 Account Details",
    "🎟️ Vouchers",
    "💱 Currency & Country",
    "🚚 Delivery Rules",
    "👥 Staff & Customers",
    "📊 Live Overview"
])

# --- TAB 1: ENTER & MANAGE SMS TRANSACTION IDs ---
with tab_trx:
    st.subheader("💳 Enter Received Payment Transaction ID (From Phone SMS)")
    tx_c1, tx_c2 = st.columns([1.6, 2.4])
    saved_method_opts = [f"{pm.get('MethodName')} ({pm.get('Country')})" for pm in payments_data if pm.get("MethodName")]
    if len(saved_method_opts) == 0:
        saved_method_opts = ["No Account Saved Yet (Add in Account Details)"]
    
    with tx_c1:
        with st.container(border=True):
            st.markdown("### ➕ Enter New Trx")
            with st.form("enter_new_trx_form", clear_on_submit=True):
                new_trx_id = st.text_input("Enter New Trx ID *", placeholder="e.g., 0A9B8C7D")
                trx_amount = st.number_input(f"Received Amount ({curr}) (0 = Any)", min_value=0, value=0, step=10)
                trx_method = st.selectbox("Select Payment Method *", saved_method_opts)
                if st.form_submit_button("💾 Save New Trx ID", type="primary", use_container_width=True):
                    clean_trx = new_trx_id.strip().upper()
                    if len(clean_trx) < 4:
                        st.error("⚠️ Please enter a valid Transaction ID!")
                    else:
                        st.cache_data.clear()
                        existing_trx = fetch_sheet("Transactions")
                        if any(str(t.get("TrxID", "")).strip().upper() == clean_trx for t in existing_trx):
                            st.error("❌ This Trx ID is already saved in the sheet!")
                        else:
                            time_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            row_payload = [clean_trx, str(trx_amount), trx_method, "Unused", "", time_now]
                            if post_live_data({"sheet": "Transactions", "action": "add", "row": row_payload}):
                                st.success(f"✅ **Trx ID `{clean_trx}` ({trx_method}) Saved!**")
                                st.rerun()

    with tx_c2:
        with st.container(border=True):
            st.markdown("### 📋 Saved Transaction IDs in Google Sheet")
            if len(trx_data) == 0:
                st.info("No Transaction IDs saved yet. Enter SMS Trx ID on the left.")
            else:
                for t in reversed(trx_data):
                    t1, t2, t3, t4 = st.columns([2.2, 1.8, 2, 1])
                    t_id = str(t.get("TrxID", ""))
                    t_amt = str(t.get("Amount", "0"))
                    t_st = str(t.get("Status", "Unused"))
                    t1.markdown(f"**`{t_id}`**")
                    t1.caption(f"Method: {t.get('Method')} | {t.get('AddedTime')}")
                    t2.write(f"Amt: **{curr} {t_amt}**" if t_amt != "0" else "Amt: **Any**")
                    if t_st == "Unused":
                        t3.success("🟢 Unused (Ready)")
                    else:
                        t3.warning(f"🔒 Used ({t.get('UsedByOrder')})")
                    if t4.button("🗑️", key=f"del_tx_{t['_rowIndex']}"):
                        post_live_data({"sheet": "Transactions", "action": "deleteRow", "rowIndex": t["_rowIndex"]})
                        st.rerun()
                    st.divider()

# --- TAB 2: ACCOUNT DETAILS ---
with tab1:
    st.subheader("🏦 Add & Manage Your Receiving Accounts (Country by Country)")
    ac_col1, ac_col2 = st.columns([1.6, 2.4])
    with ac_col1:
        with st.container(border=True):
            st.markdown("### ➕ Add New Account")
            with st.form("add_account_form", clear_on_submit=True):
                acc_country = st.selectbox("Select Country *", ["Nepal", "India", "Bangladesh", "USA / International", "UAE", "UK"])
                acc_method = st.text_input("Payment Method Name *", placeholder="e.g., eSewa, Khalti, Bank Transfer")
                acc_info = st.text_area("Account / UPI / Bank Details *", placeholder="e.g., Account Name: NC | eSewa ID: 98XXXXXXXX")
                acc_qr = st.file_uploader("Upload QR Code Photo (Optional)", type=["jpg", "jpeg", "png", "webp"])
                if st.form_submit_button("💾 Save to Account Details", type="primary", use_container_width=True):
                    if not acc_method.strip() or not acc_info.strip():
                        st.error("⚠️ Payment Method Name and Account Details are required!")
                    else:
                        qr_str = process_qr_image(acc_qr) if acc_qr is not None else ""
                        if post_live_data({"sheet": "PaymentMethods", "action": "add", "row": [acc_country, acc_method.strip(), acc_info.strip(), qr_str, "No", "Active"]}):
                            st.success(f"🎉 **{acc_method} ({acc_country})** added!")
                            st.rerun()

    with ac_col2:
        with st.container(border=True):
            st.markdown("### 📋 Your Saved Accounts by Country")
            if len(payments_data) == 0:
                st.info("No accounts added yet.")
            else:
                saved_countries = sorted(list(set(str(p.get("Country")) for p in payments_data if p.get("Country"))))
                for c_name in saved_countries:
                    st.markdown(f"#### 🌍 {c_name}")
                    c_accounts = [p for p in payments_data if str(p.get("Country")) == c_name]
                    for pm in c_accounts:
                        p1, p2, p3, p4 = st.columns([1.2, 3, 1.5, 1])
                        qr_val = str(pm.get("QR_Image", ""))
                        if qr_val.startswith("data:image") or qr_val.startswith("http"):
                            p1.image(qr_val, use_container_width=True)
                        else:
                            p1.write("💳 No QR")
                        p2.markdown(f"**{pm.get('MethodName')}**")
                        p2.caption(pm.get("AccountDetails"))
                        p3.write("🟢 Active" if pm.get("Status") == "Active" else "⚪ Off")
                        if p4.button("🗑️", key=f"del_acc_{pm['_rowIndex']}"):
                            post_live_data({"sheet": "PaymentMethods", "action": "deleteRow", "rowIndex": pm["_rowIndex"]})
                            st.rerun()
                    st.divider()

# --- TAB 3: VOUCHER & PROMO CODE MANAGER ---
with tab_vouch:
    st.subheader("🎟️ Create & Manage NcBazar Promo Vouchers")
    vc1, vc2 = st.columns([1.5, 2.5])
    with vc1:
        with st.container(border=True):
            st.markdown("### ➕ New Voucher Code")
            with st.form("add_voucher_form", clear_on_submit=True):
                v_code = st.text_input("Voucher Code *", placeholder="e.g., NCBAZAR100")
                v_disc = st.number_input(f"Discount Amount ({curr}) *", min_value=1, value=100, step=10)
                v_min = st.number_input(f"Minimum Order ({curr}) *", min_value=0, value=500, step=50)
                if st.form_submit_button("💾 Create Voucher", type="primary", use_container_width=True):
                    if v_code.strip():
                        post_live_data({"sheet": "Vouchers", "action": "add", "row": [v_code.strip().upper(), str(v_disc), str(v_min), "Active"]})
                        st.success(f"🎉 Voucher `{v_code.strip().upper()}` created!")
                        st.rerun()
    with vc2:
        with st.container(border=True):
            st.markdown("### 📋 Active Vouchers")
            if len(vouchers_data) == 0:
                st.info("No vouchers created yet.")
            else:
                for v in vouchers_data:
                    c1, c2, c3, c4 = st.columns([2, 2, 2, 1])
                    c1.write(f"🎟️ **`{v.get('Code')}`**")
                    c2.write(f"Off: **{curr} {v.get('Discount')}**")
                    c3.write(f"Min: {curr} {v.get('MinOrder')}")
                    if c4.button("🗑️", key=f"del_v_{v['_rowIndex']}"):
                        post_live_data({"sheet": "Vouchers", "action": "deleteRow", "rowIndex": v["_rowIndex"]})
                        st.rerun()

# --- TAB 4: GLOBAL CURRENCY & COUNTRY ---
with tab2:
    with st.container(border=True):
        st.subheader("💱 1. Store Currency Setting")
        curr_row = next((s for s in settings_data if str(s.get("Key")) == "currency"), None)
        cur_options = ["Rs.", "₹", "৳", "$", "€", "£"]
        c_sel1, c_sel2 = st.columns([2.5, 1.5])
        with c_sel1:
            selected_curr = st.selectbox("Select Active Store Currency:", cur_options, index=cur_options.index(curr) if curr in cur_options else 0)
        with c_sel2:
            st.write("")
            st.write("")
            if st.button("💾 Update Currency", type="primary", use_container_width=True):
                if curr_row:
                    post_live_data({"sheet": "Settings", "action": "updateCell", "rowIndex": curr_row["_rowIndex"], "colIndex": 2, "value": selected_curr})
                else:
                    post_live_data({"sheet": "Settings", "action": "add", "row": ["currency", selected_curr]})
                st.rerun()

        st.divider()
        st.subheader("🌍 2. Default Country & Auto-Loaded Payment Methods")
        all_countries = ["Nepal", "India", "Bangladesh", "USA / International", "UAE", "UK"]
        dc1, dc2 = st.columns([2.5, 1.5])
        with dc1:
            chosen_country = st.selectbox("Select Default Country:", all_countries, index=all_countries.index(default_country) if default_country in all_countries else 0)
        with dc2:
            st.write("")
            st.write("")
            if chosen_country == default_country:
                st.success(f"⭐ **{chosen_country}** is Active Default")
            else:
                if st.button(f"⭐ Set {chosen_country} as Default", type="primary", use_container_width=True):
                    def_row = next((s for s in settings_data if str(s.get("Key")) == "default_payment_country"), None)
                    if def_row:
                        post_live_data({"sheet": "Settings", "action": "updateCell", "rowIndex": def_row["_rowIndex"], "colIndex": 2, "value": chosen_country})
                    else:
                        post_live_data({"sheet": "Settings", "action": "add", "row": ["default_payment_country", chosen_country]})
                    st.rerun()

        country_methods = [pm for pm in payments_data if str(pm.get("Country")) == chosen_country]
        if len(country_methods) == 0:
            st.warning(f"⚠️ No accounts saved for **{chosen_country}** yet!")
        else:
            for pm in country_methods:
                mc1, mc2, mc3 = st.columns([3, 3, 2])
                is_on = (pm.get("Status") == "Active")
                checked = mc1.checkbox(f"**{pm.get('MethodName')}**", value=is_on, key=f"auto_chk_{pm['_rowIndex']}")
                mc2.caption(f"Account: {pm.get('AccountDetails')}")
                if checked != is_on:
                    new_status = "Active" if checked else "Inactive"
                    post_live_data({"sheet": "PaymentMethods", "action": "updateCell", "rowIndex": pm["_rowIndex"], "colIndex": 6, "value": new_status})
                    st.rerun()
                mc3.write("🟢 Showing on Store" if is_on else "⚪ Hidden")
                st.divider()

# --- TAB 5: DELIVERY SETTINGS ---
with tab3:
    with st.container(border=True):
        st.subheader("🚚 Store Delivery Charge & Free Shipping Rules")
        del_charge_row = next((s for s in settings_data if str(s.get("Key")) == "delivery_charge"), None)
        free_lim_row = next((s for s in settings_data if str(s.get("Key")) == "free_delivery_limit"), None)
        cur_del = int(float(del_charge_row["Value"])) if del_charge_row else 120
        cur_free = int(float(free_lim_row["Value"])) if free_lim_row else 2000
        with st.form("delivery_settings_form"):
            d1, d2 = st.columns(2)
            new_del_charge = d1.number_input(f"Standard Delivery Charge ({curr})", min_value=0, value=cur_del, step=10)
            new_free_limit = d2.number_input(f"Minimum Order for FREE Delivery ({curr})", min_value=0, value=cur_free, step=100)
            if st.form_submit_button("💾 Save Delivery Settings", type="primary", use_container_width=True):
                if del_charge_row:
                    post_live_data({"sheet": "Settings", "action": "updateCell", "rowIndex": del_charge_row["_rowIndex"], "colIndex": 2, "value": str(new_del_charge)})
                else:
                    post_live_data({"sheet": "Settings", "action": "add", "row": ["delivery_charge", str(new_del_charge)]})
                if free_lim_row:
                    post_live_data({"sheet": "Settings", "action": "updateCell", "rowIndex": free_lim_row["_rowIndex"], "colIndex": 2, "value": str(new_free_limit)})
                else:
                    post_live_data({"sheet": "Settings", "action": "add", "row": ["free_delivery_limit", str(new_free_limit)]})
                st.rerun()

# --- TAB 6: STAFF & SEPARATE CUSTOMERS MANAGEMENT ---
with tab4:
    col_add, col_list = st.columns([1.4, 2.6])
    with col_add:
        with st.container(border=True):
            st.subheader("➕ Add Seller or Admin")
            with st.form("create_user_form", clear_on_submit=True):
                new_user = st.text_input("Username *")
                new_pass = st.text_input("Password *")
                new_role = st.selectbox("Select Role *", ["Seller", "Admin"])
                new_shop = st.text_input("Shop Name / Department *")
                if st.form_submit_button("✅ Create Staff Account", type="primary", use_container_width=True):
                    if new_user and new_pass and new_shop:
                        if not any(str(u.get("Username")).strip() == new_user.strip() for u in users_data):
                            post_live_data({"sheet": "Users", "action": "add", "row": [new_user.strip(), new_pass.strip(), new_role, new_shop.strip(), "Active"]})
                            st.rerun()
                        else:
                            st.error("❌ Username exists!")

    with col_list:
        with st.container(border=True):
            st.subheader("🏪 Staff & Sellers (`Users` Tab)")
            for u in users_data:
                u1, u2, u3, u4 = st.columns([2, 2, 2, 2])
                u1.write(f"**{u.get('Username')}** ({u.get('Role')})")
                u2.write(f"🏪 {u.get('ShopName')}")
                u3.write(f"Status: **{u.get('Status')}**")
                with u4:
                    if u.get("Role") != "MasterAdmin":
                        new_st = "Blocked" if u.get("Status") == "Active" else "Active"
                        if st.button("🚫 Block" if u.get("Status") == "Active" else "✅ Activate", key=f"usr_{u.get('Username')}"):
                            post_live_data({"sheet": "Users", "action": "updateCell", "rowIndex": u["_rowIndex"], "colIndex": 5, "value": new_st})
                            st.rerun()
                st.divider()

            st.subheader("🛍️ Registered Clients (`Customers` Tab)")
            if len(customers_data) == 0:
                st.info("No customers registered yet.")
            else:
                for c in customers_data:
                    c1, c2, c3, c4 = st.columns([2, 2, 2, 2])
                    c1.write(f"**{c.get('Username')}**")
                    c2.write(f"👤 {c.get('ShopName')}")
                    c3.write(f"Status: **{c.get('Status')}**")
                    with c4:
                        new_cst = "Blocked" if c.get("Status") == "Active" else "Active"
                        if st.button("🚫 Suspend" if c.get("Status") == "Active" else "✅ Activate", key=f"cst_{c['_rowIndex']}"):
                            post_live_data({"sheet": "Customers", "action": "updateCell", "rowIndex": c["_rowIndex"], "colIndex": 5, "value": new_cst})
                            st.rerun()
                    st.divider()

# --- TAB 7: LIVE OVERVIEW & SUPPORT TICKETS ---
with tab5:
    st.subheader("🎧 Customer Support & Feedback Cases")
    st.dataframe(support_data, use_container_width=True)
    st.subheader("📦 All Products")
    st.dataframe(products_data, use_container_width=True)
    st.subheader("🚚 All Orders")
    st.dataframe(orders_data, use_container_width=True)
