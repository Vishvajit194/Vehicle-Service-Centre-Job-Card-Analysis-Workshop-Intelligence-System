"""
Main Streamlit application entry point for Workshop Intelligence System.
"""

import streamlit as st
from backend import config

# Validate configuration before proceeding
# This catches config errors early and displays them in the Streamlit UI
try:
    config.validate_config()
except (ValueError, FileNotFoundError) as e:
    st.error(f"⚠️ Configuration Error: {e}")
    st.info("Please check your configuration files and database setup.")
    st.stop()

st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="wide"
)

from frontend.pages import dashboard, job_cards, parts_reconciliation, labour_reconciliation, \
    bay_utilization, technician_productivity, turnaround_analysis, repeat_repairs, \
    customer_feedback, reports

PAGES = {
    "📊 Dashboard": dashboard,
    "📋 Job Cards": job_cards,
    "🔩 Parts Reconciliation": parts_reconciliation,
    "🔧 Labour Reconciliation": labour_reconciliation,
    "🏗️ Bay Utilization": bay_utilization,
    "👷 Technician Productivity": technician_productivity,
    "⏱️ Turnaround Analysis": turnaround_analysis,
    "🔄 Repeat Repairs": repeat_repairs,
    "⭐ Customer Feedback": customer_feedback,
    "📤 Reports": reports,
}

st.sidebar.title(f"{config.APP_ICON} Workshop Intelligence")
selection = st.sidebar.radio("Navigation", list(PAGES.keys()))

# Display selected page
try:
    PAGES[selection].render()
except Exception as e:
    st.error(f"Error loading page: {e}")
    if config.DEBUG:
        import traceback
        st.code(traceback.format_exc())
