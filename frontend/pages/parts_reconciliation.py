"""
Parts Reconciliation page - matches unlinked parts issues to job cards.
"""

import streamlit as st
import pandas as pd
from backend.services.matching_engine import MatchingEngine

def render():
    """Main render function for the parts reconciliation page."""
    st.title("🔩 Parts Reconciliation")
    
    # Initialize matching engine (cache it for performance)
    if 'matching_engine' not in st.session_state:
        st.session_state.matching_engine = MatchingEngine()
    
    engine = st.session_state.matching_engine
    
    try:
        with st.spinner('Loading unlinked parts issues...'):
            # Get matching summary
            summary = engine.get_matching_summary()
            
            # Display summary with enhanced KPIs
            st.subheader("Reconciliation Summary")
            
            # First row: Core metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Unlinked Issues", summary.get('total_unlinked', 0))
            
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
            
            # Get unlinked parts issues
            unlinked_issues = engine.get_unlinked_parts_issues()
            
            if unlinked_issues.empty:
                st.success("🎉 All parts issues are linked to job cards!")
            else:
                st.subheader(f"Unlinked Parts Issues ({len(unlinked_issues)})")
                st.info("Review each issue and accept or reject suggested matches.")
                
                # Iterate through unlinked issues
                for idx, issue in unlinked_issues.iterrows():
                    with st.container():
                        st.markdown("---")
                        
                        # Display issue details
                        col1, col2 = st.columns([2, 1])
                        
                        with col1:
                            st.write(f"**Issue ID:** {issue['issue_id']}")
                            part_name = issue.get('part_name', 'N/A')
                            if pd.notna(part_name) and str(part_name).strip():
                                st.write(f"**Part:** {part_name}")
                            else:
                                st.write(f"**Part:** N/A")
                                st.caption("⚠️ Limited data - part name unavailable")
                            st.write(f"**Quantity:** {issue['quantity']}")
                            st.write(f"**Unit Price:** ₹{issue.get('unit_price', 0):,.2f}")
                        
                        with col2:
                            st.write(f"**Vehicle ID:** {issue.get('vehicle_id', 'N/A')}")
                            st.write(f"**Technician ID:** {issue.get('technician_id', 'N/A')}")
                            st.write(f"**Issued At:** {issue['issued_at']}")
                        
                        # Find candidate job cards
                        candidates = engine.find_candidate_job_cards(issue)
                        
                        if candidates.empty:
                            st.warning("No candidate job cards found for this issue.")
                        else:
                            st.write(f"**Found {len(candidates)} candidate(s):**")
                            
                            # Display each candidate
                            for cidx, candidate in candidates.iterrows():
                                # Calculate match score
                                score = engine.calculate_match_score(issue, candidate)
                                confidence = engine.classify_confidence(score)
                                explanation = engine.get_match_explanation(issue, candidate, score)
                                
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
                                    
                                    with col2:
                                        st.write(f"**Vehicle:** {candidate.get('vehicle_plate', 'N/A')}")
                                        st.write(f"**Technician:** {candidate.get('mechanic_name', 'N/A')}")
                                        st.write(f"**Customer:** {candidate.get('customer_name', 'N/A')}")
                                    
                                    # Action buttons with unique keys
                                    col1, col2 = st.columns(2)
                                    accept_key = f"accept_{issue['issue_id']}_{candidate.get('id', cidx)}"
                                    reject_key = f"reject_{issue['issue_id']}_{candidate.get('id', cidx)}"
                                    
                                    with col1:
                                        if st.button("✅ Accept Match", key=accept_key, type="primary"):
                                            try:
                                                success, message = engine.save_match_decision(
                                                    issue['issue_id'],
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
                                                        if st.button("🔄 Refresh Page", key=f"refresh_accept_{issue['issue_id']}_{candidate.get('id', 0)}"):
                                                            st.rerun()
                                            except Exception as e:
                                                st.error(f"❌ Error saving decision: {e}")
                                    
                                    with col2:
                                        if st.button("❌ Reject Match", key=reject_key):
                                            try:
                                                success, message = engine.save_match_decision(
                                                    issue['issue_id'],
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
                                                        if st.button("🔄 Refresh Page", key=f"refresh_reject_{issue['issue_id']}_{candidate.get('id', 0)}"):
                                                            st.rerun()
                                            except Exception as e:
                                                st.error(f"❌ Error saving decision: {e}")
                
    except Exception as e:
        st.error(f"Error loading parts reconciliation: {e}")
        import traceback
        st.code(traceback.format_exc())
