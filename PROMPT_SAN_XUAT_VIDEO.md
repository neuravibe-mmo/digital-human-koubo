# Bộ Prompt Mẫu Sản Xuất Video Theo Từng Bước

Tài liệu tra cứu nhanh mỗi lần tạo video bằng 2 skill `digital-human-koubo` và `finance-explainer` (bỏ qua các bước cài đặt).  
Mỗi bước đều có sẵn prompt copy-paste — bạn chỉ cần thay các phần trong ngoặc `[...]`.

> **Xem thêm quy trình chi tiết từng bước & lưu ý kỹ thuật:** [QUY_TRINH_SAN_XUAT_VIDEO.md](./QUY_TRINH_SAN_XUAT_VIDEO.md)

---

## Mục lục nhanh

- [Chạy nhanh 1 mạch (Bước 1 → Bước 5 dừng xuất cURL)](#chạy-nhanh-1-mạch-bước-1--bước-5-dừng-xuất-curl)
- [Bước 1: Chốt đề tài, phong cách & khung hình (`brief.json`)](#bước-1-chốt-đề-tài-phong-cách--khung-hình-briefjson)
- [Bước 2: Nghiên cứu dữ kiện → Viết kịch bản & chia đoạn](#bước-2-nghiên-cứu-dữ-kiện--viết-kịch-bản--chia-đoạn)
- [Bước 3: Tạo hình ảnh đầu vào (qua 2 API ảnh của bạn)](#bước-3-tạo-hình-ảnh-đầu-vào-qua-2-api-ảnh-của-bạn)
- [Bước 4: Chuẩn bị giọng nói (nếu tự thu âm hoặc TTS nháp)](#bước-4-chuẩn-bị-giọng-nói-bỏ-qua-nếu-dùng-grok-video-15-tự-sinh-tiếng)
- [Bước 5: Đóng gói tác vụ & Xuất cURL kiểm tra / Tạo video](#bước-5-đóng-gói-tác-vụ--xuất-curl-kiểm-tra--tạo-video)
- [Bước 6: Hậu kiểm từng đoạn, vá lỗi đọc sai & ghép trục hình-tiếng](#bước-6-hậu-kiểm-từng-đoạn-vá-lỗi-đọc-sai--ghép-trục-hình-tiếng)
- [Bước 7: Căn chữ, dựng đồ họa & trộn âm thanh trên Remotion](#bước-7-căn-chữ-dựng-đồ-họa--trộn-âm-thanh-trên-remotion)
- [Bước 8: Tạo ảnh bìa & ghép làm khung hình đầu tiên](#bước-8-tạo-ảnh-bìa--ghép-làm-khung-hình-đầu-tiên)
- [Ghi nhớ nhanh chuyển đổi chế độ trong `.env`](#ghi-nhớ-nhanh-chuyển-đổi-chế-độ-trong-env)

---

## Chạy nhanh 1 mạch (Bước 1 → Bước 5 dừng xuất cURL)

Dùng khi bạn đã biết rõ phong cách và muốn Agent tự chạy liền từ chốt `brief.json` → viết kịch bản → tạo ảnh bằng API của bạn → đóng gói tác vụ → dừng trước Renoise và in lần lượt toàn bộ lệnh `curl` đã điền đầy đủ nội dung thật:

```text
Dùng skill digital-human-koubo (dự án [ten-du-an]).
Chủ đề: [mô tả nội dung / dán văn bản gốc].
Phong cách: [A / B / C / D / E], tỷ lệ: [9:16 hoặc 16:9], thời lượng khoảng: [60 giây], MC: [mặc định / ảnh tại đường-dẫn].
Hãy tự chốt brief.json → viết script.json → sinh các ảnh cần thiết qua scripts/gen_image.py (IMAGE_PROVIDER=custom) → chạy build_tasks.py → dừng trước khi gọi Renoise (VIDEO_PROVIDER=inspect) và in ra lần lượt toàn bộ lệnh curl đã điền đầy đủ nội dung thật (bỏ qua API_KEY, ghi rõ từng ảnh/audio truyền kèm) cho tôi kiểm tra.
```

---

## Bước 1: Chốt đề tài, phong cách & khung hình (`brief.json`)

### Dùng `digital-human-koubo` (5 phong cách A/B/C/D/E)
```text
Dùng skill digital-human-koubo. Tôi muốn làm 1 video về chủ đề: [mô tả chủ đề / dán nội dung thô], đăng trên [TikTok / YouTube / Facebook], mục tiêu [giải thích / bán hàng / hướng dẫn]. Hãy chẩn đoán nội dung, gợi ý 2 phong cách phù hợp nhất và hỏi tôi chốt nhanh 4 thông số để tạo brief.json trong thư mục dự án [ten-du-an].
```

### Dùng `finance-explainer` (giải thích tài chính/công nghệ kiểu Tiểu Lin)
```text
Dùng skill finance-explainer. Hãy chấm điểm chủ đề [tên chủ đề tài chính/công nghệ] theo thẻ 5 tiêu chí và đề xuất cho tôi 3 phương án tiêu đề + thời lượng phù hợp ([2 phút bản test / 15 phút bản đầy đủ]).
```

---

## Bước 2: Nghiên cứu dữ kiện → Viết kịch bản & chia đoạn

### 2A. Tra cứu & lập bảng dữ kiện có nguồn *(dùng cho phong cách A / `finance-explainer`)*
```text
Hãy nghiên cứu chủ đề [tên chủ đề] và lập bảng sự thật facts.md có đầy đủ ngày tháng, con số chính xác, nguồn và URL gốc. Ghi rõ mục những điểm dễ nói nhầm. Chưa viết kịch bản vội, cho tôi duyệt facts.md trước.
```

### 2B. Viết kịch bản & chia đoạn (`script.json` / `episode.json`)
```text
Dựa trên brief.json (và facts.md nếu có), hãy viết kịch bản chi tiết cho dự án [ten-du-an] và xuất ra script.json (hoặc episode.json nếu dùng finance-explainer).
Yêu cầu:
- Chia mỗi đoạn khoảng 8–12 giây (tuyệt đối không quá 15 giây).
- Gắn rõ thẻ shot (full / pip / vlog / depth).
- Phiên âm các từ viết tắt, tên model, con số cho dễ đọc và tạo kèm bảng sub / disp.txt để hiển thị phụ đề đẹp.
- Tránh đặt từ khóa khó ngay chữ đầu tiên của đoạn 1.
Cho tôi duyệt kịch bản trước khi sang bước tiếp theo.
```

---

## Bước 3: Tạo hình ảnh đầu vào (qua 2 API ảnh của bạn)

### 3A. Text-to-Image (`/v1/images/generations` — định trang mới / sticker)
```text
Dùng scripts/gen_image.py (chế độ IMAGE_PROVIDER=custom) để tạo cho tôi:
1. Ảnh định trang MC tỷ lệ 16:9 size 2K lưu tại [du-an/assets/host.png]: [mô tả ngoại hình MC, bối cảnh phòng làm việc, chừa trống hai bên để đặt biểu đồ].
2. Bộ sticker [2x2 nền trắng / hoạt hình nền xanh lá thuần] tỷ lệ 1:1 size 2K lưu tại [du-an/assets/stickers_raw.png] về các ý: [liệt kê 4 ý].
```

### 3B. Image-to-Image (`/v1/images/edits` — 4 góc nhìn / ghép bối cảnh / giữ mặt gốc)
```text
Dùng scripts/gen_image.py với --ref [duong-dan-anh-goc.jpg] để [tạo ảnh 4 góc nhìn 16:9 / ghép nhân vật vào bối cảnh quán cà phê 9:16 / tạo ảnh định trang giữ nguyên khuôn mặt 16:9], size 2K, lưu ra [du-an/assets/output.png].
```

*(Nếu muốn tạo ảnh bằng Renoise thay vì API của bạn, thêm câu: `"Dùng IMAGE_PROVIDER=renoise cho bước tạo ảnh này và báo giá trước khi chạy."`)*

---

## Bước 4: Chuẩn bị giọng nói *(bỏ qua nếu dùng Grok Video 1.5 tự sinh tiếng)*

### 4A. Dùng file tự thu âm thật (khuyến nghị cho `finance-explainer` / Wan 3.0)
```text
Tôi đã thu âm xong tại [duong-dan/thu_am.m4a]. Hãy chạy align_recording.py để khớp với episode.json, tự cắt đoạn nói vấp, nén khoảng lặng, xuất voice/timings.json và báo cho tôi các đoạn nào bị cảnh báo ⚠ để tôi nghe lại.
```

### 4B. Tạo giọng nháp bằng MiMo
```text
Hãy dùng scripts/narrate_mimo.py tạo bộ audio nháp từ episode.json lưu vào thư mục voice/ để làm bản dựng thử.
```

---

## Bước 5: Đóng gói tác vụ & Xuất cURL kiểm tra / Tạo video

### 5A. Chế độ kiểm tra cURL (`VIDEO_PROVIDER=inspect` — đang bật mặc định)
```text
Hãy chạy build_tasks.py trên [du-an/script.json] (thêm --all-720p nếu MC có phóng to / cắt nửa thân) để tạo tasks.json (và lập thêm broll_tasks.json nếu có cảnh B-roll).
Sau đó kiểm tra VIDEO_PROVIDER=inspect, dừng ngay trước bước gọi Renoise và chạy export_renoise_curl.py để trả về lần lượt toàn bộ lệnh curl đã điền đầy đủ nội dung thật (bỏ qua API_KEY của Renoise), ghi chú rõ từng ảnh/audio truyền kèm.
```

### 5B. Khi muốn gọi Renoise tạo video thật (`VIDEO_PROVIDER=renoise`)
```text
Chạy bước tạo video bằng Renoise (VIDEO_PROVIDER=renoise): gọi estimate_cost báo giá toàn bộ tasks.json cho tôi xác nhận trước. Sau khi tôi đồng ý, hãy tạo thử đoạn 1 trước để tôi duyệt khuôn mặt, giọng nói và khẩu hình; đạt mới chạy tiếp các batch còn lại (10 đoạn/lần) và tải về bằng rangedl.py.
```

---

## Bước 6: Hậu kiểm từng đoạn, vá lỗi đọc sai & ghép trục hình-tiếng

*(Chạy sau khi đã có đủ các file video `.mp4` từng đoạn trong thư mục dự án)*

```text
Các đoạn video .mp4 đã có đủ tại [du-an/raw_clips/] (kèm ids.json). Hãy thực hiện:
1. Rút 4 khung hình mỗi đoạn để kiểm tra xem có đoạn nào bị lỗi hình hoặc AI tự đốt phụ đề rác không.
2. Chạy assemble.py ghép thành cut/joined.mov và xác nhận độ dài hình khớp tuyệt đối độ dài tiếng.
3. Chạy misread_check.py (không truyền nguyên văn kịch bản vào prompt Whisper) liệt kê các chữ nghi đọc sai để tôi nghe xác nhận, rồi vá nguyên câu tại điểm ngắt nghỉ bằng patch_words.py nếu cần.
```

---

## Bước 7: Căn chữ, dựng đồ họa & trộn âm thanh trên Remotion

```text
Hãy dựng hoàn chỉnh video cho dự án [ten-du-an] theo đúng brief.json:
1. Chạy align.py xuất tl.json (và cutout_video.py cho các đoạn depth cần chữ chạy sau lưng nhân vật).
2. Khởi tạo dự án Remotion theo mẫu [huazi-916 / lin-169 / finance-explainer], gắn bộ đóng gói đồ họa mặc định, bổ sung thêm [nếu có: bản đồ, comment bay, thẻ số liệu, ảnh bằng chứng tại ...].
3. Đặt track hình MC ở chế độ muted, đồng bộ âm sắc giọng nói bằng voicefx/unify.py, xếp SFX (lin_sfx.py) nổi hơn nền 8–10 dB, trộn BGM (lin_mix.py) nén dưới giọng ~20 dB và chuẩn hóa tổng đạt -16 LUFS.
4. Rút khung đầu, giữa và khung chuyển cảnh để kiểm tra không che chữ, không bóng mờ, đo lệch tiếng-hình < 10 ms, sau đó render ra out/thanh_pham.mp4.
```

---

## Bước 8: Tạo ảnh bìa & ghép làm khung hình đầu tiên

```text
Hãy làm ảnh bìa cho out/thanh_pham.mp4:
1. Chạy make_cover.py --candidates rút 12 khung hình ứng viên để tôi chọn khung mặt MC đẹp nhất (cười/khép miệng tự nhiên, mắt mở rõ).
2. Sau khi tôi chọn, tạo cover.json (tiêu đề móc câu ≤ 8 chữ, câu nhấn ≤ 6 chữ, tối đa 3 tag và 2 ảnh bằng chứng tại [duong-dan-anh] nếu có) rồi xuất bản [16:9 / 9:16 / 3:4].
3. Chạy cover_first.py ghép ảnh bìa đứng yên 0.5 giây ở đầu video, kiểm tra 3 mốc 0s / 0.45s / 0.55s rồi xuất file bàn giao cuối cùng (giữ riêng 1 bản _khong_bia.mp4).
```

---

## Ghi nhớ nhanh chuyển đổi chế độ trong `.env`

| Biến trong `.env` | Giá trị | Tác dụng |
|---|---|---|
| `IMAGE_PROVIDER` | `custom` *(mặc định)* | Tạo ảnh qua 2 API của bạn (`/v1/images/generations` & `/v1/images/edits`), 0 credit Renoise |
| `IMAGE_PROVIDER` | `renoise` | Dùng lại các model tạo ảnh của Renoise (GPT Image 2.5 / Seedream 5.0 Pro / `grok-image`) |
| `IMAGE_API_BASE_URL` | `https://neuravibemmo.dpdns.org` | Dùng server online mặc định (đổi thành `http://127.0.0.1:5918` khi chạy local) |
| `VIDEO_PROVIDER` | `inspect` *(đang bật)* | Chạy hết các bước chuẩn bị rồi **dừng trước Renoise** và in tuần tự toàn bộ `curl` đã điền đầy đủ dữ liệu thật (bỏ `API_KEY`) |
| `VIDEO_PROVIDER` | `renoise` | Chạy tạo video thật qua Renoise MCP |
