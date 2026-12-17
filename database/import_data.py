from pathlib import Path

import pandas as pd
from sqlalchemy import inspect, text

from database.connection import get_engine


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "data_cleaned.csv"
)

TABLE_NAME = "supply_chain_orders"
SCHEMA_NAME = "dbo"


def import_data(file_path=DATA_PATH, mode="append"):
    """Import dữ liệu CSV vào SQL Server."""

    if mode not in ("append", "replace"):
        raise ValueError("Mode phải là 'append' hoặc 'replace'.")

    # Kiểm tra file tồn tại
    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file: {file_path}")

    # Đọc toàn bộ dữ liệu CSV
    df = pd.read_csv(
        file_path,
        dtype={
            "Order ID": "string",
            "Customer ID": "string",
            "Product ID": "string",
            "Postal Code": "string",
        },
    )

    # Kiểm tra dữ liệu rỗng
    if df.empty:
        raise ValueError("File CSV không chứa dữ liệu.")

    # Chuyển đổi kiểu dữ liệu ngày tháng
    df["Order Date"] = pd.to_datetime(
        df["Order Date"],
        errors="raise"
    )

    df["Ship Date"] = pd.to_datetime(
        df["Ship Date"],
        errors="raise"
    )

    # Kết nối SQL Server
    engine = get_engine()

    with engine.begin() as conn:

        table_exists = inspect(conn).has_table(
            TABLE_NAME,
            schema=SCHEMA_NAME,
        )

        if table_exists:

            # Kiểm tra cấu trúc cột
            db_columns = {
                column["name"]
                for column in inspect(conn).get_columns(
                    TABLE_NAME,
                    schema=SCHEMA_NAME,
                )
            }

            if set(df.columns) != db_columns:
                raise ValueError(
                    "Cấu trúc CSV không khớp với bảng SQL Server."
                )

            # Xóa dữ liệu cũ nếu chọn Replace
            if mode == "replace":
                conn.execute(
                    text(
                        "DELETE FROM dbo.supply_chain_orders"
                    )
                )

        # Import toàn bộ dữ liệu
        df.to_sql(
            name=TABLE_NAME,
            con=conn,
            schema=SCHEMA_NAME,
            if_exists="append",
            index=False,
            chunksize=1000,
        )

    print(f"Imported {len(df):,} rows successfully!")
    print(f"Table: {SCHEMA_NAME}.{TABLE_NAME}")
    print(f"Mode: {mode}")


if __name__ == "__main__":
    import_data(mode="replace")