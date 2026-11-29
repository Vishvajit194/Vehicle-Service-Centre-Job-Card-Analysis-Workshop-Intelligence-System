"""
Technician Productivity page - displays technician performance metrics.
"""

import streamlit as st
import plotly.express as px
from backend.services.technician_analysis import TechnicianAnalysisService

def render():
    """Main render function for the technician productivity page."""
    st.title("👷 Technician Productivity")
    
    # Initialize service
    service = TechnicianAnalysisService()
    
    try:
        with st.spinner('Loading technician productivity data...'):
            # Get productivity data
            productivity_df = service.get_technician_productivity()
            
            if productivity_df.empty:
                st.info("No technician productivity data available.")
            else:
                # Display main productivity table
                st.subheader("Technician Performance Overview")
                display_cols = ['mechanic_name', 'total_jobs', 'completed_jobs', 
                               'avg_turnaround_days', 'avg_rating', 'actual_hours',
                               'standard_hours', 'labour_efficiency_pct']
                available_cols = [col for col in display_cols if col in productivity_df.columns]
                st.dataframe(productivity_df[available_cols], use_container_width=True)
                
                # KPI cards for overall efficiency
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    total_jobs = productivity_df['total_jobs'].sum()
                    st.metric("Total Jobs", f"{total_jobs:,}")
                
                with col2:
                    total_actual_hours = productivity_df['actual_hours'].sum()
                    st.metric("Total Actual Hours", f"{total_actual_hours:,.1f}")
                
                with col3:
                    total_standard_hours = productivity_df['standard_hours'].sum()
                    st.metric("Total Standard Hours", f"{total_standard_hours:,.1f}")
                
                with col4:
                    avg_efficiency = productivity_df['labour_efficiency_pct'].mean()
                    st.metric("Avg Labour Efficiency", f"{avg_efficiency:.1f}%")
                
                st.info("ℹ️ **Labour Efficiency** = (Standard Hours / Actual Hours) × 100. "
                       "Values >100% indicate faster-than-standard work. Values <100% indicate slower work.")
                
                # Labour efficiency charts
                st.subheader("Labour Efficiency Analysis")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Actual vs Standard Hours by Technician
                    fig = px.bar(productivity_df, 
                                x='mechanic_name', 
                                y=['actual_hours', 'standard_hours'],
                                title='Actual vs Standard Hours by Technician',
                                labels={'value': 'Hours', 'mechanic_name': 'Technician', 'variable': 'Type'},
                                barmode='group',
                                color_discrete_map={'actual_hours': '#1f77b4', 'standard_hours': '#ff7f0e'})
                    fig.update_layout(xaxis_title='Technician', yaxis_title='Hours')
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    # Labour Efficiency % by Technician
                    # Color code: green >= 95%, yellow 85-95%, red < 85%
                    productivity_df['efficiency_color'] = productivity_df['labour_efficiency_pct'].apply(
                        lambda x: 'green' if x >= 95 else ('yellow' if x >= 85 else 'red')
                    )
                    
                    fig = px.bar(productivity_df, 
                                x='labour_efficiency_pct', 
                                y='mechanic_name',
                                orientation='h',
                                title='Labour Efficiency % by Technician',
                                labels={'mechanic_name': 'Technician', 'labour_efficiency_pct': 'Efficiency (%)'},
                                color='labour_efficiency_pct',
                                color_continuous_scale='RdYlGn',
                                range_color=[50, 150])
                    fig.update_layout(xaxis_title='Efficiency (%)', yaxis_title='Technician')
                    fig.add_vline(x=100, line_dash="dash", line_color="gray", 
                                 annotation_text="Standard (100%)")
                    st.plotly_chart(fig, use_container_width=True)
                
                # Jobs by technician bar chart
                st.subheader("Job Volume by Technician")
                fig = px.bar(productivity_df, 
                            x='total_jobs', 
                            y='mechanic_name',
                            orientation='h',
                            title='Total Jobs Completed',
                            labels={'mechanic_name': 'Technician', 'total_jobs': 'Total Jobs'},
                            color='total_jobs',
                            color_continuous_scale='Blues')
                fig.update_layout(xaxis_title='Total Jobs', yaxis_title='Technician')
                st.plotly_chart(fig, use_container_width=True)
                
                # Average rating by technician
                st.subheader("Customer Ratings by Technician")
                fig = px.bar(productivity_df, 
                            x='mechanic_name', 
                            y='avg_rating',
                            title='Average Customer Rating',
                            labels={'mechanic_name': 'Technician', 'avg_rating': 'Avg Rating'},
                            color='avg_rating',
                            color_continuous_scale='RdYlGn')
                fig.update_layout(xaxis_title='Technician', yaxis_title='Rating', yaxis_range=[0, 5])
                st.plotly_chart(fig, use_container_width=True)
                
                # Technician detail view
                st.divider()
                st.subheader("Detailed Technician Analysis")
                
                # Create selectbox for technician selection
                tech_names = productivity_df['mechanic_name'].tolist()
                selected_tech_name = st.selectbox('Select Technician', tech_names)
                
                if selected_tech_name:
                    # Get mechanic_id for selected technician
                    selected_tech = productivity_df[productivity_df['mechanic_name'] == selected_tech_name].iloc[0]
                    selected_tech_id = selected_tech['mechanic_id']
                    
                    # Display selected technician metrics
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Total Jobs", selected_tech['total_jobs'])
                    
                    with col2:
                        st.metric("Completed", selected_tech['completed_jobs'])
                    
                    with col3:
                        st.metric("Avg Turnaround", f"{selected_tech['avg_turnaround_days']:.1f} days")
                    
                    with col4:
                        st.metric("Avg Rating", f"{selected_tech['avg_rating']:.2f} ⭐")
                    
                    # Labour efficiency metrics for selected technician
                    if 'actual_hours' in selected_tech and 'labour_efficiency_pct' in selected_tech:
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.metric("Actual Hours", f"{selected_tech['actual_hours']:.1f}")
                        
                        with col2:
                            st.metric("Standard Hours", f"{selected_tech['standard_hours']:.1f}")
                        
                        with col3:
                            efficiency = selected_tech['labour_efficiency_pct']
                            st.metric("Labour Efficiency", f"{efficiency:.1f}%",
                                     delta=f"{efficiency - 100:.1f}% vs standard")

                    
                    # Get service breakdown
                    breakdown_df = service.get_technician_service_breakdown(selected_tech_id)
                    
                    if not breakdown_df.empty:
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            # Pie chart of service type distribution
                            fig = px.pie(breakdown_df, 
                                        names='work_type', 
                                        values='count',
                                        title='Service Type Distribution',
                                        hole=0.3)
                            st.plotly_chart(fig, use_container_width=True)
                        
                        with col2:
                            # Percentage table
                            st.write("**Service Type Breakdown**")
                            st.dataframe(breakdown_df[['work_type', 'count', 'percentage']], 
                                       use_container_width=True)
                    else:
                        st.info("No service breakdown available for this technician.")
                
                # Comparison section
                st.divider()
                st.subheader("Comparative Analysis")
                
                # Sort by total jobs
                top_performers = productivity_df.nlargest(5, 'total_jobs')
                
                st.write("**Top 5 by Job Volume:**")
                for idx, tech in top_performers.iterrows():
                    rating_color = "🟢" if tech['avg_rating'] >= 4 else "🟡" if tech['avg_rating'] >= 3 else "🔴"
                    st.write(f"{rating_color} **{tech['mechanic_name']}**: {tech['total_jobs']} jobs, "
                            f"{tech['avg_rating']:.2f}⭐, {tech['avg_turnaround_days']:.1f} days avg")
                
    except Exception as e:
        st.error(f"Error loading technician productivity: {e}")
        import traceback
        st.code(traceback.format_exc())
