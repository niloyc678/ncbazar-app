import streamlit as st
from datetime import datetime, timedelta
import time

def render_mobile_app(
    products, product_map, all_payments, all_vouchers, all_reviews, my_wishlist,
    CURRENCY, DELIVERY_CHARGE, FREE_DELIVERY_LIMIT, DEFAULT_PAY_COUNTRY, SELLER_URL,
    get_val, get_my_profile, open_auth_modal, go_to, post_live_data, deduct_product_stocks, fetch_sheet, fetch_sheet_fresh
):
    # 1. Daraz Mobile App Specific CSS (Forces horizontal columns on phone & hides desktop header)
    st.markdown("""
    <style>
        /* Hide Streamlit chrome & bottom 'Built with Streamlit' bar */
    #MainMenu, footer, header, [data-testid="stToolbar"], [data-testid="stDecoration"], .viewerBadge_container__1QSob {
        display: none !important;
    }
    html, body, [data-testid="stAppViewContainer"], .main {
        overflow-x: hidden !important;
        max-width: 100vw !important;
    }
    .block-container {
        padding: 0.35rem 0.5rem 5.5rem 0.5rem !important;
        max-width: 100vw !important;
        width: 100% !important;
        overflow-x: hidden !important;
    }

    /* Force horizontal columns to fit 100% inside phone screen without overflow */
    div[data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        width: 100% !important;
        max-width: 100% !important;
        gap: 6px !important;
        align-items: stretch !important;
        box-sizing: border-box !important;
    }
    div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
    div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
        min-width: 0 !important;
        max-width: 100% !important;
        flex: 1 1 0% !important;
        width: 0 !important;
        overflow: hidden !important;
    }
    
    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 6px !important;
        width: 100% !important;
        max-width: 100% !important;
        box-sizing: border-box !important;
    }


    /* Top App Install Strip */
    .nc-m-appbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #FFFFFF;
        padding: 6px 8px;
        border-bottom: 1px solid #F0F0F0;
        margin-bottom: 6px;
    }
    .nc-m-applogo {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .nc-m-iconbox {
        background: #F85606;
        color: white;
        font-weight: 900;
        font-size: 16px;
        width: 32px;
        height: 32px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .nc-m-openbtn {
        background: #F85606;
        color: white !important;
        padding: 5px 14px;
        border-radius: 16px;
        font-size: 12px;
        font-weight: 700;
        text-decoration: none;
    }

    /* Search Pill Input Styling */
    .stTextInput input {
        border-radius: 20px !important;
        border: 1.5px solid #F85606 !important;
        height: 38px !important;
        font-size: 13px !important;
        padding-left: 14px !important;
    }

    /* Mobile Hero Deal Card */
    .nc-m-hero {
        background: linear-gradient(125deg, #E8D5FF 0%, #FFE4D6 55%, #FFD6E8 100%);
        border-radius: 12px;
        padding: 14px 16px;
        margin: 8px 0;
        position: relative;
    }
    .nc-m-hero h3 {
        color: #1A1A1A !important;
        font-size: 19px !important;
        font-weight: 900 !important;
        margin: 0 0 2px 0 !important;
        line-height: 1.15 !important;
    }
    .nc-m-hero p {
        color: #555555 !important;
        font-size: 11.5px !important;
        margin: 0 0 8px 0 !important;
    }
    .nc-m-shoppill {
        background: #4A0E78;
        color: #FFFFFF;
        font-size: 11px;
        font-weight: 700;
        padding: 4px 14px;
        border-radius: 14px;
        display: inline-block;
    }

    /* 10-Icon App Shortcuts */
    .nc-m-shortcut {
        text-align: center;
        padding: 4px 2px;
    }
    .nc-m-sc-ico {
        font-size: 22px;
        background: #FFF4EE;
        width: 42px;
        height: 42px;
        line-height: 42px;
        border-radius: 12px;
        margin: 0 auto 3px auto;
        border: 1px solid #FFE0CE;
    }
    .nc-m-sc-lbl {
        font-size: 10px;
        color: #333333;
        font-weight: 600;
        line-height: 1.1;
    }

    /* Sale Campaign Strip */
    .nc-m-campaign {
        background: linear-gradient(90deg, #F85606 0%, #FF8C00 100%);
        color: white;
        text-align: center;
        font-weight: 800;
        font-size: 13px;
        padding: 8px;
        border-radius: 10px;
        margin: 8px 0;
    }

    /* Product Cards & Discount Tag */
    .nc-m-save-tag {
        background: #F85606;
        color: white;
        font-size: 10px;
        font-weight: 800;
        padding: 2px 6px;
        border-radius: 4px;
        display: inline-block;
        margin-bottom: 4px;
    }
    .nc-m-title {
        font-size: 12.5px;
        font-weight: 600;
        color: #212121;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .nc-m-price {
        color: #F85606;
        font-size: 15px;
        font-weight: 800;
    }
    .nc-m-old {
        color: #9E9E9E;
        font-size: 11px;
        text-decoration: line-through;
    }

    /* Fixed Bottom App Navigation Bar */
    .nc-m-bottom-nav {
        position: fixed;
        bottom: 0;
        left: 0;
        right: 0;
        background: #FFFFFF;
        border-top: 1px solid #E5E5E5;
        display: flex;
        justify-content: space-around;
        padding: 6px 0 8px 0;
        z-index: 99999;
        box-shadow: 0 -2px 10px rgba(0,0,0,0.06);
    }
    .nc-m-nav-item {
        text-align: center;
        text-decoration: none !important;
        color: #555555 !important;
        font-size: 11px;
        font-weight: 600;
        flex: 1;
    }
    .nc-m-nav-item.active {
        color: #F85606 !important;
    }
    .nc-m-nav-ico {
        font-size: 18px;
        display: block;
        margin-bottom: 1px;
    }
    </style>
    """, unsafe_allow_html=True)

    # Handle Bottom Nav URL Switch (?m_tab=home|cats|cart|account)
    m_tab = st.query_params.get("m_tab")
    if m_tab in ["home", "cats", "cart", "account"]:
        if m_tab == "account" and not st.session_state.cust_user:
            open_auth_modal("login")
        else:
            st.session_state.page = m_tab
            if m_tab == "account":
                st.session_state.account_subpage = "manage"

    # Top App Strip
    user_badge = f"👤 {st.session_state.cust_user}" if st.session_state.cust_user else "Save more on App"
    st.markdown(f"""
    <div class="nc-m-appbar">
        <div class="nc-m-applogo">
            <div class="nc-m-iconbox">🛍️</div>
            <div>
                <div style="font-weight:800; font-size:13.5px; color:#212121;">NcBazar App</div>
                <div style="font-size:11px; color:#757575;">{user_badge}</div>
            </div>
        </div>
        <a href="{SELLER_URL}" target="_blank" class="nc-m-openbtn">Sell</a>
    </div>
    """, unsafe_allow_html=True)

    # Search Pill Bar (1 Row: Search Input + Orange Search Button)
    s_c1, s_c2 = st.columns([3.4, 1.1])
    with s_c1:
        search_q = st.text_input("Search", label_visibility="collapsed", placeholder="🔍 Search in NcBazar", key="m_search_box")
    with s_c2:
        if st.button("Search", type="primary", key="m_search_btn", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()

    total_cart_qty = sum(st.session_state.cart.values())

    # --- PAGE 1: MOBILE HOME FEED (Daraz Style) ---
    if st.session_state.page == "home":
        st.markdown("""
        <div class="nc-m-hero">
            <h3>NEW SEASON<br>FRESH DEALS</h3>
            <p>Exclusive new arrival sale • Free Delivery</p>
            <span class="nc-m-shoppill">Shop Now</span>
        </div>
        """, unsafe_allow_html=True)

        # 2-Row x 5-Column Daraz App Icon Grid (10 Shortcuts)
        row1_icons = [
            ("💎", "Earn Gems", "All"),
            ("🛍️", "Buy Any 3", "Fashion"),
            ("💄", "Beauty", "Beauty & Health"),
            ("🏬", "NcMall", "Electronics"),
            ("🧥", "NcLook", "Fashion"),
        ]
        row2_icons = [
            ("🔥", "1.1 Live", "All"),
            ("🎁", "Freebie", "Gadgets"),
            ("💰", "Buy More", "Accessories"),
            ("🚚", "Free Ship", "All"),
            ("⚡", "Flash Deal", "Home & Living"),
        ]

        r1_cols = st.columns(5)
        for idx, (ico, lbl, cat_t) in enumerate(row1_icons):
            with r1_cols[idx]:
                st.markdown(f"<div class='nc-m-shortcut'><div class='nc-m-sc-ico'>{ico}</div><div class='nc-m-sc-lbl'>{lbl}</div></div>", unsafe_allow_html=True)
                if st.button(" ", key=f"m_sc1_{idx}", use_container_width=True):
                    st.session_state.selected_cat = cat_t
                    st.rerun()

        r2_cols = st.columns(5)
        for idx, (ico, lbl, cat_t) in enumerate(row2_icons):
            with r2_cols[idx]:
                st.markdown(f"<div class='nc-m-shortcut'><div class='nc-m-sc-ico'>{ico}</div><div class='nc-m-sc-lbl'>{lbl}</div></div>", unsafe_allow_html=True)
                if st.button(" ", key=f"m_sc2_{idx}", use_container_width=True):
                    st.session_state.selected_cat = cat_t
                    st.rerun()

        st.markdown('<div class="nc-m-campaign">🔥 1.1 THE #1 MEGA SALE — UP TO 70% OFF</div>', unsafe_allow_html=True)

        # Flash Sale Header
        fh1, fh2 = st.columns([2.5, 1.5])
        fh1.markdown("#### ⚡ Flash Sale")
        if fh2.button("SHOP MORE >", key="m_shop_more", use_container_width=True):
            st.session_state.selected_cat = "All"
            st.rerun()

        filtered = [
            p for p in products
            if (st.session_state.selected_cat == "All" or get_val(p, "Category") == st.session_state.selected_cat)
            and (search_q.lower() in get_val(p, "Name").lower())
        ]

        if len(filtered) == 0:
            st.info("No products found in this category.")
        else:
            # 2-Column Mobile Product Grid
            for i in range(0, len(filtered), 2):
                p_cols = st.columns(2)
                for j in range(2):
                    if i + j < len(filtered):
                        product = filtered[i + j]
                        with p_cols[j]:
                            with st.container(border=True):
                                old_p = float(get_val(product, "OldPrice", "0") or 0)
                                new_p = float(get_val(product, "Price", "0") or 0)
                                disc = int(((old_p - new_p) / old_p) * 100) if old_p > new_p else 15
                                st.markdown(f"<span class='nc-m-save-tag'>SAVE {disc}%</span>", unsafe_allow_html=True)

                                img_src = get_val(product, "Image")
                                if img_src.startswith("data:image") or img_src.startswith("http"):
                                    st.image(img_src, use_container_width=True)
                                else:
                                    st.write("🖼️ No Image")

                                st.markdown(f"<div class='nc-m-title'>{get_val(product, 'Name')}</div>", unsafe_allow_html=True)
                                st.markdown(f"<div class='nc-m-price'>{CURRENCY} {new_p:,.0f}</div>", unsafe_allow_html=True)
                                if old_p > new_p:
                                    st.markdown(f"<div class='nc-m-old'>{CURRENCY} {old_p:,.0f}</div>", unsafe_allow_html=True)

                                pid = get_val(product, "ID")
                                b1, b2 = st.columns(2)
                                if b1.button("View", key=f"mv_{pid}", use_container_width=True):
                                    st.session_state.selected_pid = pid
                                    st.session_state.page = "product_detail"
                                    st.rerun()
                                if b2.button("🛒", type="primary", key=f"mc_{pid}", use_container_width=True):
                                    if not st.session_state.cust_user:
                                        open_auth_modal("login")
                                    else:
                                        avail = int(float(get_val(product, "Stock", "0") or 0))
                                        st.session_state.cart[pid] = min(avail, st.session_state.cart.get(pid, 0) + 1)
                                        st.rerun()
    # --- PAGE 2: MOBILE CATEGORIES TAB ---
    elif st.session_state.page == "cats":
        st.markdown("### 📂 All Categories")
        cats = [
            ("🌐", "All"), ("📱", "Electronics"), ("👕", "Fashion"),
            ("🏠", "Home & Living"), ("🎧", "Gadgets"),
            ("⌚", "Accessories"), ("💄", "Beauty & Health")
        ]
        for i in range(0, len(cats), 2):
            c_row = st.columns(2)
            for j in range(2):
                if i + j < len(cats):
                    ico, c_name = cats[i + j]
                    with c_row[j]:
                        if st.button(f"{ico} {c_name}", key=f"mcat_{c_name}", use_container_width=True):
                            st.session_state.selected_cat = c_name
                            st.session_state.page = "home"
                            st.rerun()

    # --- PAGE 3: MOBILE PRODUCT DETAIL ---
    elif st.session_state.page == "product_detail" and st.session_state.selected_pid in product_map:
        prod = product_map[st.session_state.selected_pid]
        pid = get_val(prod, "ID")
        avail_stock = int(float(get_val(prod, "Stock", "0") or 0))
        old_p = float(get_val(prod, "OldPrice", "0") or 0)
        new_p = float(get_val(prod, "Price", "0") or 0)

        if st.button("← Back", key="m_pd_back"):
            st.session_state.page = "home"
            st.rerun()

        with st.container(border=True):
            img_src = get_val(prod, "Image")
            if img_src.startswith("data:image") or img_src.startswith("http"):
                st.image(img_src, use_container_width=True)
            st.markdown(f"<div class='nc-m-price' style='font-size:22px;'>{CURRENCY} {new_p:,.0f}</div>", unsafe_allow_html=True)
            if old_p > new_p:
                st.markdown(f"<div class='nc-m-old'>{CURRENCY} {old_p:,.0f}</div>", unsafe_allow_html=True)
            st.markdown(f"**{get_val(prod, 'Name')}**")
            st.caption(f"Brand: {get_val(prod, 'Seller')} | Stock: {avail_stock}")
            st.write(get_val(prod, "Desc"))

            qty_sel = st.number_input("Qty", min_value=1, max_value=max(1, avail_stock), value=1, key="m_pd_qty")
            b1, b2 = st.columns(2)
            with b1:
                if st.button("Buy Now", type="secondary", key="m_pd_buy", use_container_width=True):
                    if not st.session_state.cust_user:
                        open_auth_modal("login")
                    else:
                        st.session_state.direct_buy = {"pid": pid, "qty": int(qty_sel)}
                        st.session_state.applied_voucher = None
                        st.session_state.page = "checkout"
                        st.rerun()
            with b2:
                if st.button("Add to Cart", type="primary", key="m_pd_cart", use_container_width=True):
                    if not st.session_state.cust_user:
                        open_auth_modal("login")
                    else:
                        st.session_state.cart[pid] = min(avail_stock, st.session_state.cart.get(pid, 0) + int(qty_sel))
                        st.success("✅ Added!")
                        time.sleep(0.4)
                        st.rerun()

    # --- PAGE 4: MOBILE CART ---
    elif st.session_state.page == "cart":
        st.markdown(f"### 🛒 My Cart ({total_cart_qty})")
        if total_cart_qty == 0:
            st.info("Your cart is empty.")
            if st.button("Continue Shopping", type="primary", use_container_width=True):
                st.session_state.page = "home"
                st.rerun()
        else:
            sub = 0
            for pid, qty in list(st.session_state.cart.items()):
                if pid in product_map:
                    it = product_map[pid]
                    p_tot = float(get_val(it, "Price", "0") or 0) * qty
                    sub += p_tot
                    with st.container(border=True):
                        st.write(f"**{get_val(it, 'Name')}**")
                        c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
                        c1.markdown(f"<span class='nc-m-price'>{CURRENCY} {p_tot:,.0f}</span>", unsafe_allow_html=True)
                        if c2.button("➖", key=f"mcm_{pid}"):
                            if st.session_state.cart[pid] > 1: st.session_state.cart[pid] -= 1
                            else: del st.session_state.cart[pid]
                            st.rerun()
                        c3.write(f"**{qty}**")
                        if c4.button("➕", key=f"mcp_{pid}"):
                            st.session_state.cart[pid] += 1
                            st.rerun()
            st.markdown(f"#### Subtotal: {CURRENCY} {sub:,.0f}")
            if st.button("PROCEED TO CHECKOUT", type="primary", use_container_width=True):
                st.session_state.direct_buy = None
                st.session_state.page = "checkout"
                st.rerun()

    # --- PAGE 5: MOBILE CHECKOUT & PAYMENT ---
    elif st.session_state.page == "checkout":
        if not st.session_state.cust_user:
            open_auth_modal("login")
            st.stop()
        checkout_items = {st.session_state.direct_buy["pid"]: st.session_state.direct_buy["qty"]} if st.session_state.direct_buy else st.session_state.cart
        if not checkout_items:
            st.session_state.page = "home"
            st.rerun()

        st.markdown("### 🧾 Checkout")
        prof = get_my_profile()
        subtotal = sum(float(get_val(product_map[p], "Price", "0") or 0) * q for p, q in checkout_items.items() if p in product_map)
        shipping = 0 if subtotal >= FREE_DELIVERY_LIMIT else DELIVERY_CHARGE
        grand_total = subtotal + shipping

        with st.container(border=True):
            c_name = st.text_input("Full Name *", value=get_val(prof, "ShopName") or st.session_state.cust_name, key="m_chk_name")
            c_phone = st.text_input("Mobile Number *", value=st.session_state.cust_user if str(st.session_state.cust_user).isdigit() else "", key="m_chk_ph")
            c_city = st.text_input("City *", value="Kathmandu", key="m_chk_city")
            c_addr = st.text_input("Street Address *", value=get_val(prof, "Address") or "Kirtipur", key="m_chk_addr")

        with st.container(border=True):
            st.write(f"Items: **{CURRENCY} {subtotal:,.0f}** | Delivery: **{CURRENCY} {shipping:,.0f}**")
            st.markdown(f"#### Total: <span class='nc-m-price'>{CURRENCY} {grand_total:,.0f}</span>", unsafe_allow_html=True)
            applicable_gateways = [pm for pm in all_payments if get_val(pm, "Country").lower() == DEFAULT_PAY_COUNTRY.lower()]
            gateway_map = {f"{get_val(pm, 'MethodName')}": pm for pm in applicable_gateways}
            pay_m = st.radio("Payment Method", ["Cash on Delivery (COD)"] + list(gateway_map.keys()), key="m_pay_radio")

            if st.button("Place Order", type="primary", use_container_width=True, key="m_place_ord"):
                if not c_name.strip() or not c_phone.strip() or not c_addr.strip():
                    st.error("⚠️ Fill all address fields!")
                else:
                    cust_tag = f"{c_name} [@{st.session_state.cust_user}]"
                    time_now = datetime.now().strftime("%Y-%m-%d %H:%M")
                    items_list = [f"{get_val(product_map[p], 'Name')} (x{q})" for p, q in checkout_items.items() if p in product_map]
                    s_id = get_val(list(product_map.values())[0], "Seller", "NcBazar") if product_map else "NcBazar"
                    oid = f"NCB-{datetime.now().strftime('%H%M%S')}"
                    post_live_data({"sheet": "Orders", "action": "add", "row": [oid, cust_tag, c_phone, c_city, c_addr, ", ".join(items_list), grand_total, pay_m, "Pending", time_now, s_id]})
                    deduct_product_stocks(dict(checkout_items))
                    st.session_state.direct_buy = None
                    st.session_state.cart = {}
                    st.success("🎉 Order Placed Successfully!")
                    time.sleep(1)
                    st.session_state.page = "account"
                    st.rerun()

    # --- PAGE 6: MOBILE ACCOUNT ---
    elif st.session_state.page == "account":
        if not st.session_state.cust_user:
            open_auth_modal("login")
            st.stop()
        st.markdown(f"### 👤 {st.session_state.cust_name}")
        st.caption(f"Account: {st.session_state.cust_user}")
        if st.button("🚪 Logout", use_container_width=True, key="m_logout"):
            st.session_state.cust_user = None
            st.session_state.cust_name = None
            st.query_params.clear()
            st.session_state.page = "home"
            st.rerun()

        st.markdown("#### 📦 My Recent Orders")
        all_orders = fetch_sheet("Orders")
        my_orders = [o for o in all_orders if f"[@{st.session_state.cust_user}]" in get_val(o, "CustomerName")]
        if not my_orders:
            st.info("No orders yet.")
        else:
            for o in reversed(my_orders):
                with st.container(border=True):
                    st.write(f"**`{get_val(o, 'OrderID')}`** — **{get_val(o, 'Status')}**")
                    st.write(f"{get_val(o, 'Items')} | **{CURRENCY} {get_val(o, 'Total')}**")

    # --- FIXED BOTTOM DARAZ APP NAVIGATION BAR ---
    cur_p = st.session_state.page
    cart_badge = f" ({total_cart_qty})" if total_cart_qty > 0 else ""
    st.markdown(f"""
    <div class="nc-m-bottom-nav">
        <a href="?mobile=1&m_tab=home" target="_self" class="nc-m-nav-item {'active' if cur_p == 'home' else ''}">
            <span class="nc-m-nav-ico">🏠</span>Home
        </a>
        <a href="?mobile=1&m_tab=cats" target="_self" class="nc-m-nav-item {'active' if cur_p == 'cats' else ''}">
            <span class="nc-m-nav-ico">📂</span>Categories
        </a>
        <a href="?mobile=1&m_tab=cart" target="_self" class="nc-m-nav-item {'active' if cur_p == 'cart' else ''}">
            <span class="nc-m-nav-ico">🛒</span>Cart{cart_badge}
        </a>
        <a href="?mobile=1&m_tab=account" target="_self" class="nc-m-nav-item {'active' if cur_p == 'account' else ''}">
            <span class="nc-m-nav-ico">👤</span>Account
        </a>
    </div>
    """, unsafe_allow_html=True)
