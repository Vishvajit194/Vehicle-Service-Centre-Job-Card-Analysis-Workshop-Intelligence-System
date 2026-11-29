"""
Bay Utilization page - displays workshop bay usage and efficiency metrics.
"""

import streamlit as st
import plotly.express as px
from datetime import datetime, timedelta
from backend.services.bay_analysis import BayAnalysisService
from backend.utils.export_utils import create_download_link
from backend import config

def render():
    """Main render function for the bay utilization page."""
    st.title("🏗️ Bay Utilization")
    
    # Date range filters
    st.sidebar.subheader("Filters")
    default_end = datetime.now().date()
    default_start = default_end - timedelta(days=30)
    
    start_date = st.sidebar.date_input('Start Date', value=default_start, key='bay_start')
    end_date = st.sidebar.date_input('End Date', value=default_end, key='bay_end')
    
    # Initialize service
    service = BayAnalysisService()
    
    try:
        with st.spinner('Calculating bay utilization...'):
            start_str = str(start_date)
            end_str = str(end_date)
            
            # Get bay utilization data
            utilization_df = service.calculate_bay_utilization(start_str, end_str)
            
            if utilization_df.empty:
                st.info("No bay utilization data available for the selected period.")
            else:
                # Display overall metrics
                st.subheader("Overall Utilization")
                avg_utilization = utilization_df['utilization_percent'].mean()
                total_bays = len(utilization_df)
                total_occupied = utilization_df['total_occupied_hours'].sum()
                total_available = utilization_df['available_hours'].sum()
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Average Utilization", f"{avg_utilization:.1f}%")
                
                with col2:
                    st.metric("Total Bays", total_bays)
                
                with col3:
                    st.metric("Occupied Hours", f"{total_occupied:.0f}h")
                
                with col4:
                    st.metric("Available Hours", f"{total_available:.0f}h")
                
                # Display busiest bays
                st.subheader("Top Performing Bays")
                busiest = service.get_busiest_bays()
                
                if not busiest.empty:
                    for i in range(min(3, len(busiest))):
                        bay = busiest.iloc[i]
                        st.info(f"{i+1}. **{bay['bay_name']}** ({bay.get('bay_type', 'N/A')}): {bay['utilization_percent']:.1f}% utilization")
                
                st.divider()
                
                # Utilization table
                st.subheader("Bay Utilization Details")
                display_cols = ['bay_name', 'bay_type', 'total_occupied_hours', 
                               'available_hours', 'utilization_percent']
                available_cols = [col for col in display_cols if col in utilization_df.columns]
                st.dataframe(utilization_df[available_cols], use_container_width=True)
                
                # Utilization bar chart
                st.subheader("Utilization by Bay")
                fig = px.bar(utilization_df, 
                            x='bay_name', 
                            y='utilization_percent',
                            title='Bay Utilization Percentage',
                            labels={'bay_name': 'Bay', 'utilization_percent': 'Utilization %'},
                            color='utilization_percent',
                            color_continuous_scale='RdYlGn')
                fig.update_layout(xaxis_title='Bay', yaxis_title='Utilization %')
                st.plotly_chart(fig, use_container_width=True)
                
                # Utilization trends
                st.subheader("Utilization Trends")
                trends = service.get_utilization_trends()
                
                if not trends.empty:
                    fig = px.line(trends, 
                                 x='month', 
                                 y='avg_utilization_percent',
                                 title='Monthly Average Utilization',
                                 labels={'month': 'Month', 'avg_utilization_percent': 'Avg Utilization %'},
                                 markers=True)
                    fig.update_layout(xaxis_title='Month', yaxis_title='Utilization %')
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("Not enough data for trend analysis.")
                
                # Configuration info
                with st.expander("⚙️ Operating Configuration"):
                    st.write(f"**Operating Hours per Day:** {config.OPERATING_HOURS_PER_DAY}")
                    st.write(f"**Operating Days per Week:** {config.OPERATING_DAYS_PER_WEEK}")
                    st.write(f"**Weekly Operating Hours:** {config.OPERATING_HOURS_PER_DAY * config.OPERATING_DAYS_PER_WEEK}")
                
                # Download button
                csv_bytes = create_download_link(utilization_df, 'bay_utilization.csv', 'csv')
                if csv_bytes:
                    st.download_button(
                        label='📥 Download CSV',
                        data=csv_bytes,
                        file_name='bay_utilization.csv',
                        mime='text/csv'
                    )
                
    except Exception as e:
        st.error(f"Error loading bay utilization: {e}")
        import traceback
        st.code(traceback.format_exc())
