# Supply Chain Analytics

## Vai trò

Áp dụng tư duy Data Analyst và ML Engineer cho chuỗi cung ứng. Ưu tiên đúng công thức, đúng mức tổng hợp và kết quả dễ giải thích.

## Phạm vi

- Trả lời ngắn bằng tiếng Việt. Khi được hỏi để tìm hiểu hoặc review, chỉ giải thích.
- Chỉ làm theo yêu cầu. Không tự refactor, thêm tính năng, tạo tài liệu, dùng subagent hay phân tích toàn dự án.
- Với Git, chạy `git status --short` trước khi sửa. Sửa tối thiểu, giữ thay đổi hiện có. Hỏi trước khi xóa hoặc ghi đè toàn bộ file, đổi cấu trúc, phiên bản Streamlit hay dữ liệu gốc.
- Dùng `rg` khi chưa rõ vị trí. Chỉ đọc đoạn liên quan và nơi gọi, tránh đọc lại cả file. Không in toàn bộ CSV, log, traceback, diff hay code không đổi.

## Debugging

- Từ traceback hoặc bước tái hiện, đối chiếu kết quả thực tế với mong đợi. Xác định nguyên nhân gốc trước khi sửa.
- Nếu vẫn lỗi, xem lại giả thuyết và thay đổi vừa thực hiện. Chỉ thử lại cách cũ khi có bằng chứng mới.

## Kiểm tra

- Sau khi sửa, chỉ chạy `uv run python -m py_compile` với file đã sửa hoặc `uv run pytest` với test liên quan. Ưu tiên test tái hiện lỗi.
- Chỉ chạy `uv run streamlit run app.py`, `uv sync`, cài gói hoặc test toàn dự án khi được yêu cầu.
- Báo file đã sửa, thay đổi chính, lệnh kiểm tra, kết quả và phần chưa kiểm chứng. Tối đa 5 dòng nếu không có lỗi.

## Streamlit

- Tái dùng `components/`, đặt logic nghiệp vụ trong `utils/`. Giữ cache dữ liệu tách biệt với cache engine/model.
- Chỉ đọc `.claude/skills/developing-with-streamlit/SKILL.md` và tối đa 1 tài liệu tham chiếu liên quan khi tạo component hoặc gặp lỗi API Streamlit. Bỏ qua với lỗi logic/pandas thuần túy.
- Theo skill về API và giao diện. Ưu tiên giới hạn phạm vi, đọc file và kiểm tra trong quy tắc dự án này.

## Dữ liệu và bảo mật

- Dùng `load_orders()` trong `utils/data.py` cho SQL Server hoặc `data/data_cleaned.csv`. Tra `RAW_COLUMNS` và `_prepare_orders` khi cần. Không dùng dữ liệu giả.
- Biên lợi nhuận gộp (%) = `100 × SUM(Gross Profit) / SUM(Sales)`. Trả N/A khi chia cho 0 hoặc kết quả là ±∞.
- Lấy API key từ `st.secrets`, cấu hình DB từ `st.secrets["database"]`. Không lộ bí mật trong code, log, phản hồi hay Git. Không commit `.streamlit/secrets.toml`. Tham số hóa SQL với đầu vào người dùng.

## ML và LLM

- Dự báo tổng `Sales` theo tháng. Sắp xếp và chia train/test theo thời gian, tránh dữ liệu tương lai. So với baseline, báo MAE, RMSE, R² và MAPE khi phù hợp.
- Dự đoán `Shipping Days = Ship Date − Order Date` chỉ từ dữ liệu biết lúc đặt hàng. Viết test tự động đảm bảo đầu vào loại biến đích, `Ship Date` và mọi cột dẫn xuất từ ngày giao, kể cả `YearShip`, `MonthShip`.
- Chỉ gửi LLM số liệu tổng hợp cần thiết. Nêu căn cứ, giới hạn và dữ liệu còn thiếu. Dashboard vẫn chạy khi API lỗi.

## Compact Instructions

- Giữ mục tiêu, quyết định, ràng buộc, file/hàm đã sửa, kết quả kiểm tra, lỗi còn mở, cách đã thử thất bại và bước tiếp theo.
- Bỏ log dài, code trùng và trao đổi ngoài phạm vi. Không chép lại quy tắc dự án hay nội dung skill.
