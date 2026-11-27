import io
import threading
import pandas as pd
import streamlit as st

st.set_page_config(page_title="班級飲料團購統計 App", page_icon="🧋", layout="wide")


@st.cache_resource
def get_shared_store():
    return {
        "lock": threading.Lock(),
        "orders": [],
    }


store = get_shared_store()

# 預設飲料菜單與價格（可依班級需求自行調整）
MENU = {
    "珍珠奶茶": 55,
    "四季春青茶": 35,
    "烏龍綠茶": 35,
    "熟成紅茶": 35,
    "紅茶拿鐵": 60,
    "百香雙響炮": 60,
    "自訂飲料": 0,
}

SWEETNESS_OPTIONS = ["正常甜", "少糖", "半糖", "微糖", "無糖"]
ICE_OPTIONS = ["正常冰", "少冰", "微冰", "去冰", "常溫", "溫"]

st.title("🧋 班級飲料團購統計 App")
st.caption("登記團購訂單並即時統計總杯數與總金額")

col_form, col_stats = st.columns([1, 1.4], gap="large")

with col_form:
    st.subheader("📝 登記訂單")
    with st.form("order_form", clear_on_submit=True):
        name = st.text_input("姓名 *", placeholder="例如：王小明")

        drink_choice = st.selectbox("飲料品項 *", list(MENU.keys()))
        custom_drink = ""
        if drink_choice == "自訂飲料":
            custom_drink = st.text_input("請輸入飲料名稱 *", placeholder="例如：芋頭鮮奶")

        c1, c2 = st.columns(2)
        with c1:
            sweetness = st.selectbox("甜度", SWEETNESS_OPTIONS, index=1)
        with c2:
            ice = st.selectbox("冰塊", ICE_OPTIONS, index=1)

        c3, c4 = st.columns(2)
        with c3:
            default_price = MENU[drink_choice] if drink_choice != "自訂飲料" else 50
            price = st.number_input("單價（元）*", min_value=0, max_value=500, value=default_price, step=5)
        with c4:
            qty = st.number_input("杯數 *", min_value=1, max_value=50, value=1, step=1)

        note = st.text_input("備註（選填）", placeholder="例如：加珍珠 +10 元")

        submitted = st.form_submit_button("➕ 加入訂單", use_container_width=True)

        if submitted:
            final_drink = custom_drink.strip() if drink_choice == "自訂飲料" else drink_choice
            if not name.strip():
                st.error("請輸入姓名！")
            elif not final_drink:
                st.error("請輸入飲料名稱！")
            else:
                subtotal = int(price) * int(qty)
                with store["lock"]:
                    store["orders"].append(
                        {
                            "姓名": name.strip(),
                            "飲料": final_drink,
                            "甜度": sweetness,
                            "冰塊": ice,
                            "單價": int(price),
                            "杯數": int(qty),
                            "小計": subtotal,
                            "備註": note.strip(),
                        }
                    )
                st.success(f"已登記：{name.strip()} — {final_drink} x{qty}（${subtotal}）")

with store["lock"]:
    current_orders = list(store["orders"])

with col_stats:
    st.subheader("📊 團購統計總覽")

    if not current_orders:
        st.info("目前尚未有訂單，請在左側表單新增第一筆飲料訂單。")
    else:
        df = pd.DataFrame(current_orders)

        total_cups = int(df["杯數"].sum())
        total_amount = int(df["小計"].sum())
        total_people = df["姓名"].nunique()

        m1, m2, m3 = st.columns(3)
        m1.metric("總杯數", f"{total_cups} 杯")
        m2.metric("總金額", f"${total_amount:,} 元")
        m3.metric("訂購人數", f"{total_people} 人")

        st.markdown("#### 🥤 各品項杯數統計")
        drink_summary = (
            df.groupby("飲料", as_index=False)
            .agg(總杯數=("杯數", "sum"), 總金額=("小計", "sum"))
            .sort_values(by="總杯數", ascending=False)
        )
        st.dataframe(drink_summary, use_container_width=True, hide_index=True)

        st.markdown("#### 👤 每人應付金額")
        person_summary = (
            df.groupby("姓名", as_index=False)
            .agg(杯數=("杯數", "sum"), 應付金額=("小計", "sum"))
        )
        st.dataframe(person_summary, use_container_width=True, hide_index=True)

st.divider()
st.subheader("📋 所有訂單明細")

if current_orders:
    df = pd.DataFrame(current_orders)
    st.dataframe(df, use_container_width=True)

    # 下載 CSV
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False, encoding="utf-8-sig")
    st.download_button(
        label="⬇️ 下載訂單明細 (CSV)",
        data=csv_buffer.getvalue(),
        file_name="飲料團購明細.csv",
        mime="text/csv",
    )

    # 刪除單筆或清空全部
    col_del1, col_del2 = st.columns([2, 1])
    with col_del1:
        del_index = st.selectbox(
            "選擇要刪除的訂單編號（從 0 開始）",
            options=list(range(len(current_orders))),
            format_func=lambda i: f"#{i} - {current_orders[i]['姓名']}：{current_orders[i]['飲料']} x{current_orders[i]['杯數']}",
        )
        if st.button("🗑️ 刪除選定訂單"):
            with store["lock"]:
                if 0 <= del_index < len(store["orders"]):
                    store["orders"].pop(del_index)
            st.rerun()

    with col_del2:
        if st.button("⚠️ 清空所有訂單"):
            with store["lock"]:
                store["orders"].clear()
            st.rerun()
else:
    st.write("尚無訂單明細。")







