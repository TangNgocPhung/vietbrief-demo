# Kịch bản thuyết trình 5 phút + 5 phút demo

File slide: `NHOM_3_NLP_rut_gon_5_phut.pdf` có 13 slide, rút từ 51 slide gốc. Các slide được giữ nguyên thiết kế; số trang đã đánh lại thành x/13.

## Phần 1: Nói trong khoảng 5 phút (khoảng 4 phút 50 giây)

| # | Slide (trang gốc) | Thời lượng | Ý chính cần nói |
|---|---|---|---|
| 1 | Trang bìa (1) | 10 giây | Tên đề tài, Nhóm 3, giảng viên hướng dẫn. |
| 2 | Mục tiêu & câu hỏi nghiên cứu (4) | 30 giây | Xây Transformer từ đầu và fine-tune mT5-small, ViT5-base. Trả lời 4 câu hỏi CH1–CH4; slide 11 sẽ trả lời lại đúng 4 câu này. |
| 3 | Quy trình thực nghiệm (18) | 25 giây | 5 bước: dữ liệu dùng chung → 3 mô hình → chọn checkpoint bằng ROUGE-L trên cùng 500 ID Validation → sinh Test với cùng cấu hình beam search → đánh giá thống nhất. |
| 4 | Bộ dữ liệu XL-Sum (19) | 20 giây | BBC tiếng Việt, mỗi bài có 1 câu tóm tắt. Sau làm sạch còn 32.084 / 4.013 / 4.013 mẫu; chỉ loại 27 mẫu Train. Test không dùng để chọn checkpoint. |
| 5 | Giới hạn token & tỷ lệ bị cắt (22) | 30 giây | Cả 3 mô hình dùng 512 token đầu vào, 128 token đích. Tokenizer mT5 tách tiếng Việt dài hơn ViT5 khoảng 1,8 lần, nên 91% bài bị cắt và mT5 chỉ đọc được khoảng nửa bài. Đây là yếu tố gây nhiễu chính. |
| 6 | Transformer huấn luyện từ đầu (23) | 25 giây | 4+4 lớp, d_model 384, 6 đầu, SentencePiece 16k, khoảng 22,7 triệu tham số. Tự cài beam search; đã kiểm tra attention khớp SDPA. |
| 7 | Cấu hình của lần chạy có kết quả (32) | 20 giây | Từ đầu: 20 epoch, LR 5×10⁻⁴. mT5/ViT5: 3 epoch, LR 5×10⁻⁵, batch hiệu dụng 16. Cùng seed 42, cùng tiêu chí chọn checkpoint. |
| 8 | ROUGE trên Test (37) | 35 giây | ViT5 dẫn đầu cả 3 chỉ số (ROUGE-L 27,73). Mô hình từ đầu 20,47 vượt mT5 18,62. Cả ba đều hơn baseline Lead-1 (ROUGE-L 15,71, trong notebook). |
| 9 | BLEU & BERTScore (38) | 20 giây | Thứ hạng giữ nguyên: ViT5 > từ đầu > mT5. BERTScore 90,88 không có nghĩa là 90,88% thông tin đúng. |
| 10 | ROUGE cao vẫn sai dữ kiện (44) | 30 giây | Ví dụ: "Phó Giám đốc" thay cho "Giám đốc", "18 người" thay cho "5 người" mà ROUGE-L vẫn 68–83. Chỉ số tự động không thay được việc kiểm tra tên riêng và số liệu. |
| 11 | Thảo luận theo câu hỏi nghiên cứu (50) | 35 giây | CH1: mô hình từ đầu vượt mT5 nhưng còn kém ViT5 7,26 điểm. CH2: ViT5 thắng. CH3: ViT5 tốn thời gian train nhất (khoảng 507 phút so với 310 phút của mT5 và 49 phút của mô hình từ đầu) nhưng suy luận nhanh hơn mT5 (0,60 so với 0,91 giây/mẫu). CH4: cần kiểm tra thủ công. |
| 12 | Demo VietBrief (mới) | 10 giây | "Bây giờ nhóm demo trực tiếp." Chuyển sang trình duyệt. |
| 13 | Cảm ơn (51) | – | Mở lại sau demo để nhận câu hỏi. |

### Các slide đã bỏ và lý do

- **2, 7, 17, 29**: slide chia chương, tốn thời gian chuyển trang.
- **3, 5, 6, 16**: lý do chọn đề tài, ý nghĩa, nghiên cứu liên quan. Phần này nói gộp trong 1 câu ở slide 2.
- **8–15**: lý thuyết (Transformer, attention, T5, chỉ số). Hội đồng đã biết; nếu bị hỏi thì mở PDF gốc.
- **20, 21, 30, 31**: chi tiết làm sạch và độ dài dữ liệu. Các số chính đã có ở slide 4 và 5.
- **24–28**: siêu tham số chi tiết. Slide 7 (trang gốc 32) đã gộp đủ cho cả 3 mô hình.
- **33–36**: đường loss và overfitting. Nếu được hỏi: val loss của mô hình từ đầu thấp nhất ở epoch 8, nhưng chọn epoch 12 vì ROUGE-L cao nhất.
- **39–43, 45**: giải thích chi tiết, chi phí, chấm mù, distinct-1. Các số chi phí được nói miệng ở slide 11.
- **46–49**: mô tả demo và giới hạn. Demo trực tiếp thay cho các slide này. Slide 46 gốc cũng đã cũ: bản demo hiện tại đã có chế độ So sánh mT5 & ViT5.

Nên giữ PDF gốc 51 trang làm slide dự phòng khi trả lời câu hỏi.

## Phần 2: Demo 5 phút

**Chuẩn bị trước buổi thuyết trình:**

- Nhấp đúp `start-demo.bat` rồi mở `http://127.0.0.1:8765`.
- Chạy thử một lần để nạp mô hình, vì suy luận trên CPU chậm.
- Mở sẵn một tab dự phòng: <https://tangngocphung.github.io/vietbrief-demo/>. Bản này chỉ có chế độ Trích xuất câu.

| Thời gian | Thao tác | Lời nói |
|---|---|---|
| 0:00–0:30 | Giới thiệu giao diện: Nhập bài → Chọn phương pháp → Đọc và đối chiếu. | "VietBrief nạp đúng checkpoint best của mT5 và ViT5 từ notebook." |
| 0:30–2:00 | Mở **Thư viện bài mẫu**, chọn 1 trong 3 bài lấy từ Test XL-Sum (có sẵn tham chiếu). Bật **So sánh mT5 & ViT5**, bấm **Tạo bản tóm tắt**. | Trong lúc chờ: "Hai mô hình dùng cùng cấu hình sinh: beam 4, tối đa 128 token." |
| 2:00–3:30 | Mở **Mở rộng kết quả** để xem hai bản tóm tắt cạnh nhau. Chỉ bảng đối chiếu: *Token đầu vào* và *Token được đọc*, thời gian, ROUGE-1/2/L. | "mT5 bị cắt nhiều hơn nên đọc ít nội dung hơn. Điều này khớp với slide 5." |
| 3:30–4:30 | Nếu có **cờ chuỗi số mới**, chỉ vào cờ đó. Sau đó dán một bài báo mới (không có tham chiếu) và chạy ViT5. | "Cờ chỉ nhắc rà soát, không kết luận đúng hay sai. Đây là bài học ở slide 10." |
| 4:30–5:00 | Tóm lại. Mở slide 13 (Cảm ơn). | "ViT5 là lựa chọn đề xuất; mô hình từ đầu rẻ và nhanh nhất nhưng chất lượng thấp hơn." |

**Nếu mô hình lỗi hoặc quá chậm:** bấm **Dừng chờ** (kết quả đã xong vẫn được giữ lại), rồi chuyển sang tab GitHub Pages và demo chế độ Trích xuất câu.
