# Project Instructions

## Project overview

Đây là đồ án tốt nghiệp với đề tài:

"Phân tích dữ liệu vận hành và lợi nhuận nhằm tối ưu hóa chi phí từ nhà máy đến khách hàng."

Ứng dụng là Supply Chain Analytics Dashboard, được xây dựng bằng Python và Streamlit.

Mục tiêu:

- Phân tích doanh thu, chi phí và lợi nhuận.
- Phân tích sản phẩm, nhà máy, khu vực và logistics.
- Dự báo doanh thu theo tháng.
- Dự đoán số ngày từ Order Date đến Ship Date.
- Tích hợp LLM để tạo insight và hỗ trợ hỏi đáp.

## Current entry point

Entry point chính:

```bash
uv run streamlit run app.py
```

Không sử dụng `main.py`. File `main.py` đã được thay thế bởi `app.py`.

## Tech stack

- Python
- Streamlit
- Pandas
- NumPy
- Plotly hoặc Streamlit chart APIs
- SQLAlchemy
- pyodbc
- SQL Server
- scikit-learn
- joblib
- uv để quản lý môi trường

## Current project structure

```text
app.py
pages/
components/
utils/
database/
data/
assets/
.streamlit/
```

Giữ cấu trúc hiện tại nếu không có lý do rõ ràng để refactor.

## Streamlit instructions

Skill `.claude/skills/developing-with-streamlit/SKILL.md` là hướng dẫn bắt buộc cho mọi thay đổi liên quan đến Streamlit.

Trước khi sửa Streamlit:

1. Đọc SKILL.md.
2. Xác định reference phù hợp trong `.claude/skills/developing-with-streamlit/references/`.
3. Đọc reference đó trước khi chỉnh sửa.
4. Kiểm tra ứng dụng sau khi sửa.

Tuân thủ các quy tắc trong skill, bao gồm:

- Không dùng `use_container_width`.
- Ưu tiên API native của Streamlit.
- Dùng `st.cache_data` cho dữ liệu.
- Dùng `st.cache_resource` cho engine database và model.
- Dùng `st.secrets` cho credential.
- Không hard-code secret.
- Dùng `alt=` cho chart và data display khi API hỗ trợ.
- Giữ widget key duy nhất.
- Không đưa logic nghiệp vụ lớn trực tiếp vào page.
- Không tự ý đổi phiên bản Streamlit hoặc cấu trúc lớn nếu chưa được yêu cầu.

## Data source

Dataset chính:

```text
data/data_cleaned.csv
```

Không sử dụng dữ liệu giả trong kết quả cuối cùng của dashboard.

Hàm `demo_orders()` trong `utils/data.py` hiện là dữ liệu minh họa. Chỉ giữ lại nếu cần cho demo hoặc fallback rõ ràng. Khi xây dựng chức năng phân tích thật, phải đọc dữ liệu CSV đã xử lý hoặc truy vấn SQL Server.

Các nhóm cột chính:

- Order ID
- Order Date
- Ship Date
- Ship Mode
- Customer ID
- Country/Region
- City
- State/Province
- Postal Code
- Division
- Region
- Product ID
- Product Name
- Sales
- Units
- Gross Profit
- Cost
- YearOrder
- YearShip
- MonthOrder
- MonthShip
- coordinates
- Factory
- coordinates_factory
- osrm_distance

## Derived features

Các biến dẫn xuất cần sử dụng thống nhất:

- Shipping Days = Ship Date - Order Date
- Profit Margin = Gross Profit / Sales
- Sales per Unit = Sales / Units
- Cost per Unit = Cost / Units
- Profit per Unit = Gross Profit / Units
- YearMonth từ Order Date
- Distance Group từ osrm_distance

Phải xử lý trường hợp mẫu số bằng 0. Không để lại `inf` hoặc `-inf`.

## Machine Learning rule

### Revenue forecasting

- Aggregate Sales theo tháng.
- Sắp xếp dữ liệu theo thời gian.
- Dùng time-based train/test split.
- Không dùng random split cho forecast theo thời gian.
- Có baseline để so sánh.
- Báo cáo MAE, RMSE, R2 và MAPE nếu phù hợp.

### Shipping Days prediction

Shipping Days là số ngày từ Order Date đến Ship Date.

Không được dùng các biến sau làm feature:

- Ship Date
- YearShip
- MonthShip
- Shipping Days
- Bất kỳ biến nào được tính trực tiếp từ Ship Date

Lý do: tránh data leakage.

Có thể sử dụng các biến có sẵn tại thời điểm Order Date, chẳng hạn:

- Ship Mode
- Region
- Factory
- Division
- Product
- Units
- Sales
- Cost
- Gross Profit
- osrm_distance
- MonthOrder
- YearOrder

Phải có kiểm tra tự động để phát hiện data leakage.

## Database

Database connection hiện sử dụng:

```python
st.secrets["database"]
```

Không chuyển sang credential hard-code.

Không commit:

```text
.streamlit/secrets.toml
```

Các query có dữ liệu do người dùng lựa chọn phải dùng parameter binding.

## LLM

Khi tích hợp LLM:

- Đọc API key từ `st.secrets`.
- Không gửi toàn bộ CSV vào LLM.
- Chỉ gửi KPI, aggregate hoặc dữ liệu cần thiết.
- Không cho LLM tự bịa số liệu.
- Insight phải có bằng chứng.
- Nêu rõ giới hạn của kết quả.
- Nếu API lỗi, dashboard vẫn phải chạy.
- Nếu dữ liệu không đủ, phải trả lời rằng không đủ dữ liệu.

## Development rules

Trước khi sửa code:

1. Đọc các file liên quan.
2. Kiểm tra trạng thái git.
3. Không xóa hoặc ghi đè file nếu chưa giải thích.
4. Ưu tiên thay đổi nhỏ, có thể kiểm tra.
5. Không sửa dữ liệu gốc nếu không được yêu cầu.
6. Sau khi sửa, chạy syntax check hoặc test phù hợp.
7. Khi có thể, chạy Streamlit smoke test.
8. Báo cáo rõ file nào đã thay đổi và cách kiểm tra.

## Current known issues

- README đang ghi chạy `main.py`; lệnh đúng là `uv run streamlit run app.py`.
- `utils/data.py` hiện tạo dữ liệu giả bằng `demo_orders()`.
- Một số page mới chỉ có header, chưa có nội dung phân tích thật.
- Dashboard cần được kết nối dần với `data/data_cleaned.csv` hoặc SQL Server.