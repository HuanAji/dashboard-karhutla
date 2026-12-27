import os
import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------------
# Konfigurasi Halaman
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Dashboard Karhutla Indonesia (NASA FIRMS 2012–2026)",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Pemetaan Wilayah & Bulan
# ---------------------------------------------------------------------------
NAMA_BULAN = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
    7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des",
}

PULAU_MAP = {
    "Aceh": "Sumatra", "North Sumatra": "Sumatra", "West Sumatra": "Sumatra",
    "Riau": "Sumatra", "Riau Islands": "Sumatra", "Jambi": "Sumatra",
    "South Sumatra": "Sumatra", "Bengkulu": "Sumatra", "Lampung": "Sumatra",
    "Bangka-Belitung Islands": "Sumatra",
    "Jakarta Special Capital Region": "Jawa", "Banten": "Jawa", "West Java": "Jawa",
    "Central Java": "Jawa", "Special Region of Yogyakarta": "Jawa", "East Java": "Jawa",
    "West Kalimantan": "Kalimantan", "Central Kalimantan": "Kalimantan",
    "South Kalimantan": "Kalimantan", "East Kalimantan": "Kalimantan",
    "North Kalimantan": "Kalimantan",
    "North Sulawesi": "Sulawesi", "Gorontalo": "Sulawesi", "Central Sulawesi": "Sulawesi",
    "West Sulawesi": "Sulawesi", "South Sulawesi": "Sulawesi", "Southeast Sulawesi": "Sulawesi",
    "Bali": "Bali & Nusa Tenggara", "West Nusa Tenggara": "Bali & Nusa Tenggara",
    "East Nusa Tenggara": "Bali & Nusa Tenggara",
    "Maluku": "Maluku", "North Maluku": "Maluku",
    "Papua": "Papua", "West Papua": "Papua",
}


def prepare_monthly_df(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Membersihkan & menambahkan kolom turunan agar dashboard bisa menerima CSV bersih atau mentah."""
    df = raw_df.drop_duplicates().copy()
    df["month"] = pd.to_datetime(df["month"])
    if "year" not in df.columns:
        df["year"] = df["month"].dt.year
    if "month_num" not in df.columns:
        df["month_num"] = df["month"].dt.month
    if "month_name" not in df.columns:
        df["month_name"] = df["month_num"].map(NAMA_BULAN)
    if "pulau" not in df.columns:
        df["pulau"] = df["province"].map(PULAU_MAP).fillna("Lainnya")
    if "high_conf_pct" not in df.columns:
        df["high_conf_pct"] = (df["high_confidence"] / df["hotspots"] * 100).round(2)
    if "frp_per_hotspot" not in df.columns:
        df["frp_per_hotspot"] = (df["frp_sum"] / df["hotspots"]).round(2)
    if "season" not in df.columns:
        df["season"] = np.where(
            df["month_num"].isin([4, 5, 6, 7, 8, 9, 10]),
            "Musim Kemarau (Apr–Okt)",
            "Musim Hujan (Nov–Mar)",
        )
    return df


@st.cache_data
def load_local_data():
    """Otomatis memuat monthly_province_clean.csv jika ada, atau monthly_province.csv."""
    for candidate in [
        "monthly_province_clean.csv",
        os.path.join("output_uas_karhutla", "monthly_province_clean.csv"),
        "monthly_province.csv",
    ]:
        if os.path.exists(candidate):
            return prepare_monthly_df(pd.read_csv(candidate)), candidate
    return None, None


# ---------------------------------------------------------------------------
# Sidebar — Sumber Data & Filter Interaktif
# ---------------------------------------------------------------------------
st.sidebar.header("Filter Dashboard")

df, loaded_source = load_local_data()
if df is None:
    st.sidebar.warning("File CSV lokal tidak ditemukan. Silakan unggah secara manual.")
    uploaded_file = st.sidebar.file_uploader(
        "Unggah monthly_province_clean.csv / monthly_province.csv", type=["csv"]
    )
    if uploaded_file is None:
        st.title("Dashboard Sebaran Titik Panas (Karhutla) Indonesia")
        st.info(
            "Letakkan `monthly_province_clean.csv` atau `monthly_province.csv` di folder yang sama "
            "dengan `app.py`, atau unggah file CSV melalui sidebar di sebelah kiri."
        )
        st.stop()
    df = prepare_monthly_df(pd.read_csv(uploaded_file))
    loaded_source = uploaded_file.name
else:
    st.sidebar.caption(f"Sumber file: `{loaded_source}`")

min_year, max_year = int(df["year"].min()), int(df["year"].max())
selected_years = st.sidebar.slider(
    "Rentang Tahun",
    min_value=min_year,
    max_value=max_year,
    value=(min_year, max_year),
)

all_pulau = sorted(df["pulau"].unique().tolist())
selected_pulau = st.sidebar.multiselect(
    "Kawasan Pulau",
    options=all_pulau,
    default=all_pulau,
)

available_provinces = sorted(
    df[df["pulau"].isin(selected_pulau)]["province"].unique().tolist()
)
selected_provinces = st.sidebar.multiselect(
    "Provinsi (kosongkan = semua)",
    options=available_provinces,
    default=[],
)

season_option = st.sidebar.selectbox(
    "Filter Musim",
    options=["Semua Musim", "Musim Kemarau (Apr–Okt)", "Musim Hujan (Nov–Mar)"],
)

# Terapkan filter
fdf = df[
    (df["year"] >= selected_years[0])
    & (df["year"] <= selected_years[1])
    & (df["pulau"].isin(selected_pulau))
].copy()

if selected_provinces:
    fdf = fdf[fdf["province"].isin(selected_provinces)]
if season_option != "Semua Musim":
    fdf = fdf[fdf["season"] == season_option]

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("🔥 Dashboard Visualisasi Interaktif Karhutla Indonesia (2012–2026)")
st.markdown(
    "Pemantauan titik panas (*hotspots*) berbasis data satelit **NASA FIRMS — VIIRS 375 m (Suomi NPP)**, "
    "lisensi CC BY 4.0. *Catatan: data Januari 2012 & November 2026 bersifat parsial (Suomi NPP berakhir 2 Nov 2026).*"
)

if fdf.empty:
    st.warning("Tidak ada data yang sesuai dengan kombinasi filter saat ini. Silakan ubah filter di sidebar.")
    st.stop()

# ---------------------------------------------------------------------------
# Kartu KPI Utama
# ---------------------------------------------------------------------------
total_hotspots = int(fdf["hotspots"].sum())
total_high_conf = int(fdf["high_confidence"].sum())
total_frp = float(fdf["frp_sum"].sum())
pct_high_conf = (total_high_conf / total_hotspots * 100) if total_hotspots else 0.0

prov_totals = fdf.groupby("province", as_index=False)["hotspots"].sum().sort_values("hotspots", ascending=False)
top_prov_name = prov_totals.iloc[0]["province"]
top_prov_val = int(prov_totals.iloc[0]["hotspots"])

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Titik Panas", f"{total_hotspots:,}")
k2.metric("Provinsi Tertinggi", top_prov_name, f"{top_prov_val:,} hotspot")
k3.metric("Total Intensitas FRP", f"{total_frp:,.0f} MW")
k4.metric("High-Confidence", f"{pct_high_conf:.2f}%", f"{total_high_conf:,} deteksi")

st.markdown("")

# ---------------------------------------------------------------------------
# Baris Grafik 1: Line Chart (Tren) & Bar Chart (Top 10 Provinsi)
# ---------------------------------------------------------------------------
col_left, col_right = st.columns((1.25, 1))

with col_left:
    trend_mode = st.radio(
        "Tampilan Tren:",
        ["Bulanan", "Tahunan"],
        horizontal=True,
        label_visibility="collapsed",
    )
    if trend_mode == "Bulanan":
        monthly_agg = fdf.groupby("month", as_index=False)["hotspots"].sum()
        fig_line = px.line(
            monthly_agg,
            x="month",
            y="hotspots",
            title=f"Tren Bulanan Titik Panas ({selected_years[0]}–{selected_years[1]})",
            labels={"month": "Periode Bulan", "hotspots": "Jumlah Titik Panas"},
            color_discrete_sequence=["#d35400"],
        )
        fig_line.update_layout(height=400, hovermode="x unified", margin=dict(t=50, b=20))
    else:
        yearly_agg = fdf.groupby("year", as_index=False)["hotspots"].sum()
        fig_line = px.line(
            yearly_agg,
            x="year",
            y="hotspots",
            markers=True,
            title=f"Tren Tahunan Titik Panas ({selected_years[0]}–{selected_years[1]})",
            labels={"year": "Tahun", "hotspots": "Jumlah Titik Panas"},
            color_discrete_sequence=["#c0392b"],
        )
        fig_line.update_layout(height=400, hovermode="x unified", margin=dict(t=50, b=20))
    st.plotly_chart(fig_line, use_container_width=True)

with col_right:
    top10 = prov_totals.head(10).sort_values("hotspots", ascending=True)
    fig_bar = px.bar(
        top10,
        x="hotspots",
        y="province",
        orientation="h",
        color="hotspots",
        color_continuous_scale="OrRd",
        text="hotspots",
        title="Top 10 Provinsi Paling Rawan Karhutla",
        labels={"hotspots": "Total Titik Panas", "province": "Provinsi"},
    )
    fig_bar.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
    fig_bar.update_layout(height=435, coloraxis_showscale=False, margin=dict(t=50, b=20, r=60))
    st.plotly_chart(fig_bar, use_container_width=True)

# ---------------------------------------------------------------------------
# Baris Grafik 2: Heatmap Musiman & Scatter Plot (Hotspot vs FRP)
# ---------------------------------------------------------------------------
col_l2, col_r2 = st.columns((1.1, 1))

with col_l2:
    hm_mode = st.radio(
        "Mode Heatmap:",
        ["Tahun × Bulan", "Top 10 Provinsi × Bulan"],
        horizontal=True,
        label_visibility="collapsed",
    )
    if hm_mode == "Tahun × Bulan":
        pivot_hm = fdf.pivot_table(
            index="year", columns="month_num", values="hotspots", aggfunc="sum", fill_value=0
        )
        pivot_hm.columns = [NAMA_BULAN[m] for m in pivot_hm.columns]
        hm_title = "Heatmap Pola Musiman (Tahun × Bulan)"
        hm_ylabel = "Tahun"
    else:
        top10_names = prov_totals.head(10)["province"].tolist()
        pivot_hm = (
            fdf[fdf["province"].isin(top10_names)]
            .pivot_table(index="province", columns="month_num", values="hotspots", aggfunc="sum", fill_value=0)
            .loc[top10_names]
        )
        pivot_hm.columns = [NAMA_BULAN[m] for m in pivot_hm.columns]
        hm_title = "Heatmap Top 10 Provinsi × Bulan"
        hm_ylabel = "Provinsi"

    fig_hm = px.imshow(
        pivot_hm,
        color_continuous_scale="YlOrRd",
        aspect="auto",
        title=hm_title,
        labels={"x": "Bulan", "y": hm_ylabel, "color": "Hotspot"},
    )
    fig_hm.update_layout(height=420, margin=dict(t=50, b=20))
    st.plotly_chart(fig_hm, use_container_width=True)

with col_r2:
    st.write("")
    st.write("")
    fig_scatter = px.scatter(
        fdf,
        x="hotspots",
        y="frp_sum",
        color="pulau",
        size="high_confidence",
        size_max=28,
        hover_data=["province", "month_name", "year", "high_confidence", "frp_per_hotspot"],
        title="Hubungan Jumlah Hotspot vs. Total FRP (MW)",
        labels={"hotspots": "Jumlah Titik Panas", "frp_sum": "Total FRP (MW)", "pulau": "Kawasan Pulau"},
    )
    fig_scatter.update_layout(height=420, margin=dict(t=50, b=20))
    st.plotly_chart(fig_scatter, use_container_width=True)

# ---------------------------------------------------------------------------
# Insight Utama Otomatis (Berdasarkan Filter Aktif)
# ---------------------------------------------------------------------------
st.subheader("Insight Utama (Dinamis Sesuai Filter)")

peak_year_row = fdf.groupby("year", as_index=False)["hotspots"].sum().sort_values("hotspots", ascending=False).iloc[0]
peak_month_row = fdf.groupby("month_num", as_index=False)["hotspots"].sum().sort_values("hotspots", ascending=False).iloc[0]
top3_share = prov_totals.head(3)["hotspots"].sum() / total_hotspots * 100 if total_hotspots else 0.0
avg_frp_per_hs = total_frp / total_hotspots if total_hotspots else 0.0

ins1, ins2, ins3 = st.columns(3)
with ins1:
    st.info(
        f"**Konsentrasi Wilayah:** 3 provinsi teratas menyumbang **{top3_share:.1f}%** "
        f"dari total titik panas terfilter. Peringkat #1 adalah **{top_prov_name}** "
        f"(**{top_prov_val:,}** hotspot)."
    )
with ins2:
    st.warning(
        f"**Puncak Waktu:** Tahun tertinggi pada rentang terpilih adalah **{int(peak_year_row['year'])}** "
        f"(**{int(peak_year_row['hotspots']):,}** hotspot), dengan puncak musiman di bulan "
        f"**{NAMA_BULAN[int(peak_month_row['month_num'])]}** (**{int(peak_month_row['hotspots']):,}** hotspot)."
    )
with ins3:
    st.success(
        f"**Intensitas Panas:** Rata-rata FRP per titik panas adalah **{avg_frp_per_hs:.2f} MW**. "
        f"Titik dengan hotspot tinggi namun FRP/hotspot rendah perlu dipantau khusus sebagai indikasi "
        f"kebakaran gambut (*smouldering*)."
    )

# ---------------------------------------------------------------------------
# Visualisasi Tambahan: Donut Chart Proporsi per Pulau & Tabel Data
# ---------------------------------------------------------------------------
with st.expander("Lihat Donut Chart Proporsi per Kawasan Pulau"):
    pulau_agg = fdf.groupby("pulau", as_index=False)["hotspots"].sum().sort_values("hotspots", ascending=False)
    fig_pie = px.pie(
        pulau_agg,
        values="hotspots",
        names="pulau",
        hole=0.45,
        title="Proporsi Titik Panas Berdasarkan Kawasan Pulau",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig_pie.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig_pie, use_container_width=True)

with st.expander("Lihat & Unduh Data Hasil Filter"):
    st.dataframe(fdf.sort_values(["month", "hotspots"], ascending=[False, False]), use_container_width=True)
    csv_bytes = fdf.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Unduh Data Terfilter (CSV)",
        data=csv_bytes,
        file_name="karhutla_indonesia_filtered.csv",
        mime="text/csv",
    )

st.caption(
    "Catatan keterbatasan: Dataset mencakup 34 provinsi (batas geoBoundaries pra-pemekaran Papua). "
    "1 titik panas ≠ 1 kejadian kebakaran tunggal, dan kebakaran di bawah awan/asap tebal dapat tidak terdeteksi."
)