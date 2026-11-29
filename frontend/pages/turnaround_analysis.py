"""
Turnaround Analysis page - analyzes job completion times and identifies bottlenecks.
"""

import streamlit as st
import plotly.express as px
from datetime import datetime, timedelta
from backend.services.turnaround_analysis import TurnaroundAnalysisService
from backend.utils.export_utils import create_download_link

def render():
    """Main render function for the turnaround analysis page."""
    st.title("⏱️ Turnaround Time Analysis")
    
    # Date range filters
    st.sidebar.subheader("Filters")
    default_end = datetime.now().date()
    default_start = default_end - timedelta(days=30)
    
    start_date = st.sidebar.date_input('Start Date', value=default_start, key='turnaround_start')
    end_date = st.sidebar.date_input('End Date', value=default_end, key='turnaround_end')
    
    # Threshold for slow jobs
    threshold = st.sidebar.slider('Slow Job Threshold (days)', min_value=1, max_value=30, value=7)
    
    # Initialize service
    service = TurnaroundAnalysisService()
    
    try:
        with st.spinner('Analyzing turnaround times...'):
            start_str = str(start_date)
            end_str = str(end_date)
            
            # Get turnaround statistics
            stats = service.calculate_turnaround_times(start_str, end_str)
            
            # Display key metrics
            st.subheader("Turnaround Statistics")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Average", f"{stats.get('mean_days', 0):.1f} days")
            
            with col2:
                st.metric("Median", f"{stats.get('median_days', 0):.1f} days")
            
            with col3:
                st.metric("Fastest", f"{stats.get('min_days', 0):.1f} days")
            
            with col4:
                st.metric("Slowest", f"{stats.get('max_days', 0):.1f} days")
            
            st.metric("Total Jobs Analyzed", stats.get('total_jobs_analyzed', 0))
            
            st.divider()
            
            # Turnaround by service type
            st.subheader("Turnaround by Service Type")
            by_service_df = service.get_turnaround_by_service_type()
            
            if not by_service_df.empty:
                col1, col2 = st.columns(2)
                
                with col1:
                    fig = px.bar(by_service_df, 
                                x='work_type', 
                                y='mean_days',
                                title='Average Turnaround by Service Type',
                                labels={'work_type': 'Service Type', 'mean_days': 'Avg Days'},
                                hover_data=['job_count', 'median_days'],
                                color='mean_days',
                                color_continuous_scale='RdYlGn_r')
                    fig.update_layout(xaxis_title='Service Type', yaxis_title='Days')
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    st.dataframe(by_service_df[['work_type', 'mean_days', 'median_days', 'job_count']], 
                               use_container_width=True)
            else:
                st.info("No service type data available.")
            
            # Turnaround by technician
            st.subheader("Turnaround by Technician")
            by_tech_df = service.get_turnaround_by_technician()
            
            if not by_tech_df.empty:
                col1, col2 = st.columns(2)
                
                with col1:
                    fig = px.bar(by_tech_df, 
                                x='mechanic_name', 
                                y='mean_days',
                                title='Average Turnaround by Technician',
                                labels={'mechanic_name': 'Technician', 'mean_days': 'Avg Days'},
                                hover_data=['job_count', 'median_days'],
                                color='mean_days',
                                color_continuous_scale='RdYlGn_r')
                    fig.update_layout(xaxis_title='Technician', yaxis_title='Days')
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    st.dataframe(by_tech_df[['mechanic_name', 'mean_days', 'median_days', 'job_count']], 
                               use_container_width=True)
            else:
                st.info("No technician data available.")
            
            st.divider()
            
            # Slow jobs analysis
            st.subheader(f"Slow Jobs (>{threshold} days)")
            slow_jobs = service.get_slow_jobs(threshold_days=threshold)
            
            if not slow_jobs.empty:
                st.write(f"Found {len(slow_jobs)} jobs exceeding {threshold} days turnaround time.")
                
                # Display slow jobs table
                display_cols = ['id', 'work_type', 'mechanic_name', 'opened_on', 
                               'closed_on', 'turnaround_days']
                available_cols = [col for col in display_cols if col in slow_jobs.columns]
                
                # Sort by turnaround_days descending
                sorted_slow = slow_jobs.sort_values('turnaround_days', ascending=False)
                st.dataframe(sorted_slow[available_cols], use_container_width=True)
                
                # Distribution histogram
                st.subheader("Turnaround Time Distribution")
                fig = px.histogram(slow_jobs, 
                                  x='turnaround_days',
                                  nbins=30,
                                  title='Distribution of Slow Job Turnaround Times',
                                  labels={'turnaround_days': 'Days', 'count': 'Number of Jobs'})
                fig.update_layout(xaxis_title='Turnaround Days', yaxis_title='Frequency')
                st.plotly_chart(fig, use_container_width=True)
                
                # Download button for slow jobs
                csv_bytes = create_download_link(slow_jobs, 'slow_jobs.csv', 'csv')
                if csv_bytes:
                    st.download_button(
                        label='📥 Download Slow Jobs CSV',
                        data=csv_bytes,
                        file_name='slow_jobs.csv',
                        mime='text/csv'
                    )
            else:
                st.success(f"✅ No jobs exceed {threshold} days turnaround time!")
                
    except Exception as e:
        st.error(f"Error loading turnaround analysis: {e}")
        import traceback
        st.code(traceback.format_exc())
