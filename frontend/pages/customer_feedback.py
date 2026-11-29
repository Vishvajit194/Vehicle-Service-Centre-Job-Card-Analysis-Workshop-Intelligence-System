"""
Customer Feedback page - analyzes customer satisfaction and feedback trends.
"""

import streamlit as st
import plotly.express as px
from datetime import datetime, timedelta
from backend.services.feedback_analysis import FeedbackAnalysisService
from backend.database.queries import DatabaseQueries

def render():
    """Main render function for the customer feedback page."""
    st.title("⭐ Customer Feedback Analysis")
    
    # Date range filters
    st.sidebar.subheader("Filters")
    default_end = datetime.now().date()
    default_start = default_end - timedelta(days=30)
    
    start_date = st.sidebar.date_input('Start Date', value=default_start, key='feedback_start')
    end_date = st.sidebar.date_input('End Date', value=default_end, key='feedback_end')
    
    # Rating filters
    min_rating = st.sidebar.slider('Minimum Rating', 1, 5, 1)
    max_rating = st.sidebar.slider('Maximum Rating', 1, 5, 5)
    
    # Initialize services
    service = FeedbackAnalysisService()
    db = DatabaseQueries()
    
    try:
        with st.spinner('Loading feedback data...'):
            start_str = str(start_date)
            end_str = str(end_date)
            
            # Get feedback summary
            summary = service.get_feedback_summary()
            
            # Display summary metrics
            st.subheader("Feedback Summary")
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("Total Feedback", summary.get('total_feedback', 0))
            
            with col2:
                avg_rating = summary.get('avg_rating', 0)
                st.metric("Average Rating", f"{avg_rating:.2f} ⭐")
            
            st.divider()
            
            # Rating distribution
            st.subheader("Rating Distribution")
            rating_dist = summary.get('rating_distribution', {})
            
            if rating_dist:
                # Create DataFrame for plotting
                import pandas as pd
                rating_df = pd.DataFrame([
                    {'rating': i, 'count': rating_dist.get(i, 0)}
                    for i in [1, 2, 3, 4, 5]
                ])
                
                fig = px.bar(rating_df, 
                            x='rating', 
                            y='count',
                            title='Customer Ratings Distribution',
                            labels={'rating': 'Rating', 'count': 'Number of Feedbacks'},
                            color='rating',
                            color_continuous_scale='RdYlGn')
                fig.update_layout(xaxis_title='Rating', yaxis_title='Count')
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No rating distribution data available.")
            
            # Sentiment distribution (if available)
            sentiment_dist = summary.get('sentiment_distribution', {})
            if sentiment_dist:
                st.subheader("Sentiment Distribution")
                sentiment_df = pd.DataFrame([
                    {'sentiment': k, 'count': v}
                    for k, v in sentiment_dist.items()
                ])
                
                fig = px.pie(sentiment_df, 
                            names='sentiment', 
                            values='count',
                            title='Feedback Sentiment Analysis',
                            hole=0.3)
                st.plotly_chart(fig, use_container_width=True)
            
            # Feedback by service type
            st.subheader("Feedback by Service Type")
            by_service_df = service.get_feedback_by_service_type()
            
            if not by_service_df.empty:
                col1, col2 = st.columns(2)
                
                with col1:
                    fig = px.bar(by_service_df, 
                                x='work_type', 
                                y='avg_rating',
                                title='Average Rating by Service Type',
                                labels={'work_type': 'Service Type', 'avg_rating': 'Avg Rating'},
                                hover_data=['feedback_count'],
                                color='avg_rating',
                                color_continuous_scale='RdYlGn')
                    fig.update_layout(xaxis_title='Service Type', yaxis_title='Rating', yaxis_range=[0, 5])
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    st.dataframe(by_service_df[['work_type', 'avg_rating', 'feedback_count']], 
                               use_container_width=True)
            else:
                st.info("No service type feedback data available.")
            
            # Feedback trends
            st.subheader("Feedback Trends")
            trends_df = service.get_feedback_trends()
            
            if not trends_df.empty:
                # Create dual-axis chart
                fig = px.line(trends_df, 
                             x='month', 
                             y='avg_rating',
                             title='Monthly Feedback Trends',
                             labels={'month': 'Month', 'avg_rating': 'Avg Rating'},
                             markers=True)
                
                # Add feedback count as bar chart on secondary y-axis
                if 'feedback_count' in trends_df.columns:
                    fig.add_bar(x=trends_df['month'], 
                               y=trends_df['feedback_count'], 
                               name='Feedback Count',
                               yaxis='y2')
                    
                    fig.update_layout(
                        yaxis=dict(title='Average Rating'),
                        yaxis2=dict(title='Feedback Count', overlaying='y', side='right')
                    )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Not enough data for trend analysis.")
            
            st.divider()
            
            # Raw feedback viewer
            st.subheader("Customer Feedback Details")
            
            # Fetch filtered feedback
            feedback_df = db.get_customer_feedback(
                start_date=start_str,
                end_date=end_str,
                min_rating=min_rating,
                max_rating=max_rating
            )
            
            if not feedback_df.empty:
                st.write(f"Showing {len(feedback_df)} feedback entries")
                
                # Display feedback table
                display_cols = ['customer_name', 'vehicle_plate', 'feedback_date', 
                               'rating', 'comments', 'sentiment_label']
                available_cols = [col for col in display_cols if col in feedback_df.columns]
                
                st.dataframe(feedback_df[available_cols], use_container_width=True)
                
                # Expandable detailed view
                st.subheader("Detailed Feedback")
                for idx, row in feedback_df.iterrows():
                    rating_stars = "⭐" * int(row.get('rating', 0))
                    sentiment = row.get('sentiment_label', 'N/A')
                    
                    with st.expander(f"{rating_stars} - {row.get('customer_name', 'Unknown')} - {row.get('feedback_date', 'N/A')}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**Customer:** {row.get('customer_name', 'N/A')}")
                            st.write(f"**Vehicle:** {row.get('vehicle_plate', 'N/A')}")
                            st.write(f"**Date:** {row.get('feedback_date', 'N/A')}")
                        
                        with col2:
                            st.write(f"**Rating:** {row.get('rating', 0)} / 5")
                            st.write(f"**Sentiment:** {sentiment}")
                        
                        st.write("**Comments:**")
                        st.write(row.get('comments', 'No comments provided'))
            else:
                st.info("No feedback found for the selected filters.")
                
    except Exception as e:
        st.error(f"Error loading customer feedback: {e}")
        import traceback
        st.code(traceback.format_exc())
