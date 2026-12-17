import streamlit as st
from database.connection import test_connection

st.title("SQL Server Connection Test")

try:
    database_name = test_connection()

    st.success("Kết nối SQL Server thành công!")
    st.write("Database:", database_name)

except Exception as e:
    st.error("Kết nối SQL Server thất bại!")
    st.code(str(e))