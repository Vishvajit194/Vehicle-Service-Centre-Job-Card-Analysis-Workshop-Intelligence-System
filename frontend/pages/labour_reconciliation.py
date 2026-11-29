"""
Labour Reconciliation page - matches unlinked labour entries to job cards.
"""

import streamlit as st
from backend.services.labour_matching_engine import LabourMatchingEngine

def render():
    """Main render function for the labour reconciliation page."""
    st.title("🔧 Labour Reconciliation")
    
    # Add warning about labour entry date limitation (Finding 1)
    st.warning(
        "⚠️ **Note:** Labour entries lack timestamps, limiting matching accuracy. "
        "Confidence scores may be lower than parts reconciliation. "
        "Consider manual review for critical assignments."
    )
    
    # Initialize matching engine (cache it for performance)
    if 'labour_matching_engine' not in st.session_state:
        st.session_state.labour_matching_engine = LabourMatchingEngine()
    
    engine = st.session_state.labour_matching_engine
    
    try:
        with st.spinner('Loading unlinked labour entries...'):
            # Get matching summary
            summary = engine.get_matching_summary()
            
            # Display summary with enhanced KPIs
            st.subheader("Reconciliation Summary")
            
            # First row: Core metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Unlinked Entries", summary.get('total_unlinked', 0))
            
            with col2:
                st.metric("Total Candidates", summary.get('total_candidates', 0))
            
            with col3:
                avg_conf = summary.get('avg_confidence', 0)
                st.metric("Avg Confidence", f"{avg_conf:.1f}%")
            
            with col4:
                by_conf = summary.get('by_confidence', {})
                st.metric("High Confidence", by_conf.get('High', 0))
            
            # Second row: Confidence breakdown
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("🟢 High Confidence", by_conf.get('High', 0))
            
            with col2:
                st.metric("🟡 Medium Confidence", by_conf.get('Medium', 0))
            
            with col3:
                st.metric("🔴 Low Confidence", by_conf.get('Low', 0))
            
            st.divider()
            
            # Get unlinked labour entries
            unlinked_entries = engine.get_unlinked_labour_entries()
            
            if unlinked_entries.empty:
                st.success("🎉 All labour entries are linked to job cards!")
                st.info("ℹ️ To create demonstration data, run: `python backend/utils/create_synthetic_labour.py`")
            else:
                st.subheader(f"Unlinked Labour Entries ({len(unlinked_entries)})")
                st.info("Review each labour entry and accept or reject suggested matches.")
                
                # Iterate through unlinked entries
                for idx, entry in unlinked_entries.iterrows():
                    with st.container():
                        st.markdown("---")
                        
                        # Display entry details
                        col1, col2 = st.columns([2, 1])
                        
                        with col1:
                            st.write(f"**Entry ID:** {entry.get('entry_id', 'N/A')}")
                            st.write(f"**Operation:** {entry.get('operation_description', 'N/A')}")
                            st.write(f"**Operation Code:** {entry.get('operation_code', 'N/A')}")
                            st.write(f"**Service Type:** {entry.get('service_type', 'N/A')}")
                        
                        with col2:
                            st.write(f"**Technician ID:** {entry.get('technician_id', 'N/A')}")
                            st.write(f"**Hours Worked:** {entry.get('hours_worked', 0):.2f}")
                            st.write(f"**Standard Hours:** {entry.get('standard_hours', 0):.2f}")
                            st.write(f"**Hourly Rate:** ₹{entry.get('hourly_rate', 0)}")
                        
                        # Find candidate job cards
                        candidates = engine.find_candidate_job_cards(entry)
                        
                        if candidates.empty:
                            st.warning("No candidate job cards found for this entry.")
                        else:
                            st.write(f"**Found {len(candidates)} candidate(s):**")
                            
                            # Display each candidate
                            for cidx, candidate in candidates.iterrows():
                                # Calculate match score
                                score = engine.calculate_match_score(entry, candidate)
                                confidence = engine.classify_confidence(score)
                                explanation = engine.get_match_explanation(entry, candidate, score)
                                
                                # Create expander for candidate
                                with st.expander(f"Candidate: Job Card #{candidate.get('id', 'N/A')} - {confidence} Confidence ({score:.0f}%)"):
                                    # Color-coded confidence display
                                    if confidence == 'High':
                                        st.success(f"✅ Match Score: {score:.0f}% - {confidence} Confidence")
                                    elif confidence == 'Medium':
                                        st.warning(f"⚠️ Match Score: {score:.0f}% - {confidence} Confidence")
                                    else:
                                        st.info(f"ℹ️ Match Score: {score:.0f}% - {confidence} Confidence")
                                    
                                    # Display explanation
                                    st.write("**Match Explanation:**")
                                    st.write(explanation)
                                    
                                    # Display candidate details
                                    col1, col2 = st.columns(2)
                                    
                                    with col1:
                                        st.write(f"**Job Card ID:** {candidate.get('id', 'N/A')}")
                                        st.write(f"**Work Type:** {candidate.get('work_type', 'N/A')}")
                                        st.write(f"**Opened:** {candidate.get('opened_on', 'N/A')}")
                                        st.write(f"**Closed:** {candidate.get('closed_on', 'N/A')}")
                                    
                                    with col2:
                                        st.write(f"**Vehicle:** {candidate.get('vehicle_plate', 'N/A')}")
                                        st.write(f"**Technician:** {candidate.get('mechanic_name', 'N/A')}")
                                        st.write(f"**Customer:** {candidate.get('customer_name', 'N/A')}")
                                        st.write(f"**Status:** {candidate.get('status', 'N/A')}")
                                    
                                    # Action buttons with unique keys
                                    col1, col2 = st.columns(2)
                                    accept_key = f"labour_accept_{entry.get('entry_id', idx)}_{candidate.get('id', cidx)}"
                                    reject_key = f"labour_reject_{entry.get('entry_id', idx)}_{candidate.get('id', cidx)}"
                                    
                                    with col1:
                                        if st.button("✅ Accept Match", key=accept_key, type="primary"):
                                            try:
                                                success, message = engine.save_match_decision(
                                                    entry.get('entry_id', 0),
                                                    candidate.get('id', 0),
                                                    'accept',
                                                    'streamlit_user'
                                                )
                                                if success:
                                                    st.success(f"✅ {message}")
                                                    st.rerun()
                                                else:
                                                    st.error(f"❌ {message}")
                                                    # Add refresh button if concurrent modification detected
                                                    if "refresh" in message.lower():
                                                        if st.button("🔄 Refresh Page", key=f"refresh_labour_accept_{entry.get('entry_id', idx)}_{candidate.get('id', cidx)}"):
                                                            st.rerun()
                                            except Exception as e:
                                                st.error(f"❌ Error saving decision: {e}")
                                    
                                    with col2:
                                        if st.button("❌ Reject Match", key=reject_key):
                                            try:
                                                success, message = engine.save_match_decision(
                                                    entry.get('entry_id', 0),
                                                    candidate.get('id', 0),
                                                    'reject',
                                                    'streamlit_user'
                                                )
                                                if success:
                                                    st.info(f"ℹ️ {message}")
                                                    st.rerun()
                                                else:
                                                    st.error(f"❌ {message}")
                                                    # Add refresh button if concurrent modification detected
                                                    if "refresh" in message.lower():
                                                        if st.button("🔄 Refresh Page", key=f"refresh_labour_reject_{entry.get('entry_id', idx)}_{candidate.get('id', cidx)}"):
                                                            st.rerun()
                                            except Exception as e:
                                                st.error(f"❌ Error saving decision: {e}")
                
    except Exception as e:
        st.error(f"Error loading labour reconciliation: {e}")
        import traceback
        st.code(traceback.format_exc())
