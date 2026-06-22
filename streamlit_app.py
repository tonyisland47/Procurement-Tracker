import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

# Set Page Config
st.set_page_config(layout="wide", page_title="Procurement Tracker")

st.title("🏗️ Procurement & Installation Lookahead")
st.markdown("Upload your **Procurement Log** and **Master Schedule** to sync delivery dates with installation windows.")

# --- SIDEBAR: UPLOAD & FILTERS ---
st.sidebar.header("1. Upload Data")
proc_file = st.sidebar.file_uploader("Upload Procurement Log", type=['xlsx', 'csv'])
sched_file = st.sidebar.file_uploader("Upload Master Schedule", type=['xlsx', 'csv'])

if proc_file and sched_file:
    # Load Data
    try:
        if proc_file.name.endswith('csv'):
            df_proc = pd.read_csv(proc_file)
        else:
            df_proc = pd.read_excel(proc_file)
            
        if sched_file.name.endswith('csv'):
            df_sched = pd.read_csv(sched_file)
        else:
            df_sched = pd.read_excel(sched_file)

        # Ensure Activity ID is a string to prevent joining errors
        df_proc['Activity ID'] = df_proc['Activity ID'].astype(str)
        df_sched['Activity ID'] = df_sched['Activity ID'].astype(str)

        # --- DATA MERGE ---
        # Joining procurement data with the specific install date from the schedule
        df = pd.merge(df_proc, df_sched[['Activity ID', 'Install Date']], on='Activity ID', how='left')

        # Convert dates to datetime objects
        df['Delivery Date'] = pd.to_datetime(df['Delivery Date'])
        df['Install Date'] = pd.to_datetime(df['Install Date'])
        
        # Calculate Float (Days between delivery and install)
        df['Float (Days)'] = (df['Install Date'] - df['Delivery Date']).dt.days

        # --- SIDEBAR FILTERS ---
        st.sidebar.header("2. Filters")
        
        # Date Lookahead Slider
        lookahead_days = st.sidebar.slider("Lookahead Window (Days from today)", 7, 120, 30)
        today = datetime.now()
        window_end = today + timedelta(days=lookahead_days)

        # Category Filters
        v_filter = st.sidebar.multiselect("Vendor", options=sorted(df['Vendor'].dropna().unique()))
        d_filter = st.sidebar.multiselect("Discipline", options=sorted(df['Discipline'].dropna().unique()))
        b_filter = st.sidebar.multiselect("Building", options=sorted(df['Building'].dropna().unique()))
        a_filter = st.sidebar.multiselect("Area", options=sorted(df['Area'].dropna().unique()))

        # Apply Filters to Data
        mask = (df['Install Date'] >= today) & (df['Install Date'] <= window_end)
        if v_filter: mask &= df['Vendor'].isin(v_filter)
        if d_filter: mask &= df['Discipline'].isin(d_filter)
        if b_filter: mask &= df['Building'].isin(b_filter)
        if a_filter: mask &= df['Area'].isin(a_filter)

        filtered_df = df[mask]

        # --- MAIN DASHBOARD ---
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Items in Lookahead", len(filtered_df))
        with col2:
            critical = len(filtered_df[filtered_df['Float (Days)'] < 7])
            st.metric("At Risk (Float < 7d)", critical, delta_color="inverse")
        with col3:
            st.metric("Total Tracker Items", len(df))

        st.subheader(f"📅 {lookahead_days}-Day Lookahead Schedule")
        
        # Styling the table
        def color_risk(val):
            if val < 0: return 'background-color: #ff4b4b; color: white' # Overdue
            if val < 7: return 'background-color: #ffa500; color: black' # At Risk
            return ''

        display_cols = ['Activity ID', 'Equipment Name', 'Vendor', 'Building', 'Area', 'Delivery Date', 'Install Date', 'Float (Days)']
        st.dataframe(filtered_df[display_cols].style.applymap(color_risk, subset=['Float (Days)']), use_container_width=True)

        # --- DRILL DOWN SECTION ---
        st.divider()
        st.subheader("🔍 Detailed Item View")
        selected_id = st.selectbox("Select Activity ID or Equipment for full details:", 
                                  options=filtered_df['Activity ID'] + " - " + filtered_df['Equipment Name'])
        
        if selected_id:
            act_id = selected_id.split(" - ")[0]
            details = df[df['Activity ID'] == act_id].T
            st.table(details)

    except Exception as e:
        st.error(f"Mapping Error: Please ensure your files have the correct headers. Detail: {e}")

else:
    st.info("Please upload both the Procurement Log and Master Schedule in the sidebar to begin.")
    st.markdown("""
    **Expected Column Headers:**
    *   **Procurement Log:** `Activity ID`, `Equipment Name`, `Vendor`, `Discipline`, `Building`, `Area`, `Delivery Date`
    *   **Master Schedule:** `Activity ID`, `Install Date`
    """)