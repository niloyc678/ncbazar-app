import streamlit as st
import requests
import json
import base64
from PIL import Image
import io
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import links

# 1. Seller Portal Page Setup
st.set_page_config(page_title="NcBazar Seller Center - Shop Portal", page_icon="🏪", layout="wide")

# 2. Google Apps Script URL (links.py theke asche)
API_URL = links.sheetsLink

# 3. Safe CSS Load + Guaranteed Header Banner Style
try:
    with open("style.css") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass

st.markdown("""
<style>
.nc-header-box {
    background: linear-gradient(90deg, #F85606 0%, #FF7833 100%);
    padding: 16px 22px;
    border-radius: 10px;
    margin-bottom: 12px;
    box-shadow: 0 3px 10px rgba(248, 86, 6, 0.2);
}
</style>
""", unsafe_allow_html=True)

# Google Sheet theke data anar function (Timeout 30s kora hoyeche jate boro image thakleo load hoy)
@st.cache_data(ttl=20, show_spinner=False)
def fetch_sheet(sheet_name):
    try:
        res = requests.get(f"{API_URL}?sheet={sheet_name}", timeout=30)
        if res.status_code == 200:
            data = res.json()
            if isinstance(data, list):
                return data
    except Exception:
        pass
    return []

def fetch_all_parallel(sheet_list):
    with ThreadPoolExecutor(max_workers=len(sheet_list)) as executor:
        results = list(executor.map(fetch_sheet, sheet_list))
    return dict(zip(sheet_list, results))

def post_live_data(payload):
    try:
        res = requests.post(API_URL, data=json.dumps(payload), timeout=15)
        st.cache_data.clear()
        return res.status_code == 200
    except Exception:
        return False

# Jekono column case/space thakleo value ber korar smart helper
def get_val(row_dict, target_key, default=""):
    for k, v in row_dict.items():
        if str(k).strip().lower() == target_key.lower():
            return str(v).strip()
    return default

# Product image choto kore Base64 banano
def process_uploaded_image(uploaded_file):
    img = Image.open(uploaded_file)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((320, 320))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=70)
    b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64_str}"

# 4. Persistent Seller Login (Users tab check kore)
if "seller_user" not in st.session_state:
    st.session_state.seller_user = st.query_params.get("s_user")
if "seller_shop" not in st.session_state:
    st.session_state.seller_shop = st.query_params.get("s_shop")

# 5. Seller Login & Registration
if not st.session_state.seller_user:
    st.markdown('<div class="nc-header-box"><h2 style="color:white; margin:0;">🏪 NcBazar Seller Center</h2><p style="color:#FFF3EC; margin:4px 0 0 0;">Grow your business with NcBazar | Manage your shop & orders</p></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2.5, 1])
    with c2:
        with st.container(border=True):
            tab_login, tab_reg = st.tabs(["🔑 Seller Login", "📝 Register New Shop"])
            with tab_login:
                with st.form("seller_login_form"):
                    u_name = st.text_input("Seller Username")
                    u_pass = st.text_input("Password", type="password")
                    if st.form_submit_button("🔓 Login to My Shop", type="primary", use_container_width=True):
                        st.cache_data.clear()
                        users = fetch_sheet("Users")
                        clean_u = u_name.strip()
                        clean_p = u_pass.strip()
                        
                        found = next(
                            (
                                u for u in users
                                if get_val(u, "Username") == clean_u
                                and get_val(u, "Password") == clean_p
                                and get_val(u, "Role").lower() == "seller"
                            ),
                            None
                        )
                        if found:
                            u_status = get_val(found, "Status").lower()
                            if u_status == "active":
                                st.session_state.seller_user = get_val(found, "Username")
                                st.session_state.seller_shop = get_val(found, "ShopName")
                                st.query_params["s_user"] = st.session_state.seller_user
                                st.query_params["s_shop"] = st.session_state.seller_shop
                                st.rerun()
                            elif u_status == "pending":
                                st.warning("⏳ **Verification Pending:** Admin verification takes **3 to 4 hours**.")
                            else:
                                st.error("🚫 Your seller account is Blocked.")
                        else:
                            st.error("❌ Invalid Seller Username or Password!")

            with tab_reg:
                st.info("ℹ️ After registration, our Admin team will verify your shop details within **3 to 4 hours**.")
                with st.form("seller_reg_form", clear_on_submit=True):
                    reg_shop = st.text_input("Shop / Business Name *")
                    reg_user = st.text_input("Choose Username *")
                    reg_pass = st.text_input("Create Password *", type="password")
                    if st.form_submit_button("📩 Submit Shop Registration", type="primary", use_container_width=True):
                        if not reg_shop.strip() or not reg_user.strip() or not reg_pass.strip():
                            st.error("⚠️ Please fill in all fields!")
                        else:
                            st.cache_data.clear()
                            users = fetch_sheet("Users")
                            if any(get_val(u, "Username") == reg_user.strip() for u in users):
                                st.error("❌ Username already taken!")
                            else:
                                if post_live_data({"sheet": "Users", "action": "add", "row": [reg_user.strip(), reg_pass.strip(), "Seller", reg_shop.strip(), "Pending"]}):
                                    st.success("🎉 **Registration Submitted!** Please wait **3 to 4 hours** for Admin approval.")
    st.stop()

# 6. Fast Parallel Load (With Spinner)
with st.spinner("⏳ Loading your shop products & orders..."):
    data_map = fetch_all_parallel(["Settings", "Products", "Orders"])

settings_dict = {get_val(item, "Key"): get_val(item, "Value") for item in data_map["Settings"] if get_val(item, "Key")}
curr = settings_dict.get("currency", "Rs.")

my_products = [p for p in data_map["Products"] if get_val(p, "Seller") == st.session_state.seller_user]
my_orders = [o for o in data_map["Orders"] if get_val(o, "Seller") == st.session_state.seller_user]

# 7. Seller Dashboard Header
h1, h2, h3 = st.columns([4.8, 1.1, 1.1])
with h1:
    st.markdown(f'<div class="nc-header-box"><h2 style="color:white; margin:0;">🏪 {st.session_state.seller_shop} (Seller Dashboard)</h2><p style="color:#FFF3EC; margin:4px 0 0 0;">Account: <b>{st.session_state.seller_user}</b> | Currency: <b>{curr}</b></p></div>', unsafe_allow_html=True)
with h2:
    st.write("")
    if st.button("🔄 Sync Live", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
with h3:
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.seller_user = None
        st.session_state.seller_shop = None
        st.query_params.clear()
        st.rerun()

# 8. Order Alerts
confirmed_orders = [o for o in my_orders if get_val(o, "Status").lower() == "confirmed"]
cod_pending_orders = [o for o in my_orders if get_val(o, "Status").lower() == "pending"]
if len(confirmed_orders) > 0:
    st.success(f"🔔 **NEW CONFIRMED ORDER:** {len(confirmed_orders)} Confirmed Order(s) ready for packing!")
if len(cod_pending_orders) > 0:
    st.warning(f"📞 **ACTION REQUIRED (COD):** {len(cod_pending_orders)} Cash on Delivery Order(s) waiting for confirmation!")

# 9. Seller Control Tabs
t1, t2, t3 = st.tabs([
    "➕ Add New Product",
    f"📦 My Products ({len(my_products)})",
    f"🚚 My Shop Orders ({len(my_orders)})"
])

with t1:
    with st.container(border=True):
        st.subheader("➕ Submit Product with Device Photo")
        with st.form("seller_add_prod", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                p_name = st.text_input("Product Name *")
                p_cat = st.selectbox("Category *", ["Electronics", "Fashion", "Home & Living", "Gadgets", "Accessories", "Beauty & Health"])
                p_stock = st.number_input("Stock Quantity *", min_value=1, value=10)
            with c2:
                p_old = st.number_input(f"Regular Price ({curr}) *", min_value=1, value=1500)
                p_price = st.number_input(f"Selling Price ({curr}) *", min_value=1, value=1200)
                p_file = st.file_uploader("Upload Product Photo from Device *", type=["jpg", "jpeg", "png", "webp"])
            p_desc = st.text_area("Product Description *")
            if st.form_submit_button("✅ Submit Product", type="primary", use_container_width=True):
                if not p_name.strip() or not p_desc.strip() or p_file is None:
                    st.error("⚠️ Please enter Product Name, Description, and upload a Photo!")
                else:
                    prod_id = f"PRD-{datetime.now().strftime('%H%M%S')}"
                    encoded_img = process_uploaded_image(p_file)
                    payload = {
                        "sheet": "Products",
                        "action": "add",
                        "row": [
                            prod_id,
                            st.session_state.seller_user,
                            p_name.strip(),
                            p_cat,
                            str(p_old),
                            str(p_price),
                            str(p_stock),
                            p_desc.strip(),
                            encoded_img,
                            "Pending",
                            "Default"
                        ]
                    }
                    if post_live_data(payload):
                        st.success(f"🎉 **{p_name}** submitted! Sent to Admin for approval.")
                        st.rerun()
                    else:
                        st.error("❌ Failed to save product! Check Google Sheet connection.")

with t2:
    st.subheader(f"📦 Your Listed Products ({len(my_products)})")
    if len(my_products) == 0:
        st.info("You haven't added any products yet (or click Sync Live to refresh).")
    else:
        for p in reversed(my_products):
            with st.container(border=True):
                col_i, col_d, col_s = st.columns([1.2, 4, 1.8])
                img_src = get_val(p, "Image")
                if img_src.startswith("data:image") or img_src.startswith("http"):
                    col_i.image(img_src, use_container_width=True)
                else:
                    col_i.write("🖼️ No Image")
                col_d.markdown(f"**{get_val(p, 'Name')}** ({get_val(p, 'Category')})")
                col_d.write(f"Price: **{curr} {get_val(p, 'Price')}** (Old: ~~{curr} {get_val(p, 'OldPrice')}~~) | Stock: {get_val(p, 'Stock')}")
                col_d.caption(get_val(p, "Desc"))
                
                # Smart Case-Insensitive Status Check
                status = get_val(p, "Status").lower()
                if status == "approved":
                    col_s.success("🟢 Live on Store")
                elif status == "pending" or status == "":
                    col_s.warning("🟡 Pending Check")
                elif status == "rejected":
                    col_s.error("🔴 Rejected")
                else:
                    col_s.info(f"ℹ️ {get_val(p, 'Status')}")

with t3:
    st.subheader(f"🚚 Orders Received ({len(my_orders)})")
    if len(my_orders) == 0:
        st.info("No orders received for your shop yet.")
    else:
        for o in reversed(my_orders):
            with st.container(border=True):
                oc1, oc2, oc3 = st.columns([3, 3, 2])
                with oc1:
                    st.markdown(f"**Order ID:** `{get_val(o, 'OrderID')}`")
                    st.write(f"👤 **{get_val(o, 'CustomerName')}**")
                    st.write(f"📞 **{get_val(o, 'Phone')}** | 📍 {get_val(o, 'City')}, {get_val(o, 'Address')}")
                with oc2:
                    st.write(f"🛍️ **Items:** {get_val(o, 'Items')}")
                    st.write(f"💰 **Total:** {curr} {get_val(o, 'Total')}")
                    st.caption(f"💳 Payment: {get_val(o, 'Payment')} | 🕒 {get_val(o, 'Time')}")
                with oc3:
                    cur_status = get_val(o, "Status", "Pending")
                    if cur_status.lower() == "pending":
                        st.warning("🟡 COD: Needs Confirmation")
                        if st.button("✅ Confirm COD Order", type="primary", key=f"conf_{o['_rowIndex']}", use_container_width=True):
                            post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": "Confirmed"})
                            st.rerun()
                        if st.button("❌ Cancel Order", key=f"canc_{o['_rowIndex']}", use_container_width=True):
                            post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": "Cancelled"})
                            st.rerun()
                    elif cur_status.lower() == "confirmed":
                        st.success("🟢 Order Confirmed!")
                        if st.button("🚚 Mark Out for Delivery", type="primary", key=f"ship_{o['_rowIndex']}", use_container_width=True):
                            post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": "Out for Delivery"})
                            st.rerun()
                    else:
                        st.info(f"Status: **{cur_status}**")
