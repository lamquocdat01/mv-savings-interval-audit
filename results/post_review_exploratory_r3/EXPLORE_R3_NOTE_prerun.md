# EXPLORE_R3_NOTE — N01: độ nhạy theo mô hình baseline (exploratory, post-review, second round)
- **Ngày:** 01-12-2026. Lý do: bản đánh giá bên ngoài (anh Đạt gửi 01-12-2026) nêu lỗ hổng "một mô hình ngày, không biến lịch".
- **Mã:** `code\p3d_core.py`, `code\p3d_explore.py`. **Đầu ra:** `P3\explore_r3\model_sens.csv`, `model_sens_by_site.csv`.
- **Dữ liệu:** chỉ 714 toà của 9 site khám phá (raw × L2), hai chiều 2016 → 2017 và 2017 → 2016. Mỗi lần đọc dữ liệu kiểm `assert_kham_pha` và ghi `read_log.jsonl`. **Không mở Bull, Gator, Lamb hay nửa giữ kín UCI.**
- **Nhãn:** mọi kết quả ở đây là *exploratory, post-review (second round)*.

## A. Đặc tả — ghi TRƯỚC khi chạy (chưa fit mô hình nào dưới đây)
Không đổi đặc tả, ngưỡng, tập con hay kỳ sau khi thấy số. Phép nào không chạy được: ghi lý do, không thay bằng phép khác.

### A1. Quy ước chung
- **Toà, ngày:** 714 cột của `_data\N01\p1_daily_raw_L2.parquet`. Ngày hợp lệ = ngày có giá trị trong file đó (đủ 24 giờ sau L2) và có nhiệt độ ngày. Kỳ báo cáo 3, 6, 12 tháng từ 01-01 (12 tháng là chính). Baseline = năm còn lại, trọn năm.
- **Mô hình tham chiếu (M0):** mô hình chính của bài; không fit lại. Dòng M0 tóm tắt lại từ `_data\N01\p1_intervals_raw_L2.csv` bằng đúng mã tóm tắt dùng cho M-CAL/M-TOWT.
- **Tỉ lệ:** Wilson 95 %. Score = |c|/h; z = Ŝ/(h/q). q̂ = phần tử thứ ⌈(n+1)·0,95⌉ (như P1/P2). Mức claim được = q̂·h/E_actual·100.
- **LOSO theo site (như phép 1 của R2):** với mỗi site s, q̂ học trên 8 site còn lại (cùng mô hình, phương pháp, chiều, 12 tháng) rồi áp vào s. Báo coverage sau phóng gộp 9 site (k/n + Wilson), dải min–max theo site, trung vị và tứ phân vị mức claim được (dùng q̂ LOSO). Thêm q̂ gộp trên cả 714 toà và mức claim được tương ứng.
- **Seed:** 20261202. Toà fit lỗi: ghi lỗi, loại khỏi tóm tắt của mô hình đó, báo số lỗi.

### A2. M-CAL — mô hình ngày có lịch
- Như mô hình chính (lưới θ 0,5 °C, cấu trúc HC/H/C/N chọn theo BIC, `MIN_HINGE_DAYS` = 10), phần cố định thêm:
  - 7 hệ số ngày trong tuần (như cũ);
  - 1 biến ngày lễ công (1 nếu là ngày lễ của quốc gia site; bỏ cột nếu baseline không có ngày lễ hợp lệ nào);
  - 11 biến tháng (tháng 1 làm mốc), đại diện lịch học kỳ.
- Số tham số p = số cột cố định + số θ (cùng quy ước như mô hình chính).
- **Lịch ngày lễ** (gói `holidays` 0.109; quốc gia xác định từ metadata BDG2: lat/lng, nếu thiếu thì timezone):

| Site | Lịch | Căn cứ |
|---|---|---|
| Bear, Fox, Hog, Peacock, Rat | US federal (`US`) | lat/lng ở Mỹ |
| Eagle | US federal | lat/lng trống; timezone US/Eastern |
| Moose | Canada, Ontario (`CA`, `ON`) | lat/lng 45,42 / −75,70 (Ottawa), dù timezone ghi US/Eastern |
| Robin | Anh, England (`GB`, `ENG`) | lat/lng London |
| Wolf | Ireland (`IE`) | timezone Europe/Dublin; lng ghi +6,26 (có vẻ sai dấu so với Dublin −6,26) |

- **Ba phương pháp khoảng:** ASH (công thức đang dùng, σ bậc tự do n − p, t(n − p)); NW (`nw_var_total`, L = ⌊n^¼⌋, t(n − số cột)); BAY (AR(1)-1 + Laplace của Gondian, tổng quát hoá cho phần cố định mới, cùng prior: phẳng cho hệ số, 1/σ, prior θ như cũ; 10.000 mẫu).
- Kiểm cài đặt trước khi chạy M-CAL: hàm BAY tổng quát với phần cố định chỉ gồm 7 biến ngày phải cho cùng kết quả với `s0_core.bayes_fit` (sai khác κ ≤ 1e-6 tương đối) trên 3 toà khám phá.

### A3. M-TOWT — mô hình giờ time-of-week-and-temperature
Theo mô tả TOWT trong Touzani et al. 2019 (d.152–167):
- **Dữ liệu giờ:** `raw_khampha.parquet`, áp L2 (che đoạn hằng > 24 h, số 0, số âm; nội suy khoảng trống ≤ 2 h), tức chuỗi giờ đứng sau `p1_daily_raw_L2`. Chỉ dùng giờ thuộc ngày hợp lệ (A1), nên tổng kỳ báo cáo cùng tập ngày với M0.
- **Nhiệt độ giờ:** `weather.csv` (giờ địa phương; đỉnh nhiệt 14–16 h đã kiểm), bỏ timestamp trùng, nội suy ≤ 6 h; khoảng trống còn lại nội suy tuyến tính không giới hạn và điền hai đầu. Báo số giờ được điền theo site.
- **Thiết kế:**
  - 168 biến giờ trong tuần.
  - Nhiệt độ tuyến tính từng khúc, liên tục, điểm gãy 45/55/65/75/85 °F (7,22 / 12,78 / 18,33 / 23,89 / 29,44 °C): 6 thành phần.
  - Chế độ occupied/unoccupied: hồi quy tải giờ baseline theo [1, max(10 − T, 0), max(T − 18,33, 0)] (50 °F, 65 °F). Giờ trong tuần nào có > 50 % residual dương thì là occupied.
  - 6 thành phần nhiệt độ vào riêng cho giờ occupied và unoccupied (12 cột). Bỏ cột toàn 0.
- Không cài trọng số thời gian của RMV2.0 (tham số 15) và không có biến ngày lễ (giống TOWT trong Touzani). Đây là sai khác đã biết so với bản RMV2.0.
- p = số cột còn lại. Fit OLS trên giờ baseline.
- **Khoảng, biến thể TOWT-h (độ phân giải gốc, như Touzani):**
  - ASH: công thức đang dùng, với n, m tính theo giờ, σ và ρ từ residual giờ, t(n − p).
  - NW: `nw_var_total` trên giờ, L = ⌊n^¼⌋ giờ, t(n − p).
- **Khoảng, biến thể TOWT-d (cộng dồn về ngày):** dự báo giờ cộng thành ngày; residual ngày r_d, n_d ngày baseline, m_d ngày báo cáo.
  - ASH: σ = √(Σ r_d² / (n_d − 1)), ρ = ACF bậc 1 của r_d, p := 1, t(n_d − 1).
  - NW: V = sᵀΩ_h s (phần tham số, từ HAC giờ của TOWT-h) + m_d γ₀ + 2 Σ_{l ≤ L_d} (m_d − l) γ_l. γ_l là tự hiệp phương sai Bartlett của r_d, chia cho (n_d − 1); L_d = ⌊n_d^¼⌋; t(n_d − 1).
- **BAY cho M-TOWT: not run.** Lý do, ghi trước: Laplace trên ≥ 180 tham số với 8.760 giờ mỗi toà nằm ngoài ngân sách. Không thay bằng phép khác.
- **CV(RMSE):** TOWT báo cả bản giờ và bản ngày (residual cộng dồn, chia cho trung bình ngày), để so với CV ngày của M0/M-CAL.

### A4. Chỉ số báo cáo
`model_sens.csv`: mỗi mô hình × phương pháp × chiều × kỳ (3/6/12) có:
- n, coverage danh nghĩa + Wilson, tỉ lệ claim giả, trung vị |z|;
- ở 12 tháng, thêm: CV(RMSE) trung vị, q̂ gộp, coverage LOSO gộp + Wilson, dải theo site, mức claim được trung vị và Q1–Q3 (q̂ LOSO và q̂ gộp), số lỗi.

`model_sens_by_site.csv`: 12 tháng, mỗi mô hình × phương pháp × chiều × site: n, coverage danh nghĩa, q̂ LOSO, coverage sau phóng.

### A5. Luật đọc kết quả (ghi trước)
Theo coverage danh nghĩa gộp 12 tháng, xét phương pháp tốt nhất của mỗi mô hình đối chứng:

| Mức | Điều kiện | Hệ quả |
|---|---|---|
| Không đổi câu chuyện | < 70 % ở cả hai chiều (ngưỡng H1) | Thêm vào bài như độ nhạy |
| Đổi một phần | ≥ 70 % ở ít nhất một chiều, nhưng không đạt mức dưới | Nêu trong Abstract; Discussion viết lại phần "vì sao" |
| Đổi câu chuyện | ≥ 85 % ở cả hai chiều | Báo đầu báo cáo, sửa Abstract, ghi `CẦN ANH QUYẾT` |

## B. Kết quả
(điền sau khi chạy; mục A không sửa)
