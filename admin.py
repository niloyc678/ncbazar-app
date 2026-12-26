import streamlit as st
import requests
import json
from concurrent.futures import ThreadPoolExecutor
import links

# 1. Operation Admin Page Setup
st.set_page_config(page_title="NcBazar Admin Panel - Verification & Operations", page_icon="🛡️", layout="wide")

# 2. Google Apps Script URL (links.py theke asche)
API_URL = links.sheetsLink

# 3. Safe CSS Load (File na thakleo app crash korbe na)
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
    except Exception:
        pass
    return []

# Shob sheet ekshathe fast load korar function
def fetch_all_parallel(sheet_list):
    with ThreadPoolExecutor(max_workers=len(sheet_list)) as executor:
        results = list(executor.map(fetch_sheet, sheet_list))
    return dict(zip(sheet_list, results))

# Google Sheet-e data update korar function
def post_live_data(payload):
    try:
        res = requests.post(API_URL, data=json.dumps(payload), timeout=10)
        st.cache_data.clear()
        return res.status_code == 200
    except Exception:
        return False

# 4. Persistent Admin Login (Safe & Debug-Friendly)
if "op_admin_user" not in st.session_state:
    st.session_state.op_admin_user = st.query_params.get("a_user")

if not st.session_state.op_admin_user:
    st.markdown('<div class="nc-header-box"><h2 style="color:white; margin:0;">🛡️ NcBazar Operations Admin Login</h2><p style="color:#FFF3EC; margin:4px 0 0 0;">Authorized Moderators & Admins Only</p></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        with st.container(border=True):
            with st.form("op_admin_login"):
                u_name = st.text_input("Admin Username", placeholder="ncadmin")
                u_pass = st.text_input("Admin Password", type="password", placeholder="niloy")
                if st.form_submit_button("🔐 Login to Admin Panel", type="primary", use_container_width=True):
                    st.cache_data.clear()
                    users = fetch_sheet("Users")
                    clean_u = u_name.strip()
                    clean_p = u_pass.strip()

                    if len(users) == 0:
                        st.error("⚠️ Google Sheet 'Users' tab theke data asche na! `links.py`-er `sheetsLink` check koro.")
                    else:
                        valid = any(
                            str(u.get("Username", "")).strip() == clean_u
                            and str(u.get("Password", "")).strip() == clean_p
                            and str(u.get("Role", "")).strip() in ["Admin", "MasterAdmin"]
                            and str(u.get("Status", "")).strip() == "Active"
                            for u in users
                        )
                        if valid:
                            st.session_state.op_admin_user = clean_u
                            st.query_params["a_user"] = clean_u
                            st.rerun()
                        else:
                            st.error("❌ Access Denied! Invalid Admin Credentials.")
    st.stop()

# 5. Admin Header + Sync Live Button
h1, h2, h3 = st.columns([4.8, 1.1, 1.1])
with h1:
    st.markdown(f'<div class="nc-header-box"><h2 style="color:white; margin:0;">🛡️ NcBazar Operations & Verification Admin</h2><p style="color:#FFF3EC; margin:4px 0 0 0;">Moderator: <b>{st.session_state.op_admin_user}</b> | Approve Sellers, Check Products & Manage Deliveries</p></div>', unsafe_allow_html=True)
with h2:
    st.write("")
    if st.button("🔄 Sync Live", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
with h3:
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.op_admin_user = None
        st.query_params.clear()
        st.rerun()

# 6. Fast Parallel Load
data_map = fetch_all_parallel(["Settings", "Users", "Products", "Orders"])
settings_data = data_map["Settings"]
users_data = data_map["Users"]
products_data = data_map["Products"]
orders_data = data_map["Orders"]

settings_dict = {str(item["Key"]): str(item["Value"]) for item in settings_data if "Key" in item}
curr = settings_dict.get("currency", "Rs.")

pending_sellers = [u for u in users_data if str(u.get("Role", "")).strip() == "Seller" and str(u.get("Status", "")).strip() == "Pending"]
pending_prods = [p for p in products_data if str(p.get("Status", "")).strip() == "Pending"]

tab1, tab2, tab3 = st.tabs([
    f"🏪 Seller Verifications ({len(pending_sellers)})",
    f"📦 Product Approvals ({len(pending_prods)})",
    f"🚚 Order Delivery Control ({len(orders_data)})"
])

with tab1:
    st.subheader("🏪 New Seller Applications")
    if len(pending_sellers) == 0:
        st.success("✅ No pending seller registrations right now.")
    else:
        for s in pending_sellers:
            with st.container(border=True):
                c1, c2, c3 = st.columns([3, 2, 2])
                c1.write(f"**Shop Name:** {s.get('ShopName')} | **Username:** `{s.get('Username')}`")
                c2.warning("⏳ Waiting for Admin Check")
                with c3:
                    b1, b2 = st.columns(2)
                    if b1.button("✅ Approve", type="primary", key=f"app_sel_{s['_rowIndex']}", use_container_width=True):
                        post_live_data({"sheet": "Users", "action": "updateCell", "rowIndex": s["_rowIndex"], "colIndex": 5, "value": "Active"})
                        st.rerun()
                    if b2.button("❌ Reject", key=f"rej_sel_{s['_rowIndex']}", use_container_width=True):
                        post_live_data({"sheet": "Users", "action": "updateCell", "rowIndex": s["_rowIndex"], "colIndex": 5, "value": "Blocked"})
                        st.rerun()

with tab2:
    st.subheader("📦 Seller Products Waiting for Quality Check")
    if len(pending_prods) == 0:
        st.success("✅ All submitted products have been reviewed!")
    else:
        for p in pending_prods:
            with st.container(border=True):
                ci, cd, ca = st.columns([1.2, 3.8, 2])
                img_src = str(p.get("Image", ""))
                if img_src.startswith("data:image") or img_src.startswith("http"):
                    ci.image(img_src, use_container_width=True)
                else:
                    ci.write("🖼️ No Image")
                cd.markdown(f"**{p.get('Name')}** *(Seller: `{p.get('Seller')}`)*")
                cd.write(f"Category: {p.get('Category')} | Price: **{curr} {p.get('Price')}** | Stock: {p.get('Stock')}")
                cd.caption(p.get("Desc"))
                with ca:
                    if st.button("✅ Approve & Publish", type="primary", key=f"app_prd_{p['_rowIndex']}", use_container_width=True):
                        post_live_data({"sheet": "Products", "action": "updateCell", "rowIndex": p["_rowIndex"], "colIndex": 10, "value": "Approved"})
                        st.rerun()
                    if st.button("❌ Reject Product", key=f"rej_prd_{p['_rowIndex']}", use_container_width=True):
                        post_live_data({"sheet": "Products", "action": "updateCell", "rowIndex": p["_rowIndex"], "colIndex": 10, "value": "Rejected"})
                        st.rerun()

with tab3:
    st.subheader("🚚 Customer Orders & Delivery Status")
    if len(orders_data) == 0:
        st.info("No customer orders yet.")
    else:
        for o in reversed(orders_data):
            with st.container(border=True):
                o1, o2, o3 = st.columns([3, 3, 2])
                o1.write(f"**ID:** `{o.get('OrderID')}` | **{o.get('CustomerName')}** ({o.get('Phone')})")
                o1.caption(f"📍 {o.get('City')} - {o.get('Address')}")
                o2.write(f"🛍️ {o.get('Items')}")
                o2.write(f"💰 **{curr} {o.get('Total')}** ({o.get('Payment')})")
                with o3:
                    statuses = ["Pending", "Confirmed", "Out for Delivery", "Delivered", "Cancelled"]
                    raw_st = str(o.get("Status", "Pending")).strip()
                    cur_st = raw_st if raw_st in statuses else "Pending"
                    new_st = st.selectbox("Status", statuses, index=statuses.index(cur_st), key=f"ord_{o['_rowIndex']}")
                    if new_st != cur_st:
                        post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": new_st})
                        st.rerun()
