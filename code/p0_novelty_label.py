"""Gán nhãn TRÙNG / GẦN / NGOẠI VI. Nhãn tay (LLM đọc tựa + abstract trong CSV đã lọc) cho các dòng có trong LABELS; còn lại gán theo luật."""
import pandas as pd, pathlib
LIT = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/lit")
LABELS = {
 "10.1016/j.enbuild.2019.03.041": ("TRÙNG", "Cùng câu hỏi E1: đánh giá độ đúng của khoảng savings (ASHRAE G14 + 1 phương pháp) trên dữ liệu thật 69 toà; thấy đánh giá thấp bất định (abstract OSTI); chưa rõ có cách sửa."),
 "10.48550/arxiv.2607.25382": ("GẦN", "Cùng phương pháp (ASHRAE-14, NW, Bayes AR(1)) và cùng metric ICP/Winkler nhưng trên 3.000 nhà mô phỏng; tự nêu việc kiểm trên dữ liệu thật là hướng mở (p.18)."),
 "10.1016/j.apenergy.2026.127784": ("GẦN", "Dùng bộ dữ liệu công khai 639 toà × 2 năm (nhiều khả năng BDG2) cho thấy M&V truyền thống sai lệch do non-routine events; so độ chính xác điểm, abstract không nêu coverage khoảng."),
 "10.1016/j.enbuild.2026.117318": ("GẦN", "LBNL (Granderson) phát hiện non-routine events trong ước lượng savings — cơ chế gần với 'trôi giữa năm' của N01; không phải audit coverage (chỉ có tựa, chưa abstract)."),
 "10.20357/b7hs42": ("GẦN", "LBNL: non-routine events làm tăng bất định savings trong M&V dựa trên meter; nêu nhu cầu phát hiện NRE, không đo coverage trên tập lớn."),
 "10.1016/j.enbuild.2021.111054": ("GẦN", "Đánh giá khả năng các mô hình baseline ước lượng savings (E&B 2021); chưa có abstract, cần đọc để biết có đo bất định/coverage không."),
 "10.1016/j.enbuild.2026.117664": ("GẦN", "Xác minh savings xác suất (probabilistic verification) bằng chọn ngày tham chiếu; có thể báo coverage khoảng — chưa có abstract."),
 "10.3390/en15103534": ("GẦN", "Rouchier 2022: Bayesian workflow tính bất định savings cho mọi mô hình; 1 toà (LBNL Building 6), không kiểm coverage trên nhiều toà (đã đọc PDF p.9–12)."),
 "10.3390/en14051481": ("GẦN", "Bayesian probabilistic forecasting cho behavioral M&V trên 120 căn hộ thật; khoảng dự báo nhưng không kiểm coverage của savings tích luỹ."),
 "10.1088/1361-6501/aebdbc": ("GẦN", "Conformal có hiệu chỉnh block cho baseline M&V khi exchangeability giữa hai kỳ bị phá; chỉ trên mô phỏng LNG 180 ngày, không phải toà nhà."),
 "10.2172/1575235": ("NGOẠI VI", "Báo cáo dự án LBNL về M&V 2.0 chi phí thấp; trọng tâm triển khai/thị trường, không audit coverage."),
 "10.1201/9781003011613-15": ("NGOẠI VI", "Chương sách nêu công thức FSU; nguồn thuật ngữ, không có kiểm chứng thực nghiệm."),
 "10.20357/b71w20": ("NGOẠI VI", "Hướng dẫn non-routine adjustment cho static factors; quy trình, không đo coverage."),
 "10.1016/j.rser.2020.110027": ("NGOẠI VI", "Review phương pháp định lượng savings; tổng quan, không có audit mới."),
 "10.1016/j.buildenv.2024.112346": ("NGOẠI VI", "So sánh phương pháp đánh giá savings sau triển khai thực địa (Saloux); chưa có abstract, nhiều khả năng ít toà."),
 "10.1016/j.apenergy.2021.117502": ("NGOẠI VI", "Phương pháp M&V dựa clustering, thử trên dữ liệu mô phỏng; độ chính xác điểm, không coverage."),
 "10.1109/iisa71656.2026.11705506": ("NGOẠI VI", "Bayes M&V với dữ liệu tháng; ca nghiên cứu, không audit coverage."),
 "10.52254/1857-0070.2026.4-72.06": ("NGOẠI VI", "Khung M&V có bất định dùng cross-validation trên 1 toà, dữ liệu tháng."),
 "10.1088/1755-1315/410/1/012057": ("NGOẠI VI", "So sánh 3 mô hình baseline (linear, SR, XGBoost) từ góc nhìn người làm; không coverage."),
 "10.1016/j.jobe.2024.111016": ("NGOẠI VI", "So sánh baseline thống kê vs ML cho post-retrofit; độ chính xác điểm."),
 "10.7146/aul.455.c214": ("NGOẠI VI", "Bất định đo demand-flexibility theo lựa chọn baseline; khác đối tượng (sự kiện DR ngắn)."),
 "10.1016/j.rser.2022.112748": ("NGOẠI VI", "Bất định dự báo savings cho U-value cửa sổ; mô hình vật lý, không meter."),
 "10.5281/zenodo.4695122": ("NGOẠI VI", "Deliverable công cụ eensight cho M&V tự động; công cụ, không audit."),
 "10.1007/978-3-031-69626-8_101": ("NGOẠI VI", "Khung M&V cho cụm toà; quy trình, chưa thấy kiểm coverage."),
 "10.3390/en15217824": ("NGOẠI VI", "Review phương pháp data-driven cho M&V; tổng quan."),
    "10.1016/j.energy.2025.139292": ("GẦN", "Cùng nhóm PolyU với Xiao 2026: nối baseline data-driven với bất định savings cho retrofit (Energy 2025); closed, không abstract — nội dung UNVERIFIED, phải đọc."),
}
MANUAL_ROWS = [dict(doi="10.1016/j.energy.2025.139292", year=2025, title="Bridging the gap between data-driven baselines and energy saving uncertainty for building retrofit",
                    venue="Energy", cited_by=3, oa_status="closed", score=0, source="frontier_db(p0_venue_near)", openalex_id="")]
f = pd.read_csv(LIT / "novelty_filtered_N01.csv")
ex = pd.read_csv(LIT / "novelty_extra_N01.csv"); ex = ex[ex.doi.isin(LABELS) & ~ex.openalex_id.isin(f.openalex_id)].drop(columns=["abstract"])
d = pd.concat([f, ex, pd.DataFrame(MANUAL_ROWS)], ignore_index=True)
d["label"] = [LABELS[x][0] if x in LABELS else "NGOẠI VI" for x in d.doi.fillna("")]
d["reason"] = [LABELS[x][1] if x in LABELS else "Theo tựa/abstract: không kiểm coverage khoảng savings trên nhiều meter thật (ca đơn lẻ, mô phỏng, hiệu chỉnh mô hình hoặc khác đối tượng)." for x in d.doi.fillna("")]
d["label_source"] = ["llm_read_title_abstract" if x in LABELS else "rule_keyword_score" for x in d.doi.fillna("")]
cols = ["label", "reason", "label_source", "doi", "year", "title", "venue", "cited_by", "oa_status", "score", "source", "openalex_id"]
d = d[cols].sort_values(["label", "score"], key=lambda s: s.map({"TRÙNG": 0, "GẦN": 1, "NGOẠI VI": 2}) if s.name == "label" else -s)
d.to_csv(LIT / "novelty_scan_N01.csv", index=False, encoding="utf-8-sig")
print(d.label.value_counts()); print("TRÙNG/GẦN thiếu DOI:", ((d.label != "NGOẠI VI") & d.doi.isna()).sum(), "| tổng", len(d))
