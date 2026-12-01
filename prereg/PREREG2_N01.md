# PREREG2 N01 — Lặp lại có ghi trước trên GoiEner (Tây Ban Nha, 2014–2022)
- **Ngày viết:** 01-12-2026.
- **Ghi trước:** file này, file băm `PREREG2_N01.sha256`, `QHAT_FIXED_GOIENER.csv` và `GOIENER_SPLIT.csv` được commit và push lên https://github.com/lamquocdat01/mv-savings-interval-audit (tag `prereg2`) **trước khi** chuỗi của bất kỳ tỉnh giữ kín nào được đưa vào một phép fit. Thời điểm commit trên GitHub là dấu thời gian bên thứ ba.
- **Đã làm trước khi viết file này:**
  - Chia tỉnh.
  - Tải dữ liệu, áp L2 và đếm số điểm ở cả hai phần (không fit, không so mức tiêu thụ).
  - Fit trên các tỉnh khám phá.
- **Ngưỡng:** ngưỡng lấy nguyên từ PREREG_N01, chốt trước khi thấy dữ liệu GoiEner.

## 1. Dữ liệu
**Nguồn:** GoiEner smart meters data, Zenodo 10.5281/zenodo.7362094, phiên bản 1.

| File | MD5 (khớp Zenodo) | SHA-256 |
|---|---|---|
| `raw.tzst` | `6af6b9f6baddf82b7a2a663186e1e1e4` | `a2de3c162c079767301f38c3ec721e5276c87dba10c7572d52093d7affdf88b0` |
| `metadata.csv` | `1876a8fe4f0c22080e9c7936e1b0cfde` | `dcb3792e6967317221976cc78ac02d15dd9463020f81aa5b97dd081235e88387` |

**Lệch so với quyết định ban đầu (bản 7.1).** Anh Đạt duyệt ngày 01-12-2026. Bản 7.1 bỏ tỉnh, cờ tự phát điện và mọi khoá nối sang v1, nên không thể chia theo tỉnh hay gán trạm thời tiết. Vì vậy dùng file **raw** của v1, chưa nội suy.

**Giấy phép**
- Trường licence trên Zenodo ghi CC BY 4.0; phần mô tả ghi CC-BY-SA.
- Bảng dẫn xuất phát hành theo CC BY-SA 4.0, kèm ghi công.

**Thời gian**
- Nhãn gốc là giờ địa phương, đánh dấu cuối khoảng; lùi 1 h về đầu khoảng.
- Giờ thiếu ngày đổi giờ mùa xuân được nội suy ≤ 2 h của L2 lấp.
- Trùng timestamp: lấy trung bình.

**Thời tiết**
- GHCN-Daily qua NCEI, chọn trạm có tên chứa tên tỉnh lỵ.
- Nhiều trạm thì lấy trạm có tỉ lệ ngày đủ 2015–2021 cao nhất; hoà thì lấy trạm đứng trước trong danh sách.
- Nhiệt độ: TAVG, thiếu thì (TMAX + TMIN)/2; nội suy ≤ 3 ngày.
- Palencia không có trạm nên bị loại (`R1/goiener_weather_stations.csv`).

## 2. Quần thể và chia
| Mục | Định nghĩa |
|---|---|
| NR (chính) | CNAE 4 chữ số không bắt đầu bằng 98. Gọi là "non-residential supply point", **không** gọi là "building" |
| HH | CNAE bắt đầu bằng 98. Báo riêng |
| CNAE trống | Loại |
| Chia | Tên tỉnh viết thường, bỏ dấu → SHA-256. Ký tự hex đầu ∈ {0–7}: giữ kín, còn lại: khám phá. Đạt ở lần thử đầu (k = 0): 18 tỉnh khám phá và 21 tỉnh giữ kín có điểm NR (`GOIENER_SPLIT_attempts.csv`) |
| Tự phát điện | `self_consumption_type` ∉ {rỗng, "0", "00"}. Coi "00"/"0" là "không tự tiêu thụ" theo bảng mã Tây Ban Nha (chưa kiểm trong phiên). Đọc nguyên văn "khác rỗng" thì thêm 2.276 điểm. Nhóm này bị loại khỏi placebo và báo riêng ở R-C |
| Mốc hợp đồng | Loại khỏi một cặp (y0, y1) nếu `contract_start_date` thuộc (01-01-y0, 31-12-y1] hoặc `contract_end_date` thuộc [01-01-y0, 31-12-y1) |
| Luật L2 | Nguyên văn PREREG_N01: che đoạn hằng > 24 h, số 0, số âm; nội suy ≤ 2 h; ngày hợp lệ khi đủ 24 h; năm đạt khi ≥ 90 % ngày hợp lệ và mỗi tháng ≥ 20 ngày. Mọi năm trong cặp (hoặc bộ năm) phải đạt |

**Số điểm sau lọc** (`R1/goiener_counts.csv`; giữ kín chỉ đếm)

| Cặp năm | NR khám phá | NR giữ kín | HH khám phá | HH giữ kín |
|---|---|---|---|---|
| 2018–2019 | 438 (6 tỉnh) | 137 (4 tỉnh) | 5.419 | 820 |
| 2016–2017 và 2017–2018 | 0 | 0 | 31 và 23 | 0 |
| 2016–2019 (đủ cả 4 năm) | 0 | 0 | 14 | 0 |
| 2019–2020 | 649 | 238 | 7.124 | 1.327 |
| 2020–2021 | 27 | 17 | 235 | 73 |

## 3. Mô hình và khoảng
- Đúng mô hình ngày và ba khoảng của bài chính, qua `p1_common.fit_direction` (s0_core), không chỉnh tham số.
- Kỳ báo cáo 12 tháng từ 01-01.
- q̂ = phần tử thứ ⌈(n+1)·0,95⌉ của |c|/h trên toàn bộ điểm khám phá đủ điều kiện, theo quần thể × phương pháp × chiều × cặp. Giá trị ở `QHAT_FIXED_GOIENER.csv`, kèm khoảng bootstrap theo cụm tỉnh (B = 2.000).
- Mức claim được = q̂·h / E_thực đo (%).
- **Bayes AR(1):** NR chạy toàn bộ. HH chạy trên mẫu con: ký tự hex đầu của SHA-256(mã điểm) ∈ {0, 1, 2}.
- Seed của Bayes: `20261130 + int(mã điểm[:6], 16) + 12.000.000` (+500.000 cho chiều ngược; R-M: +700.000 + số năm baseline).

## 4. Câu hỏi và luật (giữ kín)
| Mã | Loại | Luật / đầu ra |
|---|---|---|
| R-H1 | Xác nhận | Nguyên H1: cặp 2018–19, 12 tháng. Cả 6 cận trên Wilson 95 % (ASH, NW, BAY × hai chiều) < 70 %. NR quyết định; HH báo riêng cùng luật |
| R-H3 | Xác nhận | Nguyên H3: với q̂ cố định từ tỉnh khám phá (cùng quần thể, cặp, phương pháp, chiều), coverage gộp ở tỉnh giữ kín ∈ [90 %, 98 %]. Xét ASH, ước lượng điểm, cả hai chiều; NW, BAY báo kèm. Thêm Wilson và bootstrap theo cụm tỉnh giữ kín |
| R-H3b | Xác nhận | Nguyên H3b: mức claim được trung vị ≥ 15 % (ASH, hai chiều). Báo tứ phân vị và CI bootstrap theo điểm |
| R-T | Mô tả ghi trước | q̂ của cặp (y−1, y) ở tỉnh khám phá, áp vào cặp (y, y+1) ở tỉnh giữ kín, chiều xuôi. Số đếm cho thấy chỉ có y = 2018, chỉ HH: q̂ HH 2017–18 khám phá (n = 23) áp vào HH 2018–19 giữ kín. Cặp áp 2016–17, 2017–18 không có điểm giữ kín: ghi "không có dữ liệu" |
| R-X | Mô tả ghi trước | `QHAT_FIXED_N01.csv` (BDG2, K0, 12 tháng) áp nguyên vào NR giữ kín 2018–19 (HH báo kèm). Báo coverage |
| R-M | Mô tả ghi trước | Baseline 1/2/3 năm (2018; 2017–18; 2016–18; gộp ngày, một mô hình, không biến năm) dự báo 2019, trên cùng tập điểm đủ 2016–2019. **Giữ kín có 0 điểm, nên not run.** Không thay bằng phép khác |
| R-C | Mô tả ghi trước | Thay đổi đã biết, không gọi là placebo: cặp 2019→2020 và 2020→2021 (xuôi), và nhóm tự phát điện 2018–19 (hai chiều). Báo phân vị savings (% tiêu thụ) và tỉ lệ khoảng không chứa 0 |

Không thêm phép nào sau khi mở tập giữ kín. Ý mới ghi vào "đề xuất khám phá".

## 5. Lệch so với PREREG_N01
1. Dữ liệu khác: GoiEner thay BDG2. Đơn vị là điểm cấp điện, không phải toà. Thời tiết lấy từ trạm cấp tỉnh.
2. Cặp năm chính là 2018–19, không phải 2016–17. Đơn vị chia là tỉnh, không phải site.
3. Thêm hai luật loại (tự phát điện, mốc hợp đồng) và hai quần thể báo riêng.
4. Bayes AR(1) cho HH chạy trên mẫu con.
5. H2, H4 và các độ nhạy của PREREG_N01 không lặp lại ở đây.

## 6. Kết quả khám phá đã thấy trước khi viết
Xem `R1/explore/explore_summary.csv` (commit ở bước repo sau, cùng kết quả giữ kín). Các con số này đã được nhìn thấy, nên ngưỡng **không** lấy từ đây mà lấy nguyên từ PREREG_N01.

**Tóm tắt khám phá (cặp 2018–19, 12 tháng, xuôi / ngược):**

| Quần thể | Coverage danh nghĩa (ASH; NW; BAY) | q̂ ASH | Mức claim được trung vị, ASH |
|---|---|---|---|
| NR (n = 438, 6 tỉnh) | 53,2/54,3 %; 52,5/52,3 %; 56,6/54,1 % | 5,92 [cụm tỉnh 4,83–11,50] / 4,98 [4,72–6,97] | 49,3 / 39,5 % |
| HH (n = 5.419; BAY n = 1.022) | 49,8/49,6 %; 51,5/51,0 %; 54,8/54,4 % | 4,73 / 4,99 | 29,7 / 30,3 % |

- Các cặp trước 2018 chỉ có HH với n = 11–31 (xem `explore_summary.csv`).
