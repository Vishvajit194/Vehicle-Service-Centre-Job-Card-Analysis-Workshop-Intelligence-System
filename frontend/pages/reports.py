"""
Reports page - generates and exports comprehensive workshop reports.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from backend.services.dashboard_service import DashboardService
from backend.services.bay_analysis import BayAnalysisService
from backend.services.turnaround_analysis import TurnaroundAnalysisService
from backend.services.feedback_analysis import FeedbackAnalysisService
from backend.services.technician_analysis import TechnicianAnalysisService
from backend.services.matching_engine import MatchingEngine
from backend.database.queries import DatabaseQueries
from backend.utils.export_utils import create_download_link, export_multiple_sheets
import tempfile
import os

def render():
    """Main render function for the reports page."""
    st.title("📤 Reports & Export")
    
    # Report type selector
    st.subheader("Select Report Type")
    report_type = st.radio(
        'Report Type',
        ['Executive Summary', 'Technician Performance', 'Parts Analysis', 
         'Parts Reconciliation', 'Labour Reconciliation', 'Custom']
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
                    tmp_path = tmp.name
                
                export_multiple_sheets(data_dict, tmp_path)
                
                with open(tmp_path, 'rb') as f:
                    excel_bytes = f.read()
                
                try:
                    os.unlink(tmp_path)
                except PermissionError:
                    pass  # File will be cleaned up by OS
                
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
                    tmp_path = tmp.name
                
                export_multiple_sheets(data_dict, tmp_path)
                
                with open(tmp_path, 'rb') as f:
                    excel_bytes = f.read()
                
                try:
                    os.unlink(tmp_path)
                except PermissionError:
                    pass  # File will be cleaned up by OS
                
                st.download_button(
                    label='📥 Download Parts Analysis (Excel)',
                    data=excel_bytes,
                    file_name=f'parts_analysis_{start_str}_to_{end_str}.xlsx',
                    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
        
        # Parts Reconciliation Report
        elif report_type == 'Parts Reconciliation':
            st.subheader("Parts Reconciliation Report")
            st.write("Current unlinked parts issues and matching candidates")
            
            with st.spinner('Generating parts reconciliation report...'):
                from backend.services.matching_engine import MatchingEngine
                from backend.utils.export_utils import generate_parts_reconciliation_report
                
                matching_engine = MatchingEngine()
                
                # Fetch data
                unlinked_parts = matching_engine.get_unlinked_parts_issues()
                matching_summary = matching_engine.get_matching_summary()
                
                # Generate report
                summary_df, details_df = generate_parts_reconciliation_report(
                    unlinked_parts, matching_summary
                )
                
                # Display
                st.write("### Summary")
                st.dataframe(summary_df, use_container_width=True)
                
                st.write("### Unlinked Parts Issues Details")
                if not details_df.empty:
                    st.dataframe(details_df, use_container_width=True)
                else:
                    st.success("🎉 All parts issues are linked!")
                
                # Export options
                st.divider()
                col1, col2 = st.columns(2)
                
                with col1:
                    # CSV export
                    if not details_df.empty:
                        csv_bytes = create_download_link(details_df, 'parts_reconciliation.csv', 'csv')
                        if csv_bytes:
                            st.download_button(
                                label='📥 Download CSV',
                                data=csv_bytes,
                                file_name=f'parts_reconciliation_{datetime.now().strftime("%Y%m%d")}.csv',
                                mime='text/csv'
                            )
                
                with col2:
                    # Excel export with multiple sheets
                    data_dict = {
                        'Summary': summary_df,
                        'Unlinked Parts': details_df if not details_df.empty else pd.DataFrame()
                    }
                    
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
                        tmp_path = tmp.name
                    
                    export_multiple_sheets(data_dict, tmp_path)
                    
                    with open(tmp_path, 'rb') as f:
                        excel_bytes = f.read()
                    
                    try:
                        os.unlink(tmp_path)
                    except PermissionError:
                        pass
                    
                    st.download_button(
                        label='📥 Download Excel',
                        data=excel_bytes,
                        file_name=f'parts_reconciliation_{datetime.now().strftime("%Y%m%d")}.xlsx',
                        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
        
        # Labour Reconciliation Report
        elif report_type == 'Labour Reconciliation':
            st.subheader("Labour Reconciliation Report")
            st.write("Current unlinked labour entries and matching candidates")
            
            with st.spinner('Generating labour reconciliation report...'):
                from backend.services.labour_matching_engine import LabourMatchingEngine
                from backend.utils.export_utils import generate_labour_reconciliation_report
                
                labour_engine = LabourMatchingEngine()
                
                # Fetch data
                unlinked_labour = labour_engine.get_unlinked_labour_entries()
                matching_summary = labour_engine.get_matching_summary()
                
                # Generate report
                summary_df, details_df = generate_labour_reconciliation_report(
                    unlinked_labour, matching_summary
                )
                
                # Display
                st.write("### Summary")
                st.dataframe(summary_df, use_container_width=True)
                
                st.write("### Unlinked Labour Entries Details")
                if not details_df.empty:
                    st.dataframe(details_df, use_container_width=True)
                else:
                    st.success("🎉 All labour entries are linked!")
                
                # Export options
                st.divider()
                col1, col2 = st.columns(2)
                
                with col1:
                    # CSV export
                    if not details_df.empty:
                        csv_bytes = create_download_link(details_df, 'labour_reconciliation.csv', 'csv')
                        if csv_bytes:
                            st.download_button(
                                label='📥 Download CSV',
                                data=csv_bytes,
                                file_name=f'labour_reconciliation_{datetime.now().strftime("%Y%m%d")}.csv',
                                mime='text/csv'
                            )
                
                with col2:
                    # Excel export with multiple sheets
                    data_dict = {
                        'Summary': summary_df,
                        'Unlinked Labour': details_df if not details_df.empty else pd.DataFrame()
                    }
                    
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
                        tmp_path = tmp.name
                    
                    export_multiple_sheets(data_dict, tmp_path)
                    
                    with open(tmp_path, 'rb') as f:
                        excel_bytes = f.read()
                    
                    try:
                        os.unlink(tmp_path)
                    except PermissionError:
                        pass
                    
                    st.download_button(
                        label='📥 Download Excel',
                        data=excel_bytes,
                        file_name=f'labour_reconciliation_{datetime.now().strftime("%Y%m%d")}.xlsx',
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
                            tmp_path = tmp.name
                        
                        export_multiple_sheets(data_dict, tmp_path)
                        
                        with open(tmp_path, 'rb') as f:
                            excel_bytes = f.read()
                        
                        try:
                            os.unlink(tmp_path)
                        except PermissionError:
                            pass  # File will be cleaned up by OS
                        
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
