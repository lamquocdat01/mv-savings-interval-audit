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

## B. Kết quả (chạy 01-12-2026 sau khi băm mục A; không đổi định nghĩa nào)
Số theo ASH, kỳ 12 tháng, xuôi/ngược, trừ khi ghi khác. Nguồn: CSV cùng thư mục.

| # | Kết quả chính | Có đổi câu chuyện của bài? |
|---|---|---|
| 1 | LOSO, gộp 9 site, coverage sau phóng: 94,7 / 95,1 % (Wilson 92,8–96,1 / 93,3–96,5). Theo site: 86,4–100 / 83,3–100 %. Dưới 90 %: Robin (xuôi, n = 22) và Moose (ngược, n = 6). Trung vị mức claim được: 25,3 / 22,6 %. NW và BAY tương tự (gộp 94,5–95,2 %) | Không. Thêm 9 phép thử chuyển site trong tập khám phá, cùng cặp năm |
| 2 | q̂ gộp 6,72 [bootstrap cụm site 4,84–8,11] / 5,88 [5,08–6,65]. q̂ từng site (không tính Moose, n = 6, q̂ = ∞): 4,45–14,09 / 4,19–7,72 | Có, về độ chắc: q̂ bất định khoảng ±25 % theo cụm site |
| 3 | NW lag 4 / 10 / 30 / 90 / 180 trên 714 toà:<br>• Xuôi: 31,9 / 38,8 / 46,8 / 46,4 / 33,9 %.<br>• Ngược: 33,3 / 39,5 / 46,2 / 47,8 / 36,7 %.<br>Đỉnh ≈ 47–48 % (Wilson trên ≤ 51,4 %); lag 180 giảm lại | Có, một phần: lag dài nâng coverage khoảng 15 điểm, phù hợp với nhiễu tương quan dài, nhưng không lag nào vượt ≈ 48 % |
| 4 | Placebo trong một năm (baseline 1–9, dự báo 10–12 cùng năm):<br>• ASH 53,9 / 51,8 %, NW 44,5 / 41,9 %, BAY 52,5 / 48,3 %.<br>Giữa hai năm cùng mùa (10–12):<br>• ASH 52,2 / 54,5 %, NW 50,4 / 51,1 %, BAY 62,7 / 62,2 %.<br>Giữa hai năm 1–3 (P1): ASH 68,2 / 52,5 % | **Có.** Coverage thấp xuất hiện cả khi không đổi năm. Không thể quy phần trượt riêng cho khác biệt giữa hai năm |
| 5 | ICC theo site của z: 0,000–0,027 (bản bỏ \|z\| > 50: 0,004–0,027); của savings %: ≤ 0,001. Trung vị \|z\| ở 3 → 12 tháng:<br>• ASH xuôi 1,19 → 2,67 (×2,25).<br>• ASH ngược 1,82 → 2,51 (×1,38).<br>• NW 1,76 → 3,36 và 2,75 → 3,30.<br>• BAY 1,51 → 2,55 và 2,32 → 2,43 | Phần chung site-năm gần 0: phần trượt ở cấp toà. Tốc độ tăng theo kỳ nằm giữa "nhiễu" (hằng) và "dịch mức" (×2), nên không phân biệt được hai giả thuyết |
| 6 | Sàng 5 / 10 / 15 / 20 %: loại 359 / 165 / 102 / 67 toà (xuôi) và 356 / 172 / 112 / 70 (ngược). Coverage 65,9 / 49,0 / 44,9 / 42,7 % và 66,8 / 52,6 / 48,2 / 45,7 %. Mức claim được (q̂ học lại trên tập đã sàng) 9,7 / 13,7 / 15,7 / 17,8 % và 8,5 / 13,0 / 14,5 / 16,1 %. Sàng dựa trên chính kết cục | Có, một phần: sàng mạnh (bỏ một nửa số toà) nâng coverage lên khoảng 66 %, vẫn dưới 95 %. Câu "screening does not explain the difference" phải thu hẹp |
| 7 | CV(RMSE) ngày, trung vị 12,4 / 13,0 % (IQR 8,6–18,2 / 9,2–19,6 %). NMBE = 0 theo cấu trúc (OLS có hệ số chặn). Coverage theo tứ phân vị CV từ Q1 → Q4: 25,7 → 54,2 % / 26,8 → 53,6 %. Nhóm đạt ngưỡng tháng của G14 (CV ≤ 15 %): 32,7 / 36,7 % (n = 459 / 433), nhóm không đạt 52,2 / 50,2 %. Ngưỡng giờ (CV ≤ 30 %): 38,2 / 40,4 % | Không đổi kết luận H2 (xác nhận vẫn inconclusive). Trên tập khám phá, toà fit tốt lại phủ kém hơn |
| 8 | UCI nửa khám phá, cặp liền kề: q̂ 5,69–14,97 (×2,6); không liền kề 11,1–22,6. Ví dụ bootstrap: 2011→2012 là 12,3 [9,6–21,2]. Nửa giữ kín (xếp lại): liền kề 6,11–13,17 (×2,2), không liền kề 14,0–24,1. Spearman q̂ giữa hai nửa trên 12 cặp: ρ = 0,78 (p = 0,003) | Có: "3,9 lần" phần lớn đến từ các cặp cách ≥ 2 năm; cặp liền kề khoảng ×2. Biến động lặp lại ở cả hai nửa, nên không chỉ là nhiễu phân vị đuôi |

## C. Phép 9 — raw so với cleaned
- **Trước L2:** 375/714 toà có giờ khác nhau giữa raw và cleaned (tổng 17.641 giờ).
- **Sau mặt nạ L2:** 0 giờ và 0 ngày khác nhau.
- **Nguyên nhân:** bản cleaned của BDG2 chỉ khác bản raw ở các giờ mà L2 vốn đã che (đoạn hằng > 24 h, số 0, số âm). Sau L2 hai chuỗi ngày trùng nhau.
- **Mã P2:** `p2_holdout.py` đọc đúng file cleaned (`elec_hourly.parquet`) và áp cùng `l2_daily`; không thấy lỗi.
- **Phân biệt giữ kín / khám phá:** dòng "Cleaned files, rule L2" ở Bảng 6 trùng dòng chính là do cấu trúc. Điều này kiểm trên tập khám phá; với tập giữ kín chỉ suy ra, không chạy lại.
- **Phụ:** BAY khác nhẹ ở tập khám phá chỉ vì seed rút mẫu (P1 g1).

## D. Thời gian
- t4: 462 s.
- t3: 94 s.
- t9: 32 s.
- Các phép còn lại: < 1 s.
