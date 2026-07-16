# Organic Signal — Tổng quan project

Dashboard theo dõi tăng trưởng organic tự động cho team Marketing, thay thế việc tự kéo số liệu tay từ GA4/GSC/Ahrefs mỗi kỳ báo cáo. Toàn bộ số liệu đồng bộ tự động theo lịch, không cần nhập tay.

Gồm 5 phần (build theo tuần, ra từng phần một):

| Phần | Nguồn data | Trạng thái |
|---|---|---|
| 1. Site Audit | Ahrefs | Chưa xây dựng |
| 2. SEO Health | GSC | Chưa xây dựng |
| 3. Backlink | Ahrefs | Chưa xây dựng |
| 4. Keyword | Ahrefs + GSC | ✅ Đã xây dựng |
| 5. AI Search Visibility | Ahrefs Brand Radar | Chưa xây dựng |

---

## 4. Keyword

### Đang track gì

Theo dõi hiệu suất từ khóa organic (SEO) của 2 domain: **eximagent.ai** (trang công ty) và **eximgpt.com** (sản phẩm AI), tự động đồng bộ từ Ahrefs + Google Search Console.

- **Quy mô & thứ hạng**: tổng số từ khóa đang lên hạng, phân bố theo nhóm vị trí (Top 3 / 4-10 / 11-20 / 21-50 / 51-100).
- **Biến động**: số từ khóa đang tăng hạng / giảm hạng, số từ khóa "gần lên trang 1" (striking-distance, hạng 11-20).
- **Giá trị kinh doanh**: ước tính traffic organic, và **Keyword Value** — giá trị thực quy từ click thật x tỷ lệ chuyển đổi của trang, để biết từ khóa nào thực sự ra signup/doanh thu.
- **Vấn đề kỹ thuật SEO**: **Cannibalization** — phát hiện khi nhiều trang trên cùng site tự cạnh tranh nhau cho cùng 1 từ khóa.

Xem/lọc theo: quốc gia, trang đang rank, domain, khoảng thời gian (7/28/90 ngày, so với kỳ trước).

### Các tính năng trên giao diện

![Keyword Explore dashboard](screenshots/keyword-explore-dashboard-enriched.png)

- **Time range** ("Last 28 Days") — chọn khoảng thời gian xem dữ liệu: 7, 28, hoặc 90 ngày gần nhất. Mũi tên `<` `>` để dịch cả khoảng thời gian lùi/tiến. Click "UTC" để đổi timezone.
- **"as of latest day end"** — mốc "hiện tại" tính đến hết ngày gần nhất đã có đầy đủ dữ liệu.
- **Comparing** — bật/tắt so sánh với kỳ trước. Khi bật, hiện **"Previous period"** — kỳ dùng để so sánh (mặc định là khoảng liền trước, cùng độ dài). Đây là cái tạo ra mức chênh lệch (số tuyệt đối + phần trăm) trong mỗi ô chỉ số.
- **Filter** (dấu +) — thu hẹp phạm vi xem theo điều kiện cụ thể (VD: chỉ xem USA, chỉ xem Top 3).
- **"All Measures"** — chọn chỉ số nào hiển thị (mặc định đủ 9 chỉ số: Organic Keywords, Top 3, Top 10, Striking-Distance, Improved, Declined, Estimated Traffic, Keyword Value, Cannibalized Keywords).
- **"by day"** — đổi độ chi tiết biểu đồ xu hướng: theo ngày/tuần/tháng.
- Mỗi ô chỉ số = giá trị hiện tại + mini biểu đồ xu hướng. Hover vào hiện tooltip so sánh theo ngày, kèm link **"Explain"** — AI giải thích vì sao số liệu thay đổi tại điểm đó.
- **"Dimensions"** (góc trên bên phải) — chọn xem breakdown theo chiều nào (nhóm vị trí, quốc gia, trang đang rank, từ khóa, domain). Mỗi bảng dạng leaderboard, kèm mức chênh lệch so với kỳ trước. Trong bảng "Ranking Page", bấm thẳng vào URL để mở trang đó.
- **Explore / Pivot** (2 tab góc trên phải) — "Explore" là chế độ mặc định (biểu đồ + bảng breakdown); "Pivot" chuyển sang bảng tùy chỉnh kiểu Excel, tự kéo-thả chiều dữ liệu/chỉ số vào Rows/Columns.
- **"Model Data X of Y rows"** (cuối trang) — số dòng dữ liệu gốc đang dùng, mở rộng xem được bảng raw.
- **Export** — tải toàn bộ dữ liệu đang xem ra file.

### Xem chi tiết từng từ khóa (drill-down)

![Keyword drill-down table](screenshots/keyword-drilldown-by-keyword-dimension.png)

Bấm **"Dimensions"** → bật hiện chiều **"Keyword"** (đang ẩn mặc định) → có ngay bảng liệt kê từng từ khóa riêng lẻ kèm số liệu. Muốn xem đầy đủ nhiều chỉ số cùng lúc cho từng từ khóa thì dùng **Pivot**, kéo "Keyword" vào Rows và các chỉ số muốn xem vào Columns.

---

## 1, 2, 3, 5. Các phần còn lại

Chưa xây dựng — sẽ cập nhật tài liệu này khi từng phần được build, theo đúng thứ tự build sequence trong `dev/rill-dashboard-handoff-v2.md` (Site Audit + SEO Health → Backlink → AI Search Visibility).
