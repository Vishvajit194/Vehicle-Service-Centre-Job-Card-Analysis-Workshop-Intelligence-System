"""
Job Cards page - displays and filters repair orders with detailed views.
"""

import streamlit as st
from datetime import datetime, timedelta
from backend.database.queries import DatabaseQueries
from backend.utils.export_utils import create_download_link

def render():
    """Main render function for the job cards page."""
    st.title("📋 Job Cards")
    
    # Initialize database queries
    db = DatabaseQueries()
    
    # Sidebar filters
    st.sidebar.subheader("Filters")
    
    # Date range
    default_end = datetime.now().date()
    default_start = default_end - timedelta(days=30)
    start_date = st.sidebar.date_input('Start Date', value=default_start, key='job_cards_start')
    end_date = st.sidebar.date_input('End Date', value=default_end, key='job_cards_end')
    
    # Status filter
    status_filter = st.sidebar.selectbox('Status', ['All', 'Open', 'Closed'])
    
    # Work type filter
    try:
        work_types = db.get_work_types()
        work_type_options = ['All'] + work_types
        work_type_filter = st.sidebar.selectbox('Work Type', work_type_options)
    except:
        work_type_filter = 'All'
    
    # Technician filter
    try:
        mechanics = db.get_mechanics()
        mechanic_names = ['All'] + [f"{m['first_name']} {m['last_name']}" for m in mechanics]
        mechanic_filter = st.sidebar.selectbox('Technician', mechanic_names)
    except:
        mechanic_filter = 'All'
    
    try:
        with st.spinner('Loading job cards...'):
            # Fetch repair orders
            start_str = str(start_date)
            end_str = str(end_date)
            
            # Get all repair orders (no status parameter)
            df = db.get_repair_orders(start_date=start_str, end_date=end_str)
            
            # Apply filters
            if status_filter == 'Open':
                df = df[df['closed_on'].isna()]
            elif status_filter == 'Closed':
                df = df[df['closed_on'].notna()]
            
            if work_type_filter != 'All':
                df = df[df['work_type'] == work_type_filter]
            
            if mechanic_filter != 'All':
                df = df[df['mechanic_name'] == mechanic_filter]
            
            # Display summary
            st.subheader(f"Job Cards Summary ({len(df)} records)")
            
            if not df.empty:
                # Display main table
                display_cols = ['id', 'opened_on', 'closed_on', 'work_type', 
                               'vehicle_plate', 'customer_name', 'mechanic_name', 
                               'labour_hours', 'labour_charge']
                available_cols = [col for col in display_cols if col in df.columns]
                st.dataframe(df[available_cols], use_container_width=True)
                
                # Download button
                csv_bytes = create_download_link(df, 'job_cards.csv', 'csv')
                if csv_bytes:
                    st.download_button(
                        label='📥 Download CSV',
                        data=csv_bytes,
                        file_name='job_cards.csv',
                        mime='text/csv'
                    )
                
                # Detailed view section
                st.subheader("Detailed View")
                st.info("Click on a job card to view details")
                
                # Show expandable details for each job card
                for idx, row in df.iterrows():
                    with st.expander(f"Job Card #{row['id']} - {row['vehicle_plate']} - {row['work_type']}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write("**Job Card Information**")
                            st.write(f"ID: {row['id']}")
                            st.write(f"Status: {'Open' if pd.isna(row['closed_on']) else 'Closed'}")
                            st.write(f"Opened: {row['opened_on']}")
                            st.write(f"Closed: {row['closed_on'] if not pd.isna(row['closed_on']) else 'N/A'}")
                            st.write(f"Work Type: {row['work_type']}")
                        
                        with col2:
                            st.write("**Customer & Vehicle**")
                            st.write(f"Customer: {row.get('customer_name', 'N/A')}")
                            st.write(f"Vehicle: {row['vehicle_plate']}")
                            st.write(f"Technician: {row['mechanic_name']}")
                            st.write(f"Labour Hours: {row.get('labour_hours', 0):.2f}")
                            st.write(f"Labour Charge: ₹{row.get('labour_charge', 0):,.2f}")
                        
                        # Fetch related data
                        try:
                            # Parts used
                            parts = db.get_order_parts(row['id'])
                            if not parts.empty:
                                st.write("**Parts Used**")
                                st.dataframe(parts, use_container_width=True)
                            
                            # Labour entries
                            labour = db.get_labour_entries(row['id'])
                            if not labour.empty:
                                st.write("**Labour Entries**")
                                st.dataframe(labour, use_container_width=True)
                            
                            # Invoice details
                            invoice = db.get_invoices(row['id'])
                            if not invoice.empty:
                                st.write("**Invoice**")
                                st.dataframe(invoice, use_container_width=True)
                        except Exception as e:
                            st.warning(f"Could not load detailed data: {e}")
            else:
                st.info("No job cards found for the selected filters.")
                
    except Exception as e:
        st.error(f"Error loading job cards: {e}")
        import traceback
        st.code(traceback.format_exc())

# Import pandas for isna check
import pandas as pd
