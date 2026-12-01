# PREREG N01 — Placebo audit của khoảng savings M&V trên site giữ kín (v1, 30-11-2026)
Ghi **trước khi** mở chuỗi điện của bất kỳ site giữ kín nào và trước khi đọc nửa UCI giữ kín.
- Thiết kế: **placebo M&V**, tức kỳ báo cáo không có can thiệp được ghi nhận. Không khẳng định savings thật = 0.
- Mọi số S0/P0/P1/P2-Việc 2 là khám phá. Chỉ kết quả trên tập dưới đây là xác nhận.

## 1. Tập dữ liệu
### 1a. BDG2, site giữ kín
- **Tập:** mọi toà điện của **Bull, Lamb, Gator** có `missing.csv` ≤ 5 %. Theo `SITE_SPLIT_N01.csv` có Bull 109, Lamb 83, Gator 21, **tổng 213** toà trước lọc.
- **Các site giữ kín còn lại** (Bobcat, Cockatoo, Crow, Mouse, Panther, Shrew, Swan) có 0 toà thiếu ≤ 5 % → không đưa vào.
- **Bản dữ liệu:** raw (`_data\N01\bdg2_raw\electricity_raw.csv`, sha256 `039d909d…a66418`), chỉ đọc cột của 3 site trên. Thời tiết lấy theo site như S0 (`weather_daily.parquet`).
- **Luật làm sạch L2** (DESIGN P1 §1):
  - che thành thiếu mọi đoạn > 24 h cùng giá trị, mọi giờ = 0 và mọi giờ < 0;
  - nội suy tuyến tính gap ≤ 2 h; ngày hợp lệ khi đủ 24 h;
  - giữ toà nếu mỗi năm 2016, 2017 có ≥ 90 % ngày hợp lệ và mỗi tháng ≥ 20 ngày hợp lệ.
- **Ngưỡng dừng:** sau L2 còn **< 60 toà** ở ba site → STOP, báo số toà theo site và theo lý do loại, không tự nới luật.

### 1b. UCI, nửa giữ kín
- 173 khách hàng `giu_kin` trong `UCI_SPLIT_N01.csv`.
- Luật hoạt động: mỗi năm 2011–2014 có ≥ 95 % ngày tiêu thụ > 0; ngày 0 coi là thiếu.
- Nhiệt độ: GHCN-D PO000008535 (Lisboa), như DESIGN P1 §5.
- Theo kết luận (b) ở `P2\explore_uci2011.md`: **dùng cả 12 cặp năm**; độ nhạy là bỏ 6 cặp chứa 2011.

## 2. Mô hình, phương pháp, điểm số
- Như DESIGN P1 §0, gồm:
  - energy signature ngày + 7 hệ chặn DOW, cấu trúc chọn theo BIC;
  - ASH (ASHRAE-14 FSU, hệ số t(n−p)), NW (L = ⌊n^¼⌋), BAY (AR(1)-1 Laplace, 10.000 mẫu), OLS iid (chỉ tham chiếu).
- Mã: `code\s0_core.py` và `code\p1_common.py`, hàm `fit_direction`, dùng nguyên không sửa.
- Hai chiều: xuôi 2016 → 2017, ngược 2017 → 2016.
- Kỳ chính 12 tháng; 3 và 6 tháng là phụ.
- Điểm số S1 = |c|/h, với c = tâm và h = nửa độ rộng khoảng.
- **Khoảng hiệu chỉnh** = [Ŝ − q̂·h, Ŝ + q̂·h], q̂ lấy từ `prereg\QHAT_FIXED_N01.csv`, dòng `screen = K0`, cùng phương pháp × chiều × kỳ. q̂ cố định, không tính lại trên tập giữ kín.
- **Mức savings nhỏ nhất claim được** của một toà = q̂·h / E_thực-đo-kỳ (%).
- **Bootstrap:** theo toà, 2.000 lần, seed 20261202.
- **Seed Bayes:** 20261130 + chỉ số toà (theo thứ tự tên) + 23.000.000 + kỳ×10⁶ (+500.000 cho chiều ngược). UCI: + 29.000.000 + chỉ số cặp năm × 100.000.

## 3. Giả thuyết và luật quyết định (chép nguyên từ CP1 DECISION)
| # | Giả thuyết | Phép kiểm | ĐẠT thì kết luận | KHÔNG ĐẠT thì kết luận |
|---|---|---|---|---|
| H1 | Coverage 12 tháng của ASH, NW, BAY ở site giữ kín có **cận trên Wilson 95 % < 70 %**, cả hai chiều | 6 cận trên (3 phương pháp × 2 chiều), gộp 3 site | "Trên site chưa từng thấy, cả ba phương pháp chuẩn đều bao savings placebo ở chưa tới 70 % toà, ở cả hai chiều" | "Hụt coverage không lặp lại trên site mới ở phương pháp/chiều X" → E1 thu hẹp về các ô còn đạt; báo nguyên văn |
| H2 | Hệ số CV(RMSE) chuẩn hoá trong logistic > 0, CI 95 % không chứa 0 (ASH, xuôi là chính) | Logit: covered ~ z(CV) + z(ρ̂) + z(log n_base) | "Fit tốt hơn thì coverage thấp hơn (xác nhận)" | "Liên hệ fit–coverage không xác nhận được trên site mới" → bỏ khỏi claim chính |
| H3 | Với q̂ cố định từ 9 site khám phá, coverage gộp ở site giữ kín nằm trong [90 %, 98 %] | ASH, 12 tháng, cả hai chiều (ước lượng điểm). NW, BAY báo kèm | "Hệ số hiệu chỉnh khám phá chuyển được sang site mới" | **"Hệ số hiệu chỉnh không chuyển được sang site mới"** — vẫn là kết quả của bài, khớp E4 |
| H3b | Mức claim được trung vị ở site giữ kín ≥ 15 % (ASH, 12 tháng, cả hai chiều) | Trung vị + CI bootstrap | "Với một năm baseline, một toà đơn lẻ không claim được savings dưới ~15 %" | "Mức claim được ở site mới thấp hơn 15 %" → báo số thật |
| H4 | (mô tả) biên độ q̂ qua các cặp năm ở nửa UCI giữ kín | min–max q̂ (S1) và lệch chung qua 12 cặp; độ nhạy bỏ 2011 | — | — |

## 4. Phân tích phụ ghi trước (đúng danh sách, không thêm)
1. **Luật L1** (loại toà có đoạn hằng > 168 h; như S0) và **L2′** (mỗi năm ≥ 85 % ngày hợp lệ, cho phép ≤ 1 tháng có < 20 ngày): coverage 3 phương pháp, 12 tháng, hai chiều; H3 với q̂ K0.
2. **Sàng K50/K30:** theo từng chiều, bỏ toà có |Ŝ_ASH,12th| / Ê_12th > 0,5 hoặc 0,3 (bỏ cho mọi phương pháp và kỳ của chiều đó). Báo coverage, coverage hiệu chỉnh với q̂ của mức sàng tương ứng trong `QHAT_FIXED`, mức claim được.
3. **Bản cleaned** (`electricity_cleaned.csv`) × L2: coverage; H3 với q̂ K0 của raw.
4. **Cấy savings** 5/10/20 % (thực đo kỳ × (1 − f)), chiều xuôi, 12 tháng: tỉ lệ claim (cận dưới > 0) của khoảng gốc và khoảng hiệu chỉnh q̂ K0.
5. **Danh mục cùng site** N ∈ {5, 20, 50}, 12 tháng, hai chiều, ASH/NW/BAY: với mỗi site có ≥ N toà, rút 2.000 danh mục (seed 20261204 + N). Khoảng (i) 1,96·√ΣSE² và (ii) q̂ K0 × (i). Báo coverage và nửa độ rộng trung vị (% tiêu thụ danh mục).
6. **Coverage theo site và theo loại toà** (`primaryspaceusage`; nhóm < 10 toà gộp thành "Other"), 12 tháng.
7. **Gap chèn:** với mỗi toà đã qua L2 (raw), che thêm 1 %, 5 %, 10 % số giờ bằng các khối 6 h liên tiếp, chọn ngẫu nhiên không chồng nhau (seed 20261203 + chỉ số toà + mức×1.000). Sau đó áp lại L2 (giữ/loại) và fit. Báo số toà còn lại, coverage 3 phương pháp, 12 tháng, hai chiều.

## 5. Đầu ra bắt buộc
- `P2\filter_counts.csv`, `P2\intervals_holdout.csv`, `P2\coverage_holdout.csv`, `P2\uci_holdout_yearpairs.csv`.
- `P2\numbers.json`: mọi số dùng trong bài, kèm tên file nguồn.
- Hình (PNG + CSV): coverage theo kỳ (khám phá so với giữ kín); phân bố savings placebo chuẩn hoá; mức claim được theo kỳ; q̂ theo cặp năm.

## 6. Băm các đầu vào (sha256)
| File | sha256 |
|---|---|
| `P0\SITE_SPLIT_N01.csv` | 3792b87ba40f9b1e5114714232bb31a46cdb7791a342f5fd6c58a47dc6498fae |
| `P1\UCI_SPLIT_N01.csv` | fce658e1a2c926e00e2898357506d2b3759a7e31fa3098007a1cf20a592fce28 |
| `prereg\QHAT_FIXED_N01.csv` | 8876a7ba463f48d43049444a9b51d90bd5d2f258b146e6ac959dba9def96b9d2 |
| `code\s0_core.py` | f6b34f2d79759257b1e74917ac4d8a3b89e43773b6b4a8cbd6794e570cad5e88 |
| `code\p1_common.py` | 3086a48c2363b18c644913e2ff31e8f22175904620dd59f549fe158138091a4b |
| `P1\DESIGN_P1_N01.md` | a082d0d5f6ae1033484f75496b19fe995993221e1eae10e2c79db8a78b9bd52b |

## 7. Thay đổi sau băm
Mọi thay đổi được ghi vào `prereg\AMENDMENT_LOG.md`, viết và băm **trước** khi chạy phần bị đổi, và nêu trong báo cáo.

**Git:** thư mục đề tài không phải repo git → không commit/tag (bỏ qua theo prompt).
