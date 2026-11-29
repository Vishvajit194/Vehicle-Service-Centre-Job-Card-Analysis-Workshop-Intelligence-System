"""
Repeat Repairs page - detects and analyzes recurring repair patterns.
"""

import streamlit as st
import plotly.express as px
from backend.services.repeat_repair import RepeatRepairService
from backend.database.queries import DatabaseQueries
from backend import config

def render():
    """Main render function for the repeat repairs page."""
    st.title("🔄 Repeat Repairs Detection")
    
    # Detection window input
    st.sidebar.subheader("Settings")
    window = st.sidebar.number_input(
        'Detection Window (days)', 
        min_value=1, 
        max_value=90, 
        value=config.REPEAT_REPAIR_WINDOW_DAYS
    )
    
    # Initialize services
    service = RepeatRepairService()
    db = DatabaseQueries()
    
    try:
        with st.spinner('Detecting repeat repairs...'):
            # Get summary
            summary = service.get_repeat_repair_summary()
            
            # Display summary metrics
            st.subheader("Repeat Repair Summary")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Repeats", summary.get('total_candidates', 0))
            
            with col2:
                st.metric("Affected Vehicles", summary.get('affected_vehicles', 0))
            
            with col3:
                repeat_rate = summary.get('repeat_rate_percent', 0)
                st.metric("Repeat Rate", f"{repeat_rate:.1f}%")
            
            with col4:
                by_type = summary.get('by_type', {})
                st.metric("Same Type", by_type.get('Same', 0))
            
            # Display breakdown by type
            st.write(f"**Breakdown:** Same: {by_type.get('Same', 0)}, "
                    f"Related: {by_type.get('Related', 0)}, "
                    f"Different: {by_type.get('Different', 0)}")
            
            st.divider()
            
            # Run detection button
            if st.button("🔍 Run Detection", type="primary"):
                with st.spinner(f'Scanning for repeats within {window} days...'):
                    repeats_df = service.detect_repeat_repairs(days_window=window)
                    st.session_state.repeats_data = repeats_df
                    st.success(f"Detection complete! Found {len(repeats_df)} potential repeat cases.")
            
            # Display results if available
            if 'repeats_data' in st.session_state:
                repeats_df = st.session_state.repeats_data
                
                if repeats_df.empty:
                    st.success("✅ No repeat repairs detected in the specified window!")
                else:
                    st.subheader(f"Detected Repeat Cases ({len(repeats_df)})")
                    
                    # Filter by repeat type
                    st.sidebar.subheader("Filters")
                    selected_types = st.sidebar.multiselect(
                        'Filter by Repeat Type',
                        ['Same', 'Related', 'Different'],
                        default=['Same', 'Related', 'Different']
                    )
                    
                    # Apply filter
                    if selected_types:
                        filtered_df = repeats_df[repeats_df['repeat_type'].isin(selected_types)]
                    else:
                        filtered_df = repeats_df
                    
                    # Display filtered table
                    display_cols = ['vehicle_id', 'prior_order_id', 'followup_order_id', 
                                   'prior_date', 'followup_date', 'gap_days', 'repeat_type']
                    available_cols = [col for col in display_cols if col in filtered_df.columns]
                    st.dataframe(filtered_df[available_cols], use_container_width=True)
                    
                    # Gap days distribution histogram
                    st.subheader("Gap Days Distribution")
                    fig = px.histogram(filtered_df, 
                                      x='gap_days',
                                      nbins=30,
                                      title='Time Between Repeat Repairs',
                                      labels={'gap_days': 'Days Between Repairs', 'count': 'Frequency'},
                                      color='repeat_type')
                    fig.update_layout(xaxis_title='Days', yaxis_title='Number of Cases')
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Detailed view
                    st.divider()
                    st.subheader("Detailed Case View")
                    
                    for idx, row in filtered_df.iterrows():
                        with st.expander(f"🔍 Vehicle {row['vehicle_id']} - {row['repeat_type']} Repeat ({row['gap_days']} days gap)"):
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                st.write("**Prior Repair**")
                                try:
                                    prior_job = db.get_repair_orders()
                                    prior_job = prior_job[prior_job['id'] == row['prior_order_id']]
                                    if not prior_job.empty:
                                        prior = prior_job.iloc[0]
                                        st.write(f"Job Card: #{prior['id']}")
                                        st.write(f"Date: {prior.get('opened_on', 'N/A')}")
                                        st.write(f"Work Type: {prior.get('work_type', 'N/A')}")
                                        st.write(f"Technician: {prior.get('mechanic_name', 'N/A')}")
                                        st.write(f"Status: {'Closed' if not pd.isna(prior.get('closed_on')) else 'Open'}")
                                    else:
                                        st.warning("Prior job details not found")
                                except Exception as e:
                                    st.warning(f"Could not load prior job: {e}")
                            
                            with col2:
                                st.write("**Follow-up Repair**")
                                try:
                                    followup_job = db.get_repair_orders()
                                    followup_job = followup_job[followup_job['id'] == row['followup_order_id']]
                                    if not followup_job.empty:
                                        followup = followup_job.iloc[0]
                                        st.write(f"Job Card: #{followup['id']}")
                                        st.write(f"Date: {followup.get('opened_on', 'N/A')}")
                                        st.write(f"Work Type: {followup.get('work_type', 'N/A')}")
                                        st.write(f"Technician: {followup.get('mechanic_name', 'N/A')}")
                                        st.write(f"Status: {'Closed' if not pd.isna(followup.get('closed_on')) else 'Open'}")
                                    else:
                                        st.warning("Follow-up job details not found")
                                except Exception as e:
                                    st.warning(f"Could not load follow-up job: {e}")
                            
                            # Analysis
                            st.write(f"**Analysis:** This is a **{row['repeat_type']}** repeat with "
                                    f"**{row['gap_days']} days** between repairs.")
            else:
                st.info("Click 'Run Detection' to scan for repeat repairs.")
                
    except Exception as e:
        st.error(f"Error in repeat repairs detection: {e}")
        import traceback
        st.code(traceback.format_exc())

# Import pandas for isna check
import pandas as pd
