import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from babel.numbers import format_currency

sns.set(style='dark')

# 1. Helper functions
def create_daily_orders_df(df):
    daily_orders_df = df.resample(rule='D', on='order_purchase_timestamp').agg({
        "order_id": "nunique",
        "payment_value": "sum"
    })
    daily_orders_df = daily_orders_df.reset_index()
    daily_orders_df.rename(columns={"order_id": "order_count", "payment_value": "revenue"}, inplace=True)
    return daily_orders_df

def create_bystate_df(df):
    bystate_df = df.groupby(by="customer_state").customer_id.nunique().reset_index()
    bystate_df.rename(columns={"customer_id": "customer_count"}, inplace=True)
    return bystate_df

def create_rfm_df(df):
    rfm_df = df.groupby(by="customer_unique_id", as_index=False).agg({
        "order_purchase_timestamp": "max",
        "order_id": "nunique",
        "payment_value": "sum"
    })
    rfm_df.columns = ["customer_id", "max_order_timestamp", "frequency", "monetary"]
    rfm_df["max_order_timestamp"] = rfm_df["max_order_timestamp"].dt.date
    recent_date = df["order_purchase_timestamp"].dt.date.max()
    rfm_df["recency"] = rfm_df["max_order_timestamp"].apply(lambda x: (recent_date - x).days)
    rfm_df.drop("max_order_timestamp", axis=1, inplace=True)
    return rfm_df

import os

# Dapatkan direktori tempat file script ini berada
script_dir = os.path.dirname(os.path.abspath(__file__))

# --- LOAD DATA ---
all_df = pd.read_csv(os.path.join(script_dir, "main_data.csv"))
all_df["order_purchase_timestamp"] = pd.to_datetime(all_df["order_purchase_timestamp"])

# --- SIDEBAR FILTER ---
min_date = all_df["order_purchase_timestamp"].min()
max_date = all_df["order_purchase_timestamp"].max()

with st.sidebar:
    st.image("https://github.com/dicodingacademy/assets/raw/main/logo.png")
    st.markdown("### 🎛️ Filter Interaktif")
    
    # Filter 1: Tanggal
    start_date, end_date = st.date_input(
        label='📅 Rentang Waktu', min_value=min_date, max_value=max_date,
        value=[min_date, max_date]
    )
    
    # Filter 2: Customer Segment (jika ada)
    if 'customer_segment' in all_df.columns:
        selected_segments = st.multiselect(
            label='🎯 Pilih Segmentasi Pelanggan',
            options=all_df['customer_segment'].unique().tolist(),
            default=all_df['customer_segment'].unique().tolist()
        )
    else:
        selected_segments = None
    
    # Filter 3: State (Top 5) - hitung dari all_df sebelum filter
    top_states = all_df.groupby('customer_state')['customer_unique_id'].nunique().sort_values(ascending=False).head(5).index.tolist()
    selected_state = st.selectbox(
        label='🌍 Pilih Negara Bagian',
        options=['All'] + top_states
    )

main_df = all_df[(all_df["order_purchase_timestamp"] >= str(start_date)) & 
                (all_df["order_purchase_timestamp"] <= str(end_date))]

# Terapkan filter segment (jika dipilih)
if selected_segments is not None and 'customer_segment' in main_df.columns:
    main_df = main_df[main_df['customer_segment'].isin(selected_segments)]

# Terapkan filter state (jika bukan "All")
if selected_state != 'All':
    main_df = main_df[main_df['customer_state'] == selected_state]

# Persiapan Dataframe
daily_orders_df = create_daily_orders_df(main_df)
bystate_df = create_bystate_df(main_df)
rfm_df = create_rfm_df(main_df)

# --- HEADER ---
st.title("📊 E-Commerce Sales Dashboard")
st.markdown("**Analisis Performa Penjualan & Perilaku Pelanggan**")
st.markdown("---")

# --- DAILY ORDERS ---
st.subheader('📈 Daily Orders')
col1, col2 = st.columns(2)
with col1:
    st.metric("Total orders", value=daily_orders_df.order_count.sum())
with col2:
    total_revenue = format_currency(daily_orders_df.revenue.sum(), "BRL", locale='pt_BR') 
    st.metric("Total Revenue", value=total_revenue)

fig, ax = plt.subplots(figsize=(16, 8))
ax.plot(daily_orders_df["order_purchase_timestamp"], daily_orders_df["order_count"], marker='o', linewidth=2, color="#90CAF9")
st.pyplot(fig)

# Insight dinamis berdasarkan data
avg_daily = daily_orders_df['order_count'].mean()
max_orders = daily_orders_df['order_count'].max()
max_date = daily_orders_df.loc[daily_orders_df['order_count'].idxmax(), 'order_purchase_timestamp'].strftime('%Y-%m-%d')
st.info(f"💡 **Insight:** Rata-rata pesanan harian: **{avg_daily:.0f} order**. Pesanan tertinggi: **{max_orders} order** pada tanggal **{max_date}**. Tren menunjukkan fluktuasi yang perlu strategi promosi khusus pada periode puncak.")

# --- CUSTOMER SEGMENTATION (PENTING: Menjawab Revisi Reviewer) ---
st.subheader("👥 Customer Segmentation Analysis")

# Hitung statistik segmen (karena sudah ada kolom 'customer_segment' di main_data.csv)
# Jika kamu belum merge di Colab, pastikan kolom ini ada di CSV-mu
if 'customer_segment' in main_df.columns:
    col1, col2 = st.columns(2)
    
    segment_stats = main_df.groupby("customer_segment").agg({
        "customer_unique_id": "nunique",
        "payment_value": "sum"
    }).reset_index()

    with col1:
        fig, ax = plt.subplots(figsize=(12, 8))
        sns.barplot(x="customer_unique_id", y="customer_segment", 
                    data=segment_stats.sort_values(by="customer_unique_id", ascending=False), 
                    palette="viridis", ax=ax)
        ax.set_title("Number of Customer by Segment", fontsize=20)
        ax.set_xlabel(None)
        ax.set_ylabel(None)
        st.pyplot(fig)

    with col2:
        fig, ax = plt.subplots(figsize=(12, 8))
        sns.barplot(x="payment_value", y="customer_segment", 
                    data=segment_stats.sort_values(by="payment_value", ascending=False), 
                    palette="magma", ax=ax)
        ax.set_title("Total Revenue by Segment", fontsize=20)
        ax.set_xlabel(None)
        ax.set_ylabel(None)
        st.pyplot(fig)
    
    st.info(f"💡 **Insight:** Segmentasi pelanggan berdasarkan perilaku beli. Segment **'{segment_stats.loc[segment_stats['payment_value'].idxmax(), 'customer_segment']}'** menyumbang revenue tertinggi sebesar **R$ {segment_stats['payment_value'].max():,.0f}**. Segment dengan customer paling banyak: **{segment_stats.loc[segment_stats['customer_unique_id'].idxmax(), 'customer_segment']}** ({segment_stats['customer_unique_id'].max():,} customer).")
else:
    st.warning("Kolom 'customer_segment' tidak ditemukan. Pastikan sudah melakukan merge di Colab!")

# --- CUSTOMER DEMOGRAPHICS ---
st.subheader("🌍 Customer Demographics")
fig, ax = plt.subplots(figsize=(20, 10))
sns.barplot(x="customer_count", y="customer_state",
            data=bystate_df.sort_values(by="customer_count", ascending=False).head(10),
            palette="Blues_d", ax=ax)
ax.set_title("Top 10 States by Customer Count", fontsize=30)
st.pyplot(fig)

# Insight dinamis
top_state = bystate_df.sort_values('customer_count', ascending=False).iloc[0]
total_customers = bystate_df['customer_count'].sum()
pct_top = (top_state['customer_count'] / total_customers) * 100
st.info(f"💡 **Insight:** Pelanggan tertinggi dari **{top_state['customer_state']}** ({top_state['customer_count']:,} customer atau **{pct_top:.1f}%** dari total). Region ini merupakan prioritas untuk strategi pemasaran.")

# --- BEST CUSTOMER BASED ON RFM ---
st.subheader("⭐ Best Customer Based on RFM Parameters")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Avg Recency (days)", value=round(rfm_df.recency.mean(), 1))
with col2:
    st.metric("Avg Frequency", value=round(rfm_df.frequency.mean(), 2))
with col3:
    st.metric("Avg Monetary", value=format_currency(rfm_df.monetary.mean(), "BRL", locale='pt_BR'))

fig, ax = plt.subplots(nrows=1, ncols=3, figsize=(35, 15))
sns.barplot(y="recency", x="customer_id", data=rfm_df.sort_values(by="recency", ascending=True).head(5), palette=["#90CAF9"], ax=ax[0])
ax[0].set_title("By Recency (days)", fontsize=50)
sns.barplot(y="frequency", x="customer_id", data=rfm_df.sort_values(by="frequency", ascending=False).head(5), palette=["#90CAF9"], ax=ax[1])
ax[1].set_title("By Frequency", fontsize=50)
sns.barplot(y="monetary", x="customer_id", data=rfm_df.sort_values(by="monetary", ascending=False).head(5), palette=["#90CAF9"], ax=ax[2])
ax[2].set_title("By Monetary", fontsize=50)
st.pyplot(fig)

st.info(f"💡 **Insight:** RFM Analysis - Rata-rata Recency: **{rfm_df['recency'].mean():.0f} hari**, Frequency: **{rfm_df['frequency'].mean():.1f}x**, Monetary: **R$ {rfm_df['monetary'].mean():,.0f}**. Customer terbaik (paling sering & terbesar nilainya) perlu diberikan prioritas untuk program loyalitas.")

st.caption('Copyright © Tasya Anggraeni 2026')