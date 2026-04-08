#!/usr/bin/env python3
"""
Black Coat Limousine - Daily Performance Report Generator
Streamlit Web App
"""

import streamlit as st
import pandas as pd
import re
import io
from datetime import datetime

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BCL Report Generator",
    page_icon="🚗",
    layout="centered"
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

h1, h2, h3 {
    font-family: 'Syne', sans-serif !important;
}

.stApp {
    background: #0a0a0a;
    color: #f0ede8;
}

section[data-testid="stSidebar"] {
    background: #111 !important;
}

.block-container {
    padding-top: 2rem;
    max-width: 780px;
}

/* Header */
.bcl-header {
    border-left: 4px solid #c9a84c;
    padding-left: 1.2rem;
    margin-bottom: 2.5rem;
}
.bcl-header h1 {
    font-size: 2rem;
    font-weight: 800;
    color: #f0ede8;
    margin: 0 0 0.2rem 0;
    letter-spacing: -0.03em;
}
.bcl-header p {
    color: #888;
    font-size: 0.9rem;
    margin: 0;
    font-weight: 300;
}

/* Upload cards */
.upload-label {
    font-family: 'Syne', sans-serif;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #c9a84c;
    margin-bottom: 0.3rem;
}

/* Section divider */
.section-title {
    font-family: 'Syne', sans-serif;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #555;
    margin: 2rem 0 1rem 0;
    border-bottom: 1px solid #1e1e1e;
    padding-bottom: 0.5rem;
}

/* Stats row */
.stats-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 1px;
    background: #1e1e1e;
    border: 1px solid #1e1e1e;
    border-radius: 8px;
    overflow: hidden;
    margin: 1.5rem 0;
}
.stat-cell {
    background: #111;
    padding: 1.2rem 1rem;
    text-align: center;
}
.stat-value {
    font-family: 'Syne', sans-serif;
    font-size: 1.6rem;
    font-weight: 800;
    color: #c9a84c;
    line-height: 1;
}
.stat-label {
    font-size: 0.72rem;
    color: #666;
    margin-top: 0.3rem;
    letter-spacing: 0.05em;
}

/* Download button override */
.stDownloadButton > button {
    background: #c9a84c !important;
    color: #0a0a0a !important;
    border: none !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    font-size: 0.8rem !important;
    padding: 0.7rem 2rem !important;
    border-radius: 4px !important;
    width: 100% !important;
}
.stDownloadButton > button:hover {
    background: #e0bc60 !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: #111 !important;
    border: 1px solid #222 !important;
    border-radius: 6px !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: #c9a84c !important;
}

/* Success / info boxes */
.stSuccess, .stInfo, .stWarning, .stError {
    border-radius: 4px !important;
}

/* Button */
.stButton > button {
    background: transparent !important;
    color: #c9a84c !important;
    border: 1px solid #c9a84c !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 600 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    font-size: 0.78rem !important;
    width: 100% !important;
    padding: 0.65rem !important;
    border-radius: 4px !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    background: #c9a84c !important;
    color: #0a0a0a !important;
}
</style>
""", unsafe_allow_html=True)


# ── Helper functions (same logic as CLI version) ───────────────────────────────

def normalize_email(email):
    if pd.isna(email):
        return ""
    return str(email).lower().strip()

def parse_hours_online(hours_str):
    if pd.isna(hours_str):
        return 0
    hours_str = str(hours_str).strip()
    total_hours = 0
    hour_match = re.search(r'(\d+)\s*h\.', hours_str)
    min_match = re.search(r'(\d+)\s*m\.', hours_str)
    if hour_match:
        total_hours += int(hour_match.group(1))
    if min_match:
        total_hours += int(min_match.group(1)) / 60
    return round(total_hours, 2)

def process_uber_data(uber_df):
    uber_map = {}
    for _, row in uber_df.iterrows():
        email = normalize_email(row.get('Driver Email', ''))
        if email:
            hours_online = float(row.get('Hours Online', 0) or 0)
            uber_map[email] = {
                'actual_ah': round(hours_online, 2),   # Actual AH = Hours Online
                'platform_ah': round(hours_online, 2),  # Platform AH = Hours Online
                'acceptance_rate': f"{float(row.get('Confirmation Rate', 0) or 0) * 100:.0f}%",
                'trips': int(row.get('Trips Taken', 0) or 0),
                'earnings': float(row.get('Total Earnings', 0) or 0),
                'cash': float(row.get('Cash Collected', 0) or 0)
            }
    return uber_map

def process_bolt_data(bolt_perf_df, bolt_earnings_df):
    bolt_map = {}
    earnings_map = {}
    for _, row in bolt_earnings_df.iterrows():
        driver_id = row.get('Driver identifier', '')
        individual_id = row.get('Individual identifier', '')
        email = normalize_email(row.get('Email', ''))
        data = {
            'gross_earnings': float(row.get('Gross earnings (total)|AED', 0) or 0),
            'cash': float(row.get('Collected cash|AED', 0) or 0)
        }
        if driver_id:
            earnings_map[driver_id] = data
        if individual_id:
            earnings_map[individual_id] = data
        if email:
            earnings_map[email] = data

    for _, row in bolt_perf_df.iterrows():
        driver_id = row.get('Driver identifier', '')
        individual_id = row.get('Individual identifier', '')
        email = normalize_email(row.get('Email', ''))
        online_min = float(row.get('Online time (min)', 0) or 0)
        platform_ah = online_min / 60
        finished_rides = int(row.get('Finished rides', 0) or 0)
        actual_ah = (finished_rides * 36) / 60
        earnings_data = earnings_map.get(driver_id, earnings_map.get(individual_id, earnings_map.get(email, {})))
        data = {
            'actual_ah': round(actual_ah, 2),
            'platform_ah': round(platform_ah, 2),
            'acceptance_rate': f"{row.get('Effective acceptance rate|%', '0')}%",
            'trips': finished_rides,
            'earnings': earnings_data.get('gross_earnings', 0),
            'cash': earnings_data.get('cash', 0)
        }
        if driver_id:
            bolt_map[driver_id] = data
        if individual_id:
            bolt_map[individual_id] = data
        if email:
            bolt_map[email] = data
    return bolt_map

def process_yango_data(yango_df):
    yango_map = {}
    for _, row in yango_df.iterrows():
        driver_id = str(row.get('Driver ID', '')).strip()
        driver_name = str(row.get('Driver full name', '')).strip()
        if not driver_id:
            continue
        completed_orders = int(row.get('Completed orders', 0) or 0)
        platform_ah = parse_hours_online(row.get('Hours online', ''))
        actual_ah = (completed_orders * 36) / 60
        cash = float(row.get('Cash', 0) or 0)
        cashless = float(row.get('Cashless', 0) or 0)
        accepted_orders = int(row.get('Accepted orders', 0) or 0)
        declined_by_driver = int(row.get('Orders declined by driver', 0) or 0)
        total_orders = accepted_orders + declined_by_driver
        acceptance_rate = f"{(accepted_orders / total_orders) * 100:.0f}%" if total_orders > 0 else "0%"
        data = {
            'actual_ah': round(actual_ah, 2),
            'platform_ah': platform_ah,
            'acceptance_rate': acceptance_rate,
            'trips': completed_orders,
            'earnings': cash + cashless,
            'cash': cash,
            'driver_name': driver_name
        }
        yango_map[driver_id] = data
        if driver_name:
            yango_map[driver_name.lower()] = data
    return yango_map

def generate_report(uber_df, bolt_perf_df, bolt_earnings_df, template_df, yango_df=None):
    uber_map = process_uber_data(uber_df)
    bolt_map = process_bolt_data(bolt_perf_df, bolt_earnings_df)
    yango_map = process_yango_data(yango_df) if yango_df is not None else {}

    results = []
    uber_count = bolt_count = yango_count = 0
    total_earnings = 0

    for idx, row in template_df.iterrows():
        if idx == 0:
            results.append({
                'BCL ID': row.get(0, 'BCL ID'),
                'Driver name': row.get(1, 'Driver name'),
                'Shift': row.get(2, 'Shift'),
                'Platform Name': row.get(3, 'Platform Name'),
                'Platform ID': row.get(4, 'Platform ID'),
                'Date Range': row.get(5, 'Date Range'),
                'Week Cycle': row.get(6, 'Week Cycle'),
                'Actual AH': row.get(7, 'Actual AH'),
                'Platform AH': row.get(8, 'Platform AH'),
                'Acceptance Rate': row.get(9, 'Acceptance Rate'),
                'Total Trips': row.get(10, 'Total Trips'),
                'Total Earnings': row.get(11, 'Total Earnings'),
                'Cash Payments': row.get(12, 'Cash Payments')
            })
            continue

        bcl_id = row.get(0, '')
        driver_name = str(row.get(1, ''))
        shift = row.get(2, '')
        platform = str(row.get(3, '')).strip()
        platform_id = str(row.get(4, '')).strip()
        date_range = row.get(5, '')
        week_cycle = row.get(6, '')

        actual_ah = platform_ah = trips = earnings = cash = 0
        acceptance_rate = ''

        if platform == 'Uber' and platform_id:
            data = uber_map.get(platform_id.lower(), {})
            if data:
                actual_ah, platform_ah = data['actual_ah'], data['platform_ah']
                acceptance_rate, trips = data['acceptance_rate'], data['trips']
                earnings, cash = data['earnings'], data['cash']
                uber_count += 1
                total_earnings += earnings

        elif platform == 'Bolt' and platform_id:
            data = bolt_map.get(platform_id, bolt_map.get(platform_id.lower(), {}))
            if data:
                actual_ah, platform_ah = data['actual_ah'], data['platform_ah']
                acceptance_rate, trips = data['acceptance_rate'], data['trips']
                earnings, cash = data['earnings'], data['cash']
                bolt_count += 1
                total_earnings += earnings

        elif platform == 'Yango' and platform_id:
            data = yango_map.get(platform_id, yango_map.get(driver_name.lower(), {}))
            if data:
                actual_ah, platform_ah = data['actual_ah'], data['platform_ah']
                acceptance_rate, trips = data['acceptance_rate'], data['trips']
                earnings, cash = data['earnings'], data['cash']
                yango_count += 1
                total_earnings += earnings

        results.append({
            'BCL ID': bcl_id, 'Driver name': driver_name, 'Shift': shift,
            'Platform Name': platform, 'Platform ID': platform_id,
            'Date Range': date_range, 'Week Cycle': week_cycle,
            'Actual AH': actual_ah, 'Platform AH': platform_ah,
            'Acceptance Rate': acceptance_rate, 'Total Trips': trips,
            'Total Earnings': earnings, 'Cash Payments': cash
        })

    output_df = pd.DataFrame(results)
    stats = {
        'drivers': output_df[output_df['BCL ID'] != 'BCL ID']['BCL ID'].nunique(),
        'uber': uber_count,
        'bolt': bolt_count,
        'yango': yango_count,
        'earnings': total_earnings
    }
    return output_df, stats


# ── UI ─────────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="bcl-header">
    <h1>BCL Report Generator</h1>
    <p>Black Coat Limousine · Daily Performance Sheet</p>
</div>
""", unsafe_allow_html=True)

# Required uploads
st.markdown('<div class="section-title">Required Files</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    st.markdown('<div class="upload-label">Uber CSV</div>', unsafe_allow_html=True)
    uber_file = st.file_uploader("", type="csv", key="uber", label_visibility="collapsed")

with col2:
    st.markdown('<div class="upload-label">Template Excel</div>', unsafe_allow_html=True)
    template_file = st.file_uploader("", type=["xlsx", "xls"], key="template", label_visibility="collapsed")

col3, col4 = st.columns(2)
with col3:
    st.markdown('<div class="upload-label">Bolt Performance CSV</div>', unsafe_allow_html=True)
    bolt_perf_file = st.file_uploader("", type="csv", key="bolt_perf", label_visibility="collapsed")

with col4:
    st.markdown('<div class="upload-label">Bolt Earnings CSV</div>', unsafe_allow_html=True)
    bolt_earnings_file = st.file_uploader("", type="csv", key="bolt_earnings", label_visibility="collapsed")

# Optional
st.markdown('<div class="section-title">Optional Files</div>', unsafe_allow_html=True)
st.markdown('<div class="upload-label">Yango CSV (semicolon-separated)</div>', unsafe_allow_html=True)
yango_file = st.file_uploader("", type="csv", key="yango", label_visibility="collapsed")

st.markdown("<br>", unsafe_allow_html=True)

# Generate button
required_ready = all([uber_file, template_file, bolt_perf_file, bolt_earnings_file])

if not required_ready:
    missing = []
    if not uber_file: missing.append("Uber CSV")
    if not bolt_perf_file: missing.append("Bolt Performance CSV")
    if not bolt_earnings_file: missing.append("Bolt Earnings CSV")
    if not template_file: missing.append("Template Excel")
    st.info(f"Upload required files to continue: {', '.join(missing)}")

if required_ready:
    if st.button("⚡ Generate Report"):
        with st.spinner("Processing data..."):
            try:
                uber_df = pd.read_csv(uber_file)
                bolt_perf_df = pd.read_csv(bolt_perf_file)
                bolt_earnings_df = pd.read_csv(bolt_earnings_file)
                template_df = pd.read_excel(template_file, header=None)
                yango_df = pd.read_csv(yango_file, sep=';') if yango_file else None

                output_df, stats = generate_report(
                    uber_df, bolt_perf_df, bolt_earnings_df, template_df, yango_df
                )

                # Stats display
                st.markdown(f"""
                <div class="stats-grid">
                    <div class="stat-cell">
                        <div class="stat-value">{stats['drivers']}</div>
                        <div class="stat-label">Drivers</div>
                    </div>
                    <div class="stat-cell">
                        <div class="stat-value">{stats['uber']}</div>
                        <div class="stat-label">Uber</div>
                    </div>
                    <div class="stat-cell">
                        <div class="stat-value">{stats['bolt']}</div>
                        <div class="stat-label">Bolt</div>
                    </div>
                    <div class="stat-cell">
                        <div class="stat-value">AED {stats['earnings']:,.0f}</div>
                        <div class="stat-label">Total Earnings</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Preview
                st.markdown('<div class="section-title">Preview</div>', unsafe_allow_html=True)
                st.dataframe(output_df.head(10), use_container_width=True)

                # Download
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                    output_df.to_excel(writer, index=False, sheet_name='Core Sheet')
                buffer.seek(0)

                today = datetime.now().strftime('%Y%m%d')
                st.markdown('<div class="section-title">Download</div>', unsafe_allow_html=True)
                st.download_button(
                    label=f"⬇ Download Core_Sheet_{today}.xlsx",
                    data=buffer,
                    file_name=f"Core_Sheet_{today}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

            except Exception as e:
                st.error(f"Error generating report: {e}")
                import traceback
                st.code(traceback.format_exc())
