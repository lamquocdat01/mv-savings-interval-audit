# PREREG S0 — N01 (ghi 30-11-2026, trước khi fit mô hình nào)

Câu hỏi: trên meter điện thật BDG2, ba phương pháp chuẩn (ASHRAE-14, Newey–West, Bayes AR(1)) có đạt coverage danh nghĩa 95 % cho savings tích luỹ 12 tháng không?
Đã xem trước khi ghi: chỉ metadata, `longest_run.csv`, `missing.csv` (đếm toà theo site). Chưa fit mô hình, chưa xem residual.

## 1. Hằng số
| Mục | Giá trị |
|---|---|
| SEED (rút toà) | 20261130 |
| Seed Bayes (mẫu hậu nghiệm + nhiễu AR(1)) | 20261130 + chỉ số toà trong danh sách |
| Seed bootstrap theo toà | 20261131, B = 2.000 |
| Mức danh nghĩa | 95 % hai phía (α = 0,05) |
| Dữ liệu | BDG2 `electricity_cleaned.csv`, `metadata.csv` (`_data\verify\bdg2\`), `weather.csv` (`_data\N01\`, tải từ repo buds-lab 30-11) |

## 2. Tập toà (phân tích chính)
1. Đủ điều kiện: `longest_run` (chuỗi giờ không thiếu dài nhất) ≥ 17.472 h → 113 toà (4 site: Hog 49, Robin 44, Lamb 19, Moose 1).
2. Luật loại lỗi đo (viết trước): loại toà có **một đoạn > 168 giờ liên tiếp (> 7 ngày) cùng một giá trị** (Δ = 0, gồm cả 0) trong 2016-01-01 → 2017-12-31. Đếm số bị loại.
3. Rút 100 toà từ phần còn lại, phân tầng theo `site_id` tỉ lệ (làm tròn largest-remainder), `numpy.random.default_rng(SEED)`. Nếu còn ≤ 100 toà → lấy tất cả, ghi vào "Lệch prereg".
4. Giờ thiếu còn lại (≤ 72 h): nội suy tuyến tính gap ≤ 2 h; ngày còn giờ thiếu bị bỏ khỏi cả fit lẫn tổng kỳ báo cáo (so thực đo và dự báo trên cùng tập ngày).

## 3. Thiết kế
- Pseudo-intervention: không có can thiệp → savings thật = 0.
- Baseline: 2016-01-01 → 2016-12-31 (366 ngày). Kỳ báo cáo: từ 2017-01-01, dài 3 / 6 / 12 tháng (đến 31-03, 30-06, 31-12-2017).
- Độ phân giải: **ngày** (tổng 24 giờ, giờ địa phương như trong file). Nhiệt độ: trung bình ngày của `airTemperature` theo site; gap giờ ≤ 6 h nội suy tuyến tính; ngày có < 12 giá trị → nội suy tuyến tính trung bình ngày giữa ngày lân cận (≤ 3 ngày), dài hơn → bỏ ngày. Ghi tỉ lệ thiếu theo site.
- **Mô hình baseline (chọn change-point, không chọn TOWT):** energy signature của Gondian 2026 eq. (4) (p.3), thêm hệ chặn theo ngày trong tuần (7 mức):
  `E_d = Σ_k γ_k·DOW_k(d) + αh·(θh − T_d)+ + αc·(T_d − θc)+`.
  Lý do: (i) giữ đúng họ mô hình Gondian dùng cho Bayes AR(1) → so sánh trực tiếp; (ii) toà BDG2 là toà thương mại/giáo dục có lịch tuần, nên thiếu DOW thì residual mang chu kỳ 7 ngày không phải AR(1); TOWT là mô hình giờ. Không lọc ngày nghỉ (Gondian lọc; đây là audit meter thật).
- Cấu trúc: 4 dạng {nóng+lạnh, chỉ nóng, chỉ lạnh, không} chọn theo BIC (Gondian eq. 36, p.10) trên fit OLS với θh ∈ [5, 25], θc ∈ [10, 35] (lưới 0,5 °C, θh ≤ θc) — cùng một cấu trúc và cùng nhiệt độ gốc khởi đầu cho cả 3 phương pháp. Số tham số p tính cả nhiệt độ gốc.
- Độ nhạy S1: mô hình không DOW (Gondian eq. 4 nguyên văn).

## 4. Ba phương pháp (khoảng 95 % hai phía cho savings tích luỹ S = Σ(Ê − E) trên kỳ báo cáo)
| Mã | Phương pháp | Công thức (nguồn) | Lựa chọn chưa có trong nguồn → độ nhạy |
|---|---|---|---|
| ASH | ASHRAE-14 FSU | Gondian eq. (17)–(18) p.7 (dẫn lại Reddy & Claridge 2000; nguồn thứ cấp): ΔÊtot = 1,26·(Ēobs/Ētrain)·σ̂·√[(n/n′)(1 + 2/n′)·m], n′ = n(1−ρ)/(1+ρ), ρ = acf(1) eq. (11)–(12) p.6; σ̂ = √(SSE/(n−p)). Nửa khoảng = t·ΔÊtot | hệ số t: chính t₀.₉₇₅,n−p (UNVERIFIED, G14 gốc không có bản mở); độ nhạy z = 1,96 và t₀.₉₇₅,n′−p. ρ ≤ 0 → n′ = n |
| NW | Newey–West HAC | Gondian eq. (20)–(23) p.7: Ω̂ = (X′X)⁻¹ M_NW (X′X)⁻¹, kernel Bartlett (1 − l/(L+1)), L ∼ n^{1/4}; Σ̂ = X_obs Ω̂ X′_obs + Ψ_NW, Ψ_NW,ij = φ_NW(|i−j|), φ = 0 khi |i−j| > L. Var(S) = 1′Σ̂1. Nửa khoảng = t₀.₉₇₅,n−nf·√Var | L = ⌊n^{1/4}⌋ = 4 (làm tròn UNVERIFIED); độ nhạy L = 10, 30. Tổng trong eq. (21)–(22) chạy tới n − L như nguồn viết |
| BAY | Bayes AR(1)-1, Laplace | Gondian §3.1 eq. (25)–(26) p.8, log-likelihood eq. (29) p.9, prior eq. (31)–(32) p.9, AR(1)-1 §3.8 p.10–11, Laplace eq. (33)–(35) p.9, khoảng §3.9 p.12 (10.000 mẫu; mỗi mẫu cộng một chuỗi AR(1) dừng với ρ cố định, σ′ᵢ; lấy phân vị 2,5/97,5 của tổng) | g = 0 (BDG2 không có bức xạ). Hệ số DOW/αh/αc: prior phẳng (nguồn không nói). Hessian theo log σ′ (nguồn không nói). Prior eq. (32) phạt (θc − θh)+ theo chữ in nhưng lời văn nói để ép θh < θc → dùng phạt (θh − θc)+, ghi lệch. Không dùng MCMC (Gondian p.9 cũng dùng Laplace) |

Không gói Bayes ngoài numpy/scipy; tối ưu bằng `scipy.optimize.minimize` (L-BFGS-B, khởi đầu từ OLS lưới), Hessian sai phân hữu hạn; Hessian không xác định dương → cắt trị riêng về dương, gắn cờ.

## 5. Đại lượng
- coverage = tỉ lệ toà có khoảng chứa 0; false-claim = tỉ lệ toà có cận dưới > 0; Winkler (α = 0,05) = (U − L) + (2/α)·khoảng cách tới biên nếu 0 nằm ngoài, chia tổng thực đo kỳ báo cáo (%); độ rộng trung vị (% thực đo).
- Savings chuẩn hoá z = Ŝ / SE với SE = nửa khoảng / hệ số (t hoặc 1,96; BAY: (U−L)/(2·1,96), tâm = trung điểm). Khoảng đúng → z ≈ N(0,1).
- Wilson CI 95 % cho coverage và false-claim; bootstrap theo toà (B = 2.000) cho cả 3 đại lượng.
- Fit baseline: CV(RMSE) = σ̂/Ē, NMBE = Σ(E−Ê)/((n−p)·Ē). Tiêu chí "đạt ASHRAE-14" dùng ngưỡng giờ CV ≤ 30 %, |NMBE| ≤ 10 % (G14 không nêu ngưỡng ngày — UNVERIFIED); độ nhạy 15 % / 5 % (ngưỡng tháng).

## 6. Luật quyết định
- **K1 (bỏ):** bỏ đề tài nếu **cả ba** phương pháp có coverage 12 tháng (ước lượng điểm, phân tích chính) ≥ 93 %.
- **Vùng xám:** nếu một phương pháp có coverage 12 tháng ∈ [90 %, 96 %] và Wilson CI 95 % chứa 93 % → chạy lại đúng thiết kế trên toàn bộ toà thiếu ≤ 1 % (≈ 758; nội suy tuyến tính gap ≤ 2 h; ngày còn thiếu giờ bị bỏ; cần ≥ 300 ngày baseline hợp lệ và ≥ 90 % ngày hợp lệ trong mỗi kỳ báo cáo; cùng luật loại chuỗi phẳng) rồi áp K1 trên tập đó.
- Kết luận: ĐẠT (không chạm K1, không vùng xám) / BỎ / VÙNG XÁM → kết quả tập mở rộng.

## 7. Phân tích phụ (không dùng để quyết định)
Coverage theo site, `primaryspaceusage`, độ dài kỳ; theo % thiếu (chạy trên tập ≤ 1 % thiếu, thăm dò, gợi ý A6-07); độ nhạy S1 + các độ nhạy ở mục 4–5; độ phân giải giờ (ASH + NW, nếu còn ngân sách: mô hình giờ-trong-tuần + hinge nhiệt độ với θ của mô hình ngày); không chạy → ghi lệch.

## 8. Lệch prereg
Mọi lệch ghi ở mục "Lệch prereg" của `S0_REPORT_N01.md`.
