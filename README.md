# Supply Chain Analytics & Demand Forecasting

## Hướng dẫn cài đặt và chạy ứng dụng


### 1. Cài đặt uv (nếu chưa có)

```bash
pip install uv
```

Kiểm tra cài đặt:

```bash
uv --version
```

### 2. Đồng bộ môi trường và thư viện

```bash
uv sync
```
### 3. import data
```bash 
uv run python -m database.import_data
```

### 4. Khởi chạy ứng dụng
```bash
uv run streamlit run main.py
```