# Nhật ký quyết định

File này ghi **vì sao** mọi con số trong project có giá trị như hiện tại.
Code nói *cái gì*, file này nói *vì sao*. Khi thêm hằng số mới hoặc đổi
hướng, thêm một mục vào đây kèm ngày và bằng chứng.

Dán file này vào đầu một cuộc trò chuyện mới để khôi phục ngữ cảnh.

---

## Trạng thái (2026-12-19)

| file | tình trạng |
|---|---|
| `src/capture.py` | chạy được — `open_camera()` khoá camera, vòng lặp, đo FPS |
| `src/config.py` | có hằng số kèm ghi chú nguồn gốc |
| `tools/check_camera.py` | xong |
| `tools/snapshot.py` | xong — có nhãn điều kiện, không ghi đè |
| `src/detect_face.py` `classify_color.py` `vote.py` `solve.py` | rỗng |
| `eval/*.py` `README.md` | rỗng |

---

## Đã đo được

### Backend camera — DSHOW

Đo 2026-12-06 bằng `tools/check_camera.py`:

| backend | tắt được AUTO_WB |
|---|---|
| DSHOW | có (`set` → True, đọc lại 0.0) |
| MSMF | không (`set` → False, đọc lại −1.0) |
| ANY | không (`set` → False, đọc lại −1.0) |

Khoá cân bằng trắng là bắt buộc với bài toán phân loại màu → dùng DSHOW.

### Phơi sáng

Khoá được. `AUTO_EXPOSURE = 0.25` có hiệu lực (độ sáng đổi theo `EXPOSURE`),
nhưng `cap.get()` đọc lại ra −1.0 — driver không cho đọc, chỉ xác minh được
bằng ảnh.

`EXPOSURE` −1, −2, −3 cho cùng kết quả: kịch trần thời gian phơi, bị chặn
bởi 30 fps.

### gain — driver từ chối

Mọi giá trị 0–255 đều trả `False` và ảnh không đổi. Núm có tác dụng để
chỉnh độ sáng là `CAP_PROP_BRIGHTNESS`.

### BRIGHTNESS = 128

Quét 2026-12-08 dưới đèn LED trắng, đèn trần tắt:

| BRIGHTNESS | S trung bình | V ô trắng | pixel ≥250 | Hue đỏ–cam |
|---|---|---|---|---|
| **128** | **161** | **222** | **0,32%** | 16 |
| 144 | 143 | 239 | 1,20% | 17 |
| 160 | 139 | 254 | 4,62% | 15 |

Tiêu chí: loại nếu pixel cháy ≥1% hoặc V thấp nhất <80; trong số còn lại
chọn S trung bình cao nhất.

Lưu ý: ô trắng ở b160 cho S = 62, **thấp hơn** b128 (S = 76). Trông như cân
bằng trắng tốt hơn, nhưng thực ra nó bị cháy sáng — pixel cháy bị kẹp về
cùng giá trị nên trung tính giả tạo. Độ ám màu thật là 76.

### Tính lặp lại — đạt

Hai lần chụp cách nhau vài phút, cùng bố trí: lệch tối đa **4 đơn vị** trên
cả 9 ô và cả ba kênh HSV. Độ sáng toàn ảnh 127,1 so với 125,0.

### Hiệu năng — baseline 2026-12-06

```
loop  30.0 fps    <- camera chan, cap.read() blocking
proc  ~0 ms       <- pipeline con rong
ngan sach 33.3 ms moi khung, con nguyen
```

---

## Phát hiện kỹ thuật

### Ánh sáng quan trọng hơn thuật toán

Đổi đèn trần vàng → đèn LED trắng:

```
den vang (12-06):  do H=1    cam H=6    -> cach  5   | V thap nhat 57
den trang (12-08): do H=170  cam H=7    -> cach 15   | V thap nhat 134
```

Cặp màu khó nhất cải thiện **ba lần**, không viết dòng code nào. Trong thị
giác máy, cải thiện điều kiện thu ảnh thường rẻ hơn cải thiện thuật toán —
đó cũng là lý do dây chuyền công nghiệp khống chế ánh sáng thay vì bù trừ.

### BRIGHTNESS là phép cộng, không phải phép nhân

`S = (max − min) / max`. Nhân cả ba kênh với cùng hệ số (đèn sáng gấp đôi)
thì S giữ nguyên — đó là lý do HSV hữu ích. Nhưng `CAP_PROP_BRIGHTNESS`
**cộng** một hằng số, làm `min` tăng, mẫu số to ra, S tụt:

```
goc:      B=49   G=75   R=173  -> S = 124/173 = 0.72
cong 60:  B=109  G=135  R=233  -> S = 124/233 = 0.53
```

Giải thích được bảng đo 12-06: S trung bình 168 → 78 → 76 → 63 khi
BRIGHTNESS đi từ 160 lên 255.

Cùng cơ chế với sương mù, tán xạ trong ống kính, phản chiếu trên nhựa bóng:
tất cả đều cộng thêm ánh sáng trắng và làm nhạt màu.

### Hue là vòng tròn — lỗi im lặng

Đỏ nằm ở H ≈ 170, sát mép thang 0–179. OpenCV lưu 0–359° thành 0–179 (chia
đôi để vừa một byte), và 179 kề 0.

`if H < 10: return "do"` sẽ **im lặng phân loại sai** toàn bộ ô đỏ khi chúng
rơi về phía 170. Không exception, chỉ sai kết quả.

Giải pháp: hàm khoảng cách vòng, rồi gán nhãn theo tham chiếu gần nhất. Đỏ
không còn là trường hợp đặc biệt.

```python
def circular_distance(h1, h2):
    d = abs(h1 - h2)
    return min(d, 180 - d)
```

### Thang HSV đổi theo dtype

```
uint8   : H 0-179, S 0-255, V 0-255
float32 : H 0-360, S 0-1,   V 0-1
```

Cùng hàm `cv2.cvtColor`. Chia ảnh cho 255 để sang float là làm sai mọi
ngưỡng viết cho uint8. `matplotlib` và `skimage` dùng thang 0–1 — copy ngưỡng
từ ví dụ của chúng sang OpenCV là lỗi phổ biến.

→ Ghi rõ thang cạnh mọi ngưỡng màu trong `config.py`.

### Giới hạn của HSV

HSV tách màu khỏi **cường độ** ánh sáng, nhưng không tách khỏi **màu** của
ánh sáng, và sụp đổ ở hai đầu thang V:

- V thấp → H nhiễu loạn (ô xanh V=57 hôm 12-06)
- V bão hoà → mất hẳn thông tin màu (ô trắng V=254 hôm 12-08)
- S phụ thuộc màu nguồn sáng: ô trắng S=97 dưới đèn vàng, S=76 dưới LED trắng

Ba giới hạn này là lý do tồn tại của: cố định đèn, tránh cháy sáng, cân bằng
trắng.

### S của ô trắng = thước đo độ ám màu

Ô trắng lẽ ra S = 0. Đo được S = 76 (30%) → chênh 66 mức giữa kênh lớn nhất
và nhỏ nhất. H = 112 cho biết kênh trội là B → ánh sáng ngả xanh lạnh, đúng
đặc tính LED trắng.

→ Tiêu chí quét `WB_TEMPERATURE`: chọn giá trị làm S của ô trắng nhỏ nhất.

---

## Quyết định thiết kế

| quyết định | lý do |
|---|---|
| 2D, không deep learning | bài toán giải được bằng xử lý ảnh cổ điển; chọn đúng công cụ là điểm cộng |
| Homography nắn phẳng mặt khối | cần cho việc **lấy mẫu đáng tin**, không phải để đẹp |
| Hoãn 3D (solvePnP, đa mặt) | cần hiệu chuẩn camera + nhãn chuẩn tư thế khó gán tay → làm yếu trục đo đạc |
| Mũi tên AR bằng homography nghịch đảo | được hiệu ứng thị giác, không cần hiệu chuẩn |
| Khống chế ánh sáng, không ước lượng | rẻ hơn, ổn định hơn, và là cách làm công nghiệp |
| Một nguồn sáng duy nhất khi thu bộ chuẩn | hai nguồn khác nhiệt độ màu thì một phép cân bằng trắng không sửa được |
| Đặc trưng bất biến (tỉ lệ giữa kênh) | triệt tiêu hệ số nhân khi đèn sáng tối |

### Vì sao homography thay cho dò 9 ô riêng lẻ

| | dò từng ô | homography |
|---|---|---|
| đi tìm | 9 ô vuông rời | 4 góc mặt khối |
| thứ tự ô | tự sắp bằng toạ độ → sai khi nghiêng | đúng theo cấu trúc |
| hỏng một ô | mất cả mặt | vẫn lấy mẫu được |
| vùng lấy mẫu | boundingRect ôm cả viền đen | phần giữa ô, kiểm soát được |

Xác suất hỏng nhân lên: mỗi ô đúng 97% thì cả chín chỉ còn 76%.

Cái giá: sai số dồn vào 4 góc, và cần thấy trọn mặt khối.

---

## Nguyên tắc làm việc

1. **Ghi nguồn gốc cạnh mọi hằng số.** Phân biệt số đã đo với số phỏng đoán.
   Hai loại trông giống hệt nhau khi đã nằm trong file.
2. **Chốt tiêu chí đánh giá trước khi xem kết quả.**
3. **Báo cáo cả trường hợp tệ nhất**, không chỉ trung bình. Một hệ 95% trung
   bình nhưng 60% ở `backlit` khác hẳn một hệ 92% đều khắp.
4. **Đặt tường minh mọi tham số camera ở đầu mỗi lần chạy.** Driver giữ lại
   giá trị từ lần chạy trước — không có "mặc định".
5. **Tiêu chí cuối cùng là độ chính xác phân loại trên bộ test.** S trung
   bình, khoảng cách Hue chỉ là biến thay thế tạm thời.
6. **Lớp phủ trực quan để tìm giả thuyết, bộ test để kiểm chứng.** Chỉnh
   ngưỡng trong lúc nhìn video là đánh giá bằng cảm giác.

### Tra tài liệu (2026-12-08)

- **Tránh pixel cháy: có cơ sở.** Bão hoà ở một kênh làm thay đổi tương quan
  giữa các giá trị RGB. Bộ dữ liệu SFU còn cố ý chụp thiếu sáng với cảnh có
  vệt sáng gương. Thà thiếu sáng còn hơn cháy sáng.
- **Đo khoảng cách màu: nên dùng ΔE₀₀ trong CIELAB**, không phải khoảng cách
  Hue. HSV không đồng đều về cảm nhận, nên 15 đơn vị Hue ở vùng đỏ không so
  sánh được với 15 đơn vị ở vùng xanh. `cv2.COLOR_BGR2LAB`.
- **Ngưỡng `V_min > 80`: không có cơ sở.** Phải tự đo: chụp cùng một ô ở
  nhiều mức phơi sáng, xem độ lệch chuẩn của H bắt đầu tăng từ V bao nhiêu.
- Tài liệu color constancy đo **sai số góc** giữa nguồn sáng ước lượng và
  thật, báo cáo trung bình / trung vị / 25% tệ nhất. Đó là bài toán khác,
  nhưng cách báo cáo thì đáng mượn.

---

## Điều kiện ánh sáng cho bộ test

| nhãn | điều kiện |
|---|---|
| `led_white` | chỉ đèn bàn LED trắng — bố trí chuẩn |
| `ceiling_warm` | chỉ đèn trần vàng |
| `mixed` | cả hai — trường hợp khó nhất |
| `daylight` | ban ngày cạnh cửa sổ, không nắng trực tiếp |
| `backlit` | nguồn sáng phía sau khối |

Tên mô tả **nguồn sáng**, không mô tả độ sáng — nhiệt độ màu mới là thứ gây
ra vấn đề.

Bố trí vật lý: đèn chếch ~45° từ trên trước (không chiếu thẳng, tránh loá
gương), khối đặt trên giá cố định, camera không xê dịch.

---

## Việc đang dở

1. [ ] Sửa `config.py`: `BRIGHTNESS = 128` + cập nhật ghi chú nguồn gốc
2. [ ] Viết `sample_cells(img, corners)` — bấm 4 góc, homography, lấy mẫu
       phần giữa mỗi ô. **Chặn mọi bước sau.**
3. [ ] Quét `WB_TEMPERATURE`, chọn theo S ô trắng nhỏ nhất, xoá dấu
       `!!! CHUA KIEM CHUNG !!!` trong `config.py`
4. [ ] Thu dữ liệu 5 điều kiện sáng (~30 ảnh mặt = 270 ô)
5. [ ] Nhìn phân bố đặc trưng theo nhãn **trước khi** viết bộ phân loại
6. [ ] `eval_color.py` → baseline đầu tiên, ghi vào `eval/results/`
7. [ ] Chụp ảnh bố trí vật lý bằng điện thoại, để vào repo
8. [ ] Tự đo ngưỡng V tối thiểu để H còn ổn định

## Chương sách cần cho bước tiếp theo

Ch 8 (biến đổi hình học), Ch 9 (warping), Ch 24 (hình học xạ ảnh,
homography) — cho bước 2.
Ch 18.3 (không gian màu, HSV), Ch 19 (k-means trên dữ liệu màu) — cho bước 5.
