import streamlit as st
from sqlalchemy import create_engine, URL, text


@st.cache_resource
def get_engine():
    config = st.secrets["database"]

    connection_string = (
        f"DRIVER={{{config['driver']}}};"
        f"SERVER={config['server']};"
        f"DATABASE={config['database']};"
        "Trusted_Connection=yes;"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )

    url = URL.create(
        "mssql+pyodbc",
        query={
            "odbc_connect": connection_string
        },
    )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
        fast_executemany=True,
    )


def test_connection():
    engine = get_engine()

    with engine.connect() as conn:
        return conn.execute(
            text("SELECT DB_NAME()")
        ).scalar_one()