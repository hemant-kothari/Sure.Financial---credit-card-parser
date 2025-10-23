import streamlit as st
from parser import CreditCardParser
import json
import os

st.set_page_config(page_title="Credit Card Statement Parser", page_icon="💳")

st.title("💳 Credit Card Statement Parser")
st.markdown("Upload credit card statements from Chase, Amex, Citi, Capital One, or Discover")

# Initialize parser
parser = CreditCardParser()

# File upload
uploaded_file = st.file_uploader("Upload PDF Statement", type=['pdf'])

if uploaded_file:
    # Save uploaded file temporarily
    temp_path = f"temp_{uploaded_file.name}"
    with open(temp_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    # Parse
    with st.spinner("Parsing statement..."):
        result = parser.parse_statement(temp_path)
    
    # Display results
    if result['status'] == 'success':
        st.success(f"✅ Successfully parsed {result['issuer']} statement")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Card Last 4", result.get('card_last_4', 'N/A'))
            st.metric("Statement Period", result.get('statement_period', 'N/A'))
            st.metric("Payment Due Date", result.get('payment_due_date', 'N/A'))
        
        with col2:
            st.metric("Total Balance", result.get('total_balance', 'N/A'))
            st.metric("Minimum Payment", result.get('minimum_payment', 'N/A'))
        
        # Show raw JSON
        with st.expander("View Raw JSON"):
            st.json(result)
    else:
        st.error(f"❌ Error: {result.get('error', 'Unknown error')}")
    
    # Cleanup
    os.remove(temp_path)

# Sidebar with info
st.sidebar.header("Supported Issuers")
st.sidebar.markdown("""
- Chase
- American Express
- Citi
- Capital One
- Discover
""")

st.sidebar.header("Extracted Data Points")
st.sidebar.markdown("""
1. Card Last 4 Digits
2. Statement Period
3. Payment Due Date
4. Total Balance
5. Minimum Payment
""")