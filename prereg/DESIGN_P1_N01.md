# DESIGN P1 — N01 (KHÁM PHÁ; ghi 30-11-2026, trước khi chạy Việc 2–6)
**Mọi kết quả P1 là khám phá trên 9 site `kham_pha` và nửa khám phá của UCI. Thiết kế gọi là placebo M&V; không khẳng định savings thật = 0.**

## 0. Hằng số chung
| Mục | Giá trị |
|---|---|
| Site | 9 site `kham_pha` của `P0\SITE_SPLIT_N01.csv` (sha256 `3792b87b…6498fae`): Bear, Eagle, Fox, Hog, Moose, Peacock, Rat, Robin, Wolf |
| Mô hình | Như prereg S0 §3: energy signature ngày + 7 hệ chặn DOW, cấu trúc HC/H/C/N theo BIC, θ lưới 0,5 °C |
| Phương pháp | ASH (eq. 17–18, hệ số t(n−p)) · NW (L = ⌊n^¼⌋) · BAY AR(1)-1 Laplace, 10.000 mẫu · OLS iid (tham chiếu, không thuộc cổng) — mã `code\s0_core.py`, không sửa |
| Chiều | xuôi: baseline 2016 → báo cáo 2017; ngược: baseline 2017 → báo cáo 2016 |
| Kỳ báo cáo | 3/6/12 tháng tính từ 01-01 của năm báo cáo; **12 tháng là chính** |
| α | 0,05; Wilson CI 95 % |
| Seed | rút danh mục 20261201; Bayes = 20261130 + chỉ số toà + kỳ×10⁶ (+5×10⁵ cho chiều ngược, +7×10⁶ cho raw, +11×10⁶ cho L2) |
| Điểm số "khoảng gốc" | tâm c = (L+U)/2, nửa độ rộng h = (U−L)/2; savings placebo được bao ⇔ |c| ≤ h (ASH/NW/OLS đối xứng; BAY dùng tâm) |

## 1. Việc 2 — G1: raw/cleaned × L1/L2
- **Nguồn:** cleaned = `_data\verify\bdg2\electricity_cleaned.csv`; raw = `data/meters/raw/electricity.csv` của repo buds-lab (Git LFS, 174.239.039 byte, sha256 LFS `039d909d…a66418`), lưu `_data\N01\bdg2_raw\`. Chỉ đọc cột (usecols) của toà thuộc 9 site.
- **Tập toà ban đầu:** toà của 9 site có `missing.csv` ≤ 5 % (missing tính trên bản cleaned; dùng cùng danh sách cho raw để so được).
- **Thời tiết:** như S0 (`weather_daily.parquet`).
- **L1** (= S0): loại toà có đoạn > 168 h cùng giá trị; nội suy tuyến tính gap ≤ 2 h; ngày hợp lệ nếu đủ 24 h; giữ toà nếu baseline ≥ 300 ngày hợp lệ và mỗi kỳ báo cáo ≥ 90 % ngày hợp lệ (xét cho **cả hai** năm, để dùng được cả hai chiều).
- **L2** (mới): che thành thiếu (i) mọi đoạn > 24 h cùng giá trị (toàn bộ đoạn), (ii) mọi giờ có giá trị 0, (iii) giá trị âm (raw); nội suy gap ≤ 2 h; ngày hợp lệ nếu đủ 24 h; giữ toà nếu **mỗi năm 2016, 2017 có ≥ 90 % ngày hợp lệ và mỗi tháng ≥ 20 ngày hợp lệ**.
- **Đầu ra:** `P1\g1_coverage.csv` (4 tổ hợp × 2 chiều × 3 kỳ × 4 phương pháp) + `P1\g1_filter_counts.csv` (số toà qua từng bước, theo site).
- **G1 PASS** ⇔ coverage 12 tháng (ước lượng điểm) < 70 % cho ASH, NW, BAY, ở cả 2 chiều, trong cả 4 tổ hợp (24 số).
- **Luật đề xuất cho prereg:** L2 nếu nó giữ được nhiều toà hơn L1 mà coverage không lệch quá 5 điểm so với L1 trên cùng bản dữ liệu; ngược lại L1.

## 2. Việc 3 — E2 (tổ hợp chính: cleaned × L1; độ nhạy: raw × L2)
- s = Ŝ / E_thực-đo-kỳ (savings placebo chuẩn hoá, 12 tháng). SE_mô-hình = h/q (ASH: q = t; BAY: q = 1,96).
- **Tách phương sai:** Var_tổng = Var(s) trên toà; Var_mô-hình = trung bình (SE/E)²; phần dư = Var_tổng − Var_mô-hình; báo tỉ lệ phần dư/Var_tổng. Bản bền: thay Var bằng (MAD·1,4826)². Theo site, loại toà (nhóm < 20 toà → "Other"), tam phân vị CV(RMSE), tam phân vị ρ̂. Ghi vào `P1\e2_variance.csv`.
- **Logistic:** covered ~ z(CV(RMSE)) + z(ρ̂) + z(log n_base) (statsmodels Logit, CI 95 %); thêm mô hình chỉ có CV. Từng phương pháp × chiều.
- **Cấy savings** f ∈ {2, 5, 10, 20} %: thực đo kỳ báo cáo × (1 − f), savings cấy = f·E. Báo (i) tỉ lệ khoảng chứa savings cấy, (ii) tỉ lệ claim (cận dưới > 0), cho khoảng gốc và khoảng LOSO (§3). Chiều xuôi, 12 tháng (3/6 là phụ). Ghi chú trước: với baseline không đổi, khoảng chỉ dịch tịnh tiến, nên (i) bằng coverage placebo theo cấu trúc; thông tin mới nằm ở (ii) (power). Ghi vào `P1\e2_implant.csv`.

## 3. Việc 4 — M1 (a)(c), một toà (tổ hợp chính cleaned × L1, có báo raw × L2)
- **LOSO theo site:** hiệu chỉnh trên 8 site, kiểm trên site còn lại, lặp 9 lần. q̂ = phần tử thứ ⌈(n+1)(1−α)⌉ của điểm số đã sắp xếp (n = số toà hiệu chỉnh).
- Điểm số:
  - **S1** |c|/h (như P0) → khoảng [Ŝ ± q̂h];
  - **S2 (có dấu)** c/h, lấy q̂_lo = phân vị ⌈(n+1)·α/2⌉ và q̂_hi = phân vị ⌈(n+1)(1−α/2)⌉ → khoảng [Ŝ − q̂_hi·h, Ŝ − q̂_lo·h] (bất đối xứng);
  - **S3** |Ŝ|/E (chuẩn hoá theo tiêu thụ kỳ) → nửa độ rộng = q̂·E, như nhau cho mọi toà.
- **(a) Mức savings nhỏ nhất claim được** = nửa độ rộng sau hiệu chỉnh (% E), với S1, S2 (nửa trên), S3; theo toà, kỳ 3/6/12, phương pháp, chiều.
- **(c) Có điều kiện:** q̂ tính riêng trong nhóm; nhóm định nghĩa trên tập hiệu chỉnh của từng fold:
  - G-use: Education / Office / còn lại;
  - G-cv: tam phân vị CV(RMSE);
  - G-rho: tam phân vị ρ̂;
  - G-cv×use2: tam phân vị CV × {Education, khác} (6 ô).
  
  Ô có < 40 toà hiệu chỉnh → gộp vào q̂ toàn cục của fold, có ghi cờ.
- **Đầu ra:** `P1\m1_single.csv` gồm coverage site để dành (gộp + từng site, Wilson) và nửa độ rộng trung vị + IQR.
- **G2(c) PASS** ⇔ tồn tại (phương pháp, điểm số, nhóm) đạt coverage gộp ≥ 93 % **và** nửa độ rộng trung vị ≤ 15 % ở **cả hai chiều**, 12 tháng.

## 4. Việc 5 — M1 (b), danh mục N toà (tổ hợp chính cleaned × L1)
- N ∈ {5, 10, 20, 50, 100}; mỗi (N, kiểu, fold) rút 2.000 danh mục không lặp trong một danh mục, seed 20261201 + N + fold×1000.
- Savings danh mục S_P = ΣŜ_i (kWh); tiêu thụ E_P = ΣE_i; SE_i = h_i/q_i; nửa độ rộng báo theo % E_P.
- **Kiểu "cùng site":** LOSO theo site. Danh mục hiệu chỉnh rút trong từng site hiệu chỉnh, danh mục kiểm rút trong site để dành. Bỏ (site, N) nếu site có < N toà, và ghi lại.
- **Kiểu "trộn site":** chia 9 site thành 3 nhóm cố định cân số toà, bằng thuật toán tham lam theo số toà giảm dần: hiệu chỉnh trên 2 nhóm, kiểm trên nhóm còn lại, lặp 3 lần. Danh mục rút ngẫu nhiên trong nhóm. Bỏ N nếu nhóm < N toà.
- **Ba khoảng:**
  - (i) cộng phương sai gốc: h_P = 1,96·√ΣSE_i²;
  - (ii) phóng q̂ một toà (S1, LOSO theo site tương ứng) rồi cộng: h_P = q̂·(i);
  - (iii) hiệu chỉnh cấp danh mục: điểm số |S_P|/h_P(i) trên các danh mục hiệu chỉnh, q̂_P theo ⌈(n+1)(1−α)⌉, h_P = q̂_P·(i). Ghi chú: các danh mục chồng lấn nên không trao đổi được chặt chẽ.
- **Lệch chung giữa hai năm:** ΣŜ/ΣE trên toàn tập, và theo site; báo cùng nửa độ rộng theo N để thấy sàn không triệt tiêu.
- **Đầu ra:** `P1\m1_portfolio.csv`, `P1\fig_portfolio_halfwidth.png` (+ CSV).
- **G2(b) PASS** ⇔ tồn tại (phương pháp, khoảng, kiểu, N ≤ 50) có coverage kiểm ≥ 93 % và nửa độ rộng trung vị ≤ 5 % ở **cả hai chiều**, 12 tháng.

## 5. Việc 6 — UCI nửa khám phá
- **Nguồn:** https://archive.ics.uci.edu/static/public/321/electricityloaddiagrams20112014.zip (CC BY 4.0, DOI 10.24432/C58C86), lưu `_data\N01\uci\`.
- **Chia khách hàng:** id = tên cột (MT_001…); sha256(id) dạng hex → số nguyên; chẵn = `kham_pha`, lẻ = `giu_kin`. Ghi `P1\UCI_SPLIT_N01.csv` + `.sha256`.
- **Chỉ đọc dòng tiêu đề** để lấy id; chuỗi chỉ đọc bằng usecols của nửa khám phá. Log ghi số cột đã đọc.
- **Dữ liệu ngày:** kWh = Σ(kW 15 phút)/4.
- **Luật hoạt động:** giữ khách hàng nếu mỗi năm 2011, 2012, 2013, 2014 có ≥ 95 % số ngày với tiêu thụ > 0. Ngày có tiêu thụ 0 → thiếu.
- **Nhiệt độ:** NOAA GHCN-Daily trạm PO000008535 (Lisboa Geofísica), TAVG ngày, qua NCEI Access Data Service. Điều khoản: dữ liệu NOAA công khai; phần dữ liệu ngoài Mỹ có thể chịu WMO Res. 40 với dùng thương mại → UNVERIFIED, chỉ dùng nghiên cứu. Thiếu TAVG → (TMAX+TMIN)/2. Giới hạn: một trạm cho cả nước.
- **Mô hình và phương pháp:** như §0. Không có ngày lễ Bồ Đào Nha (giới hạn, ghi rõ).
- **12 cặp năm có thứ tự** (a → b, a ≠ b), baseline = năm a, báo cáo = trọn năm b. Báo:
  - coverage của 3 phương pháp;
  - q̂ (S1, trên toàn nửa khám phá, không LOSO vì không có site);
  - lệch chung ΣŜ/ΣE.
- **Đầu ra:** `P1\uci_yearpairs.csv`. Không có ngưỡng PASS; báo min–max của q̂ và của lệch chung.

## 6. Tự kiểm
- Chạy lại Việc 2, 4, 5 từ cache phải ra file giống hệt.
- Băm của `SITE_SPLIT_N01.csv`, `UCI_SPLIT_N01.csv` và file này không đổi.
- Log của các script đọc dữ liệu ghi danh sách site/cột đã đọc; grep xác nhận không có site/khách hàng giữ kín.
- Không có khoá API hay email trong log.
