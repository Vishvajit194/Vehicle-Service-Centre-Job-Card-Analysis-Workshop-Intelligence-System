"""
Reports page - generates and exports comprehensive workshop reports.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from services.dashboard_service import DashboardService
from services.bay_analysis import BayAnalysisService
from services.turnaround_analysis import TurnaroundAnalysisService
from services.feedback_analysis import FeedbackAnalysisService
from services.technician_analysis import TechnicianAnalysisService
from services.matching_engine import MatchingEngine
from database.queries import DatabaseQueries
from utils.export_utils import create_download_link, export_multiple_sheets
import tempfile
import os

def render():
    """Main render function for the reports page."""
    st.title("📤 Reports & Export")
    
    # Report type selector
    st.subheader("Select Report Type")
    report_type = st.radio(
        'Report Type',
        ['Executive Summary', 'Technician Performance', 'Parts Analysis', 'Custom']
    )
    
    # Date range filters for all reports
    st.sidebar.subheader("Report Period")
    default_end = datetime.now().date()
    default_start = default_end - timedelta(days=30)
    
    start_date = st.sidebar.date_input('Start Date', value=default_start, key='report_start')
    end_date = st.sidebar.date_input('End Date', value=default_end, key='report_end')
    
    start_str = str(start_date)
    end_str = str(end_date)
    
    try:
        # Executive Summary Report
        if report_type == 'Executive Summary':
            st.subheader("Executive Summary Report")
            st.write(f"Period: {start_str} to {end_str}")
            
            with st.spinner('Generating executive summary...'):
                # Initialize services
                dashboard_svc = DashboardService()
                bay_svc = BayAnalysisService()
                turnaround_svc = TurnaroundAnalysisService()
                feedback_svc = FeedbackAnalysisService()
                
                # Fetch data
                kpis = dashboard_svc.get_kpi_summary(start_str, end_str)
                bay_util = bay_svc.calculate_bay_utilization(start_str, end_str)
                turnaround = turnaround_svc.calculate_turnaround_times(start_str, end_str)
                feedback = feedback_svc.get_feedback_summary()
                
                # Display sections
                st.write("### Key Performance Indicators")
                kpi_df = pd.DataFrame([kpis])
                st.dataframe(kpi_df, use_container_width=True)
                
                st.write("### Bay Utilization")
                if not bay_util.empty:
                    st.dataframe(bay_util, use_container_width=True)
                else:
                    st.info("No bay utilization data available.")
                
                st.write("### Turnaround Times")
                turnaround_df = pd.DataFrame([turnaround])
                st.dataframe(turnaround_df, use_container_width=True)
                
                st.write("### Customer Feedback")
                feedback_df = pd.DataFrame([feedback])
                st.dataframe(feedback_df, use_container_width=True)
                
                # Export to Excel
                st.divider()
                st.subheader("Export Report")
                
                data_dict = {
                    'KPIs': kpi_df,
                    'Bay Utilization': bay_util if not bay_util.empty else pd.DataFrame(),
                    'Turnaround': turnaround_df,
                    'Feedback': feedback_df
                }
                
                # Create multi-sheet Excel
                with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
                    export_multiple_sheets(data_dict, tmp.name)
                    with open(tmp.name, 'rb') as f:
                        excel_bytes = f.read()
                    os.unlink(tmp.name)
                
                st.download_button(
                    label='📥 Download Executive Summary (Excel)',
                    data=excel_bytes,
                    file_name=f'executive_summary_{start_str}_to_{end_str}.xlsx',
                    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
        
        # Technician Performance Report
        elif report_type == 'Technician Performance':
            st.subheader("Technician Performance Report")
            st.write(f"Period: {start_str} to {end_str}")
            
            with st.spinner('Generating technician performance report...'):
                tech_svc = TechnicianAnalysisService()
                turnaround_svc = TurnaroundAnalysisService()
                
                # Fetch data
                tech_prod = tech_svc.get_technician_productivity()
                turnaround_tech = turnaround_svc.get_turnaround_by_technician()
                
                # Display
                st.write("### Technician Productivity")
                st.dataframe(tech_prod, use_container_width=True)
                
                st.write("### Turnaround by Technician")
                st.dataframe(turnaround_tech, use_container_width=True)
                
                # Merge data if possible
                if not tech_prod.empty and not turnaround_tech.empty:
                    combined = pd.merge(
                        tech_prod,
                        turnaround_tech[['mechanic_name', 'mean_days', 'median_days']],
                        on='mechanic_name',
                        how='left',
                        suffixes=('', '_turnaround')
                    )
                    
                    st.write("### Combined Analysis")
                    st.dataframe(combined, use_container_width=True)
                    
                    # Export combined
                    csv_bytes = create_download_link(combined, 'technician_performance.csv', 'csv')
                    if csv_bytes:
                        st.download_button(
                            label='📥 Download Technician Performance (CSV)',
                            data=csv_bytes,
                            file_name=f'technician_performance_{start_str}_to_{end_str}.csv',
                            mime='text/csv'
                        )
        
        # Parts Analysis Report
        elif report_type == 'Parts Analysis':
            st.subheader("Parts Analysis Report")
            st.write(f"Period: {start_str} to {end_str}")
            
            with st.spinner('Generating parts analysis...'):
                dashboard_svc = DashboardService()
                matching_engine = MatchingEngine()
                
                # Fetch data
                parts = dashboard_svc.get_parts_consumption(start_str, end_str, top_n=20)
                matching_summary = matching_engine.get_matching_summary()
                
                # Display
                st.write("### Parts Consumption")
                st.dataframe(parts, use_container_width=True)
                
                st.write("### Parts Matching Summary")
                matching_df = pd.DataFrame([matching_summary])
                st.dataframe(matching_df, use_container_width=True)
                
                # Export
                data_dict = {
                    'Parts Consumption': parts,
                    'Matching Summary': matching_df
                }
                
                with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
                    export_multiple_sheets(data_dict, tmp.name)
                    with open(tmp.name, 'rb') as f:
                        excel_bytes = f.read()
                    os.unlink(tmp.name)
                
                st.download_button(
                    label='📥 Download Parts Analysis (Excel)',
                    data=excel_bytes,
                    file_name=f'parts_analysis_{start_str}_to_{end_str}.xlsx',
                    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
        
        # Custom Report
        elif report_type == 'Custom':
            st.subheader("Custom Report Builder")
            st.write("Select the sections to include in your custom report:")
            
            # Checkboxes for sections
            include_kpis = st.checkbox('Include KPIs', value=True)
            include_bay = st.checkbox('Include Bay Utilization', value=True)
            include_turnaround = st.checkbox('Include Turnaround Analysis', value=True)
            include_feedback = st.checkbox('Include Customer Feedback', value=True)
            include_technician = st.checkbox('Include Technician Productivity', value=True)
            include_parts = st.checkbox('Include Parts Analysis', value=True)
            
            if st.button('Generate Custom Report', type='primary'):
                with st.spinner('Generating custom report...'):
                    data_dict = {}
                    
                    if include_kpis:
                        dashboard_svc = DashboardService()
                        kpis = dashboard_svc.get_kpi_summary(start_str, end_str)
                        data_dict['KPIs'] = pd.DataFrame([kpis])
                        st.write("### KPIs")
                        st.dataframe(data_dict['KPIs'], use_container_width=True)
                    
                    if include_bay:
                        bay_svc = BayAnalysisService()
                        bay_util = bay_svc.calculate_bay_utilization(start_str, end_str)
                        if not bay_util.empty:
                            data_dict['Bay Utilization'] = bay_util
                            st.write("### Bay Utilization")
                            st.dataframe(bay_util, use_container_width=True)
                    
                    if include_turnaround:
                        turnaround_svc = TurnaroundAnalysisService()
                        turnaround = turnaround_svc.calculate_turnaround_times(start_str, end_str)
                        turnaround_by_service = turnaround_svc.get_turnaround_by_service_type()
                        data_dict['Turnaround Stats'] = pd.DataFrame([turnaround])
                        if not turnaround_by_service.empty:
                            data_dict['Turnaround by Service'] = turnaround_by_service
                        st.write("### Turnaround Analysis")
                        st.dataframe(data_dict['Turnaround Stats'], use_container_width=True)
                    
                    if include_feedback:
                        feedback_svc = FeedbackAnalysisService()
                        feedback = feedback_svc.get_feedback_summary()
                        data_dict['Feedback'] = pd.DataFrame([feedback])
                        st.write("### Customer Feedback")
                        st.dataframe(data_dict['Feedback'], use_container_width=True)
                    
                    if include_technician:
                        tech_svc = TechnicianAnalysisService()
                        tech_prod = tech_svc.get_technician_productivity()
                        if not tech_prod.empty:
                            data_dict['Technician Productivity'] = tech_prod
                            st.write("### Technician Productivity")
                            st.dataframe(tech_prod, use_container_width=True)
                    
                    if include_parts:
                        dashboard_svc = DashboardService()
                        parts = dashboard_svc.get_parts_consumption(start_str, end_str, top_n=20)
                        if not parts.empty:
                            data_dict['Parts'] = parts
                            st.write("### Parts Consumption")
                            st.dataframe(parts, use_container_width=True)
                    
                    # Export custom report
                    if data_dict:
                        st.divider()
                        st.subheader("Export Custom Report")
                        
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
                            export_multiple_sheets(data_dict, tmp.name)
                            with open(tmp.name, 'rb') as f:
                                excel_bytes = f.read()
                            os.unlink(tmp.name)
                        
                        st.download_button(
                            label='📥 Download Custom Report (Excel)',
                            data=excel_bytes,
                            file_name=f'custom_report_{start_str}_to_{end_str}.xlsx',
                            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                    else:
                        st.warning("Please select at least one section to include in the report.")
            
    except Exception as e:
        st.error(f"Error generating report: {e}")
        import traceback
        st.code(traceback.format_exc())
