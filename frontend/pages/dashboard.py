"""
Dashboard page - displays KPIs and key charts for workshop overview.
"""

import streamlit as st
import plotly.express as px
from datetime import datetime, timedelta
from backend.services.dashboard_service import DashboardService
from backend.utils.calculations import format_currency

def render():
    """Main render function for the dashboard page."""
    st.title("📊 Workshop Dashboard")
    
    # Date range filters in sidebar
    st.sidebar.subheader("Filters")
    default_end = datetime.now().date()
    default_start = default_end - timedelta(days=30)
    
    start_date = st.sidebar.date_input('Start Date', value=default_start)
    end_date = st.sidebar.date_input('End Date', value=default_end)
    
    # Convert to strings for service calls
    start_str = str(start_date)
    end_str = str(end_date)
    
    # Initialize service
    service = DashboardService()
    
    try:
        with st.spinner('Loading dashboard data...'):
            # Get KPI summary
            kpis = service.get_kpi_summary(start_str, end_str)
            
            # Display KPIs in columns
            st.subheader("Key Performance Indicators")
            
            # First row
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Job Cards", kpis.get('total_job_cards', 0))
                st.metric("Completed Jobs", kpis.get('completed_jobs', 0))
            
            with col2:
                st.metric("Pending Jobs", kpis.get('pending_jobs', 0))
                st.metric("Vehicles Serviced", kpis.get('total_vehicles_serviced', 0))
            
            with col3:
                st.metric("Parts Issued", kpis.get('total_parts_issued', 0))
                st.metric("Unlinked Parts", kpis.get('unlinked_parts_issues', 0))
            
            with col4:
                avg_days = kpis.get('avg_turnaround_days', 0)
                st.metric("Avg Turnaround", f"{avg_days:.1f} days")
                avg_rating = kpis.get('avg_customer_rating', 0)
                st.metric("Avg Rating", f"{avg_rating:.2f} ⭐")
            
            # Second row - Labour and reconciliation metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Labour Entries", kpis.get('total_labour_entries', 0))
            
            with col2:
                st.metric("Unlinked Labour", kpis.get('unlinked_labour_entries', 0))
            
            with col3:
                efficiency = kpis.get('avg_labour_efficiency_pct', 0)
                st.metric("Avg Labour Efficiency", f"{efficiency:.1f}%")
            
            with col4:
                recon_rate = kpis.get('parts_reconciliation_rate_pct', 0)
                st.metric("Parts Recon. Rate", f"{recon_rate:.1f}%")
            
            # Bay utilization as additional metric
            st.metric("Bay Utilization", f"{kpis.get('bay_utilization_percent', 0):.1f}%")
            
            # Reconciliation progress section
            st.subheader("Reconciliation Progress")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Parts reconciliation bar
                total_parts = kpis.get('total_parts_issued', 0)
                linked_parts = total_parts - kpis.get('unlinked_parts_issues', 0)
                unlinked_parts = kpis.get('unlinked_parts_issues', 0)
                
                if total_parts > 0:
                    import pandas as pd
                    parts_recon_data = pd.DataFrame({
                        'Status': ['Linked', 'Unlinked'],
                        'Count': [linked_parts, unlinked_parts]
                    })
                    fig = px.bar(parts_recon_data, x='Status', y='Count',
                                title='Parts Reconciliation Status',
                                color='Status',
                                color_discrete_map={'Linked': '#28a745', 'Unlinked': '#dc3545'})
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No parts data available.")
            
            with col2:
                # Labour reconciliation bar
                total_labour = kpis.get('total_labour_entries', 0)
                linked_labour = total_labour - kpis.get('unlinked_labour_entries', 0)
                unlinked_labour_count = kpis.get('unlinked_labour_entries', 0)
                
                if total_labour > 0:
                    import pandas as pd
                    labour_recon_data = pd.DataFrame({
                        'Status': ['Linked', 'Unlinked'],
                        'Count': [linked_labour, unlinked_labour_count]
                    })
                    fig = px.bar(labour_recon_data, x='Status', y='Count',
                                title='Labour Reconciliation Status',
                                color='Status',
                                color_discrete_map={'Linked': '#28a745', 'Unlinked': '#dc3545'})
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No labour data available.")
            
            # Charts section
            st.subheader("Trends & Analysis")
            
            # Job cards over time
            jobs_over_time = service.get_job_cards_over_time(start_str, end_str)
            if not jobs_over_time.empty:
                fig = px.line(jobs_over_time, x='date', y='count', 
                             title='Job Cards Over Time',
                             labels={'date': 'Date', 'count': 'Number of Job Cards'})
                fig.update_layout(xaxis_title='Date', yaxis_title='Job Cards')
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No job card data available for the selected period.")
            
            # Jobs by service type and technician side by side
            col1, col2 = st.columns(2)
            
            with col1:
                jobs_by_type = service.get_jobs_by_service_type(start_str, end_str)
                if not jobs_by_type.empty:
                    fig = px.bar(jobs_by_type, x='work_type', y='count',
                                title='Jobs by Service Type',
                                labels={'work_type': 'Service Type', 'count': 'Number of Jobs'})
                    fig.update_layout(xaxis_title='Service Type', yaxis_title='Jobs')
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No service type data available.")
            
            with col2:
                jobs_by_tech = service.get_jobs_by_technician(start_str, end_str)
                if not jobs_by_tech.empty:
                    fig = px.bar(jobs_by_tech, x='count', y='mechanic_name',
                                orientation='h',
                                title='Jobs by Technician',
                                labels={'mechanic_name': 'Technician', 'count': 'Number of Jobs'})
                    fig.update_layout(xaxis_title='Jobs', yaxis_title='Technician')
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No technician data available.")
            
            # Parts consumption
            parts_data = service.get_parts_consumption(start_str, end_str, top_n=10)
            if not parts_data.empty:
                st.subheader("Top Parts Consumed")
                fig = px.bar(parts_data, x='part_name', y='total_quantity',
                            title='Top 10 Parts by Quantity',
                            labels={'part_name': 'Part Name', 'total_quantity': 'Total Quantity'},
                            hover_data=['issue_count'])
                fig.update_layout(xaxis_title='Part Name', yaxis_title='Quantity')
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No parts consumption data available.")
                
    except Exception as e:
        st.error(f"Error loading dashboard: {e}")
        import traceback
        st.code(traceback.format_exc())
