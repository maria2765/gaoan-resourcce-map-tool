import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import requests

# --------------------------
# 🔧 基础配置（请务必修改成你的信息）
# --------------------------
AMAP_KEY = "1a337b4d7dfe02fb2d416e372989e0bd"  # 替换成你自己的高德API Key
SERVICE_AREA_CENTER = [28.420711, 115.372721]  # 替换成你的服务区域中心点坐标（比如你的校园/商圈）
SERVICE_AREA_ZOOM = 15  # 地图初始缩放级别（15级适合小区域探测）

# --------------------------
# 🎨 页面初始化
# --------------------------
st.set_page_config(page_title="现实资源探测工具", layout="wide")
st.title("📌 现实资源探测工具（无广告版）")
st.caption("基于高德地图，锁定小区域，精准探测各类资源")

# --------------------------
# 🗺️ 地图初始化（高德底图）
# --------------------------
amap_tile = f"https://webrd01.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={{x}}&y={{y}}&z={{z}}"
m = folium.Map(
    location=SERVICE_AREA_CENTER,
    zoom_start=SERVICE_AREA_ZOOM,
    tiles=amap_tile,
    attr="高德地图"
)

# --------------------------
# 📊 加载资源数据（CSV持久化）
# --------------------------
@st.cache_data
def load_resources():
    try:
        return pd.read_csv("resources.csv", encoding="utf-8")
    except FileNotFoundError:
        # 如果没有CSV文件，自动创建空模板
        df = pd.DataFrame(columns=["名称", "类型", "地址", "经度", "纬度", "价格", "备注"])
        df.to_csv("resources.csv", index=False, encoding="utf-8")
        return df

df = load_resources()

# --------------------------
# 🔍 侧边栏：资源筛选与提交
# --------------------------
st.sidebar.header("🔍 筛选资源")
category = st.sidebar.selectbox(
    "资源类型", 
    ["全部"] + list(df["类型"].unique()) if not df.empty else ["全部"]
)
keyword = st.sidebar.text_input("关键词搜索（名称/地址）")

# 筛选逻辑
if category != "全部" and not df.empty:
    df = df[df["类型"] == category]
if keyword and not df.empty:
    df = df[df["名称"].str.contains(keyword) | df["地址"].str.contains(keyword)]

# 提交新资源表单
st.sidebar.header("➕ 提交新资源")
with st.sidebar.form("submit_form"):
    name = st.text_input("资源名称")
    res_type = st.selectbox(
        "资源类型", 
        ["共享充电宝", "快递柜", "应急物资", "直饮水机", "自习室", "租房", "其他"]
    )
    address = st.text_input("详细地址")
    price = st.number_input("价格（元）", min_value=0)
    remark = st.text_area("备注（营业时间、特色等）")
    submit_btn = st.form_submit_button("提交资源")

# 提交后处理
if submit_btn:
    if name and address:
        # 用高德API解析地址为经纬度
        url = f"https://restapi.amap.com/v3/geocode/geo?address={address}&key={AMAP_KEY}"
        response = requests.get(url).json()
        if response["status"] == "1":
            lng, lat = response["geocodes"][0]["location"].split(",")
            lng = float(lng)
            lat = float(lat)
            # 写入CSV
            new_row = pd.DataFrame([{
                "名称": name, "类型": res_type, "地址": address,
                "经度": lng, "纬度": lat, "价格": price, "备注": remark
            }])
            new_row.to_csv("resources.csv", mode="a", header=False, index=False, encoding="utf-8")
            st.sidebar.success("✅ 提交成功！资源已加入地图")
            # 刷新数据
            df = load_resources()
        else:
            st.sidebar.error("❌ 地址解析失败，请检查地址是否正确")
    else:
        st.sidebar.error("❌ 请填写名称和地址")

# --------------------------
# 📍 地图标注资源点
# --------------------------
if not df.empty:
    for _, row in df.iterrows():
        folium.Marker(
            location=[row["纬度"], row["经度"]],
            popup=f"""
            <b>{row["名称"]}</b><br>
            类型：{row["类型"]}<br>
            价格：{row["价格"]}元<br>
            备注：{row["备注"]}
            """,
            icon=folium.Icon(color="blue", icon="info-sign")
        ).add_to(m)

# --------------------------
# 🖥️ 显示地图和资源列表
# --------------------------
col1, col2 = st.columns([2, 1])
with col1:
    st_folium(m, width=800, height=600)
with col2:
    st.subheader("📋 资源列表")
    if not df.empty:
        st.dataframe(df[["名称", "类型", "地址", "价格"]], hide_index=True, use_container_width=True)
    else:
        st.info("暂无资源数据，请先提交资源或导入CSV")
