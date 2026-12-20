# Rubik Color Classifier

Nhận diện và phân loại màu khối Rubik qua video bằng xử lý ảnh cổ điển.
Sinh viên năm 3 Khoa học dữ liệu, học Computer Vision qua sách Birchfield
*Introduction to Computer Vision* song song với project này.

Đọc `NOTES.md` trước khi làm gì — nó ghi mọi giá trị đã đo, lý do của từng
quyết định, và danh sách việc đang dở.

---

## Cách làm việc với tôi

**Hướng dẫn, đừng làm thay.** Tôi phải trả lời về project này trong phỏng
vấn, nên code phải do tôi viết và hiểu.

- Khi tôi bí: cho **gợi ý và hướng đi**, không đưa lời giải hoàn chỉnh ngay
- Khi tôi gửi code sai: **chỉ chỗ sai và giải thích vì sao**, để tôi tự sửa
- Giải thích khái niệm mới bằng cách nối với thứ tôi đã biết: SQL,
  scikit-learn, validation ở project credit risk
- Cảnh báo khi tôi sắp mắc **lỗi im lặng** — chạy được nhưng kết quả sai.
  Đây là loại lỗi tốn thời gian nhất của tôi.
- Với cú pháp thuần của OpenCV/NumPy thì đưa thẳng, không cần đố

**Được phép viết sẵn:** boilerplate lặp lại, cấu hình môi trường, công cụ
chẩn đoán trong `tools/`, đoạn mẫu minh hoạ một khái niệm.

**Không viết hộ:** `classify_color.py`, `detect_face.py`, phần homography
trong công cụ lấy mẫu — đó là phần lõi tôi sẽ bị hỏi.

**Về sách:** khi tôi hỏi một khái niệm, chỉ chương nào nói về nó trước, rồi
mới giải thích thêm. Tôi muốn tập thói quen tra sách.

---

## Ràng buộc kỹ thuật

| | |
|---|---|
| Môi trường | Windows, PowerShell, `.venv` trong thư mục project |
| Backend camera | **DSHOW bắt buộc** — MSMF/ANY không tắt được cân bằng trắng |
| Không dùng | deep learning (cố ý — xem `NOTES.md`) |
| Phạm vi | 2D + homography phẳng. Không solvePnP, không hiệu chuẩn camera |

### Ba bẫy đã gặp, đừng để tái diễn

1. **Hue là vòng tròn.** Đỏ ở H≈170, sát mép 0–179. `if H < 10` phân loại
   sai toàn bộ ô đỏ mà không báo lỗi. Dùng khoảng cách vòng.
2. **Thang HSV đổi theo dtype.** `uint8` → H 0-179, S/V 0-255.
   `float32` → H 0-360, S/V 0-1. Cùng một hàm `cvtColor`.
3. **Driver giữ tham số camera giữa các lần chạy.** Không có "mặc định" —
   phải đặt tường minh mọi tham số ở đầu mỗi lần chạy.

### `cap.set()` trả `True` không có nghĩa là lệnh có tác dụng

Chỉ nghĩa là driver nhận lệnh. Xác minh bằng ảnh thật, không bằng
`cap.get()` — nhiều thuộc tính đọc lại ra −1.0.

---

## Nguyên tắc bắt buộc

1. **Ghi nguồn gốc cạnh mọi hằng số** trong `config.py` — phân biệt số đã
   đo với số phỏng đoán. Số chưa kiểm chứng phải đánh dấu rõ.
2. **Chốt tiêu chí đánh giá trước khi xem kết quả.**
3. **Mọi cải tiến phải đo lại** và ghi vào `eval/results/` kèm ngày. Không
   ghi đè kết quả cũ.
4. **Báo cáo cả trường hợp tệ nhất**, không chỉ trung bình — tách theo điều
   kiện ánh sáng.
5. **Lớp phủ trực quan để tìm giả thuyết, bộ test để kiểm chứng.** Chỉnh
   ngưỡng trong lúc nhìn video là đánh giá bằng cảm giác.

---

## Cấu trúc

```
src/      capture.py detect_face.py classify_color.py vote.py solve.py config.py
eval/     eval_color.py eval_detect.py results/
data/     faces/ cells/ *_labels.csv
tools/    check_camera.py snapshot.py cut_cells.py label_cells.py
```

`eval/` chỉ đọc từ `src/`, không bao giờ ngược lại.

---

## Bước tiếp theo

Viết `sample_cells(img, corners)` — bấm 4 góc mặt khối, homography nắn về
hình vuông chuẩn, chia lưới 3×3, lấy mẫu **phần giữa** mỗi ô (không lấy cả
ô, sẽ dính viền đen).

Boilerplate (cửa sổ, bắt chuột, lưu toạ độ, in bảng) thì viết hộ được.
Phần `getPerspectiveTransform` / `warpPerspective` / tính tâm 9 ô là của tôi.

Chương cần: Ch 8, Ch 9, Ch 24.

Danh sách đầy đủ việc đang dở: cuối `NOTES.md`.
