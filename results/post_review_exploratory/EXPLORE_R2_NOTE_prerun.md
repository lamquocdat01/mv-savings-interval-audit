# EXPLORE_R2_NOTE — N01 phân tích khám phá sau phản biện R2 (exploratory, post-review)
- **Ngày:** 01-12-2026.
- **Lý do:** trả lời R2_REVIEW_N01 (S1, S2, S3, M2, M3, M6, M7, M10).
- **Mã:** `code\p3c_explore.py`.
- **Dữ liệu:**
  - BDG2: chỉ 9 site khám phá (714 toà, raw × L2), lấy từ `_data\N01\p1_intervals_raw_L2.csv` và `p1_daily_raw_L2.parquet`.
  - UCI: chỉ nửa khám phá (`_data\N01\uci\uci_intervals.csv`).
- **Tập giữ kín:** không mở, không fit, không tính mới. Phép 8 chỉ xếp lại q̂ đã lưu trong `P2\uci_holdout_yearpairs.csv`.
- Mọi kết quả ở đây mang nhãn **exploratory, post-review**.

## A. Danh sách phép thử — ghi TRƯỚC khi chạy (01-12-2026)
Chưa chạy phép nào. Không đổi ngưỡng, lag, tập con hay kỳ sau khi thấy số.

**Quy ước chung**
- Ba phương pháp chính: ASH (t), NW (L = ⌊n^¼⌋), BAY (AR1-1).
- Kỳ 12 tháng, hai chiều. Điểm score = |c|/h.
- q̂ là phần tử thứ ⌈(n+1)·0,95⌉ (như P1/P2).
- Mức claim được = q̂·h/E_actual·100.
- Wilson 95 % cho tỉ lệ. Bootstrap B = 2.000, seed 20261201.

| # | Phép | Định nghĩa cố định trước | Đầu ra |
|---|---|---|---|
| 1 | Leave-one-site-out | Mỗi site s trong 9: q̂ học trên 8 site còn lại (cùng phương pháp, chiều), áp vào s. Báo n, coverage nominal, coverage sau phóng (Wilson), trung vị mức claim được. Thêm dòng gộp 9 site (tổng k/n) và dải min–max coverage theo site | `loso.csv` |
| 2 | Bootstrap cụm site cho q̂ | (a) Lấy lại 9 site có hoàn lại, gộp toà, tính q̂; báo percentile 2,5/97,5. (b) q̂ riêng từng site = phân vị conformal 0,95 trên toà của site đó | `qhat_cluster.csv` |
| 3 | Lag Newey–West | Fit lại OLS baseline (cùng mô hình chọn bởi BIC như P1) cho 714 toà, hai chiều, kỳ 12 tháng. Phương sai HAC Bartlett với L ∈ {4, 10, 30, 90, 180} ngày, hệ số t(n − p) như P1. Báo coverage + Wilson và độ rộng trung vị | `nw_lags.csv` |
| 4 | Placebo trong một năm | Năm Y ∈ {2016, 2017}: baseline 01-01…30-09 của Y, báo cáo 01-10…31-12 của Y. Cùng mô hình và ba phương pháp. So với (i) coverage 3 tháng giữa hai năm đã có (P1, 01-01…31-03); (ii) phụ, ghi trước: giữa hai năm cùng mùa (baseline 12 tháng năm Y, báo cáo 01-10…31-12 năm kia), để tách mùa với khoảng cách thời gian | `within_year.csv` |
| 5 | Phân rã phương sai | Trên z = c/SE (z_norm, 12 tháng) và trên placebo savings % (S/E·100), theo phương pháp × chiều. ANOVA một yếu tố hiệu ứng ngẫu nhiên, nhóm = site (một cặp năm nên site = site-năm). Báo σ²_site, σ²_toà, ICC = σ²_site/(σ²_site + σ²_toà). Thêm bản bền: bỏ |z| > 50. Thêm tỉ lệ sai số chuẩn hoá theo kỳ: trung vị |z| ở 3/6/12 tháng (dịch mức → tăng ~ tuyến tính theo m/√m; nhiễu → hằng) | `var_decomp.csv` |
| 6 | Sàng nhẹ | Bỏ toà có |Ŝ|/Ê_pred > 5, 10, 15, 20 % (12 tháng, theo ASH, từng chiều, như sàng K30/K50 của P2). Báo số toà bị loại, coverage nominal, q̂ học lại trên tập đã sàng, trung vị mức claim được. Ghi chú: sàng dựa trên chính kết cục nên coverage tăng một phần do cơ học | `screen_mild.csv` |
| 7 | Tầng fit | Phân bố CV(RMSE) ngày và NMBE của baseline (tứ phân vị). Coverage theo tứ phân vị CV(RMSE) (cắt theo chiều) và riêng nhóm đạt: (a) CV ≤ 15 % & \|NMBE\| ≤ 5 % (ngưỡng tháng của G14); (b) CV ≤ 30 % & \|NMBE\| ≤ 10 % (ngưỡng giờ của G14) | `fit_strata.csv` |
| 8 | UCI cặp năm | Nửa khám phá: q̂ từng cặp có thứ tự (ASH) + bootstrap theo khách hàng; cờ liền kề (\|Δ năm\| = 1). Dải q̂ liền kề / không liền kề. Nửa giữ kín: chỉ xếp lại q̂ đã có theo liền kề / không liền kề. Thêm tương quan Spearman q̂ giữa hai nửa trên 12 cặp | `uci_pairs.csv` |
| 9 | Raw = cleaned? | Trên 714 toà khám phá: áp L2 cho raw và cleaned hourly; đếm số giờ khác nhau (sau mặt nạ, sai lệch > 1e-6) và số ngày khác nhau. Đọc mã P2 để tìm nguyên nhân dòng "Cleaned files" trùng | ghi mục C |

## B. Kết quả
(điền sau khi chạy)

## C. Phép 9 — raw so với cleaned
(điền sau khi chạy)
