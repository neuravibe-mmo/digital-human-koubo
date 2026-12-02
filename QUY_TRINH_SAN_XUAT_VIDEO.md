# Tài Liệu Quy Trình Sản Xuất Video Bằng Bộ Skill `digital-human-koubo` & `finance-explainer`

Tài liệu này mô tả chi tiết quy trình sản xuất video từ đầu đến cuối cho cả hai skill đang được nạp trong workspace, bao gồm **yêu cầu đầu vào/đầu ra**, **lệnh thực thi**, **cấu hình kết hợp API tạo ảnh tự host + chế độ dừng xuất cURL Renoise**, và **các lưu ý / lỗi thực tế cần tránh** ở từng bước.

---

## Mục lục

1. [Tổng quan 2 Skill & Kiến trúc hệ thống](#1-tổng-quan-2-skill--kiến-trúc-hệ-thống)
2. [Các nguyên tắc đỏ (Bắt buộc tuân thủ)](#2-các-nguyên-tắc-đỏ-bắt-buộc-tuân-thủ)
3. [Bước 0: Chuẩn bị môi trường & cấu hình `.env`](#3-bước-0-chuẩn-bị-môi-trường--cấu-hình-env)
4. [Luồng 1: Quy trình chi tiết với `digital-human-koubo` (8 bước)](#4-luồng-1-quy-trình-chi-tiết-với-digital-human-koubo-8-bước)
5. [Luồng 2: Quy trình chi tiết với `finance-explainer` (8 bước)](#5-luồng-2-quy-trình-chi-tiết-với-finance-explainer-8-bước)
6. [Bảng tra cứu lỗi thường gặp & cách xử lý](#6-bảng-tra-cứu-lỗi-thường-gặp--cách-xử-lý)

---

## 1. Tổng quan 2 Skill & Kiến trúc hệ thống

### 1.1. Khi nào dùng Skill nào?

| Skill | Đối tượng sử dụng | Thời lượng & Khung hình | Điểm mạnh chính |
|---|---|---|---|
| **`digital-human-koubo`** | Video người ảo nói chuyện đa mục đích: giải thích, bán hàng/review, phân tích ra mắt sản phẩm, hướng dẫn từng bước, đa ngôn ngữ | 30 giây – 20 phút (`9:16` hoặc `16:9`) | 5 phong cách dựng (A/B/C/D/E), 48 component đóng gói đồ họa (chữ sau lưng nhân vật, bản đồ,彈幕/comment bay, bảng tổng kết...), tự động tạo ảnh bìa gắn khung đầu tiên |
| **`finance-explainer`** | Video giải thích chuyên sâu về tài chính / công nghệ / doanh nghiệp theo cấu trúc kiểu "Tiểu Lin nói" | 2 – 25 phút (`16:9` ngang) | Chấm điểm đề tài, bảng dữ kiện có nguồn URL, 3 khung kịch bản chuyên sâu, tự thu âm khớp nhảy cảnh hoặc TTS nháp, sân khấu biểu đồ 2 chủ đề |

### 1.2. Phân công công cụ trong kiến trúc hiện tại

| Khâu sản xuất | Công cụ đang cấu hình | Ghi chú |
|---|---|---|
| Nghiên cứu, viết kịch bản, chia đoạn | Agent + Python local (`research.py`, `build_tasks.py`) | Chạy local, không tốn credit Renoise |
| **Tạo ảnh** (4 góc nhìn, ghép bối cảnh, định trang MC, sticker) | **Mặc định: Custom Image API** (`scripts/gen_image.py` → `/v1/images/generations` & `/v1/images/edits`)<br>**Dự phòng:** Renoise (GPT Image 2.5 / Seedream 5.0 Pro / `grok-image`) | Chuyển đổi qua `IMAGE_PROVIDER=custom\|renoise` trong `.env` |
| **Tạo video** (Talking-head Grok 1.5 / Wan 3.0 & B-roll Wan 3.0) | **Đang bật: Chế độ kiểm tra (`VIDEO_PROVIDER=inspect`)** — dừng trước bước gọi Renoise và xuất tuần tự toàn bộ `curl` đã điền đầy đủ dữ liệu thật (không kèm `API_KEY`)<br>**Khi chạy thật:** `VIDEO_PROVIDER=renoise` | Chuyển đổi qua `VIDEO_PROVIDER=inspect\|renoise` trong `.env` |
| Căn chữ, nghe kiểm tra đọc sai, vá từ | `whisper.cpp` local + Xiaomi MiMo (khi cần vá câu đọc sai / TTS nháp) | Chạy local (trừ MiMo nếu dùng vá giọng) |
| Tách nền chữ sau lưng, tách phông xanh, cắt sticker | Python (PIL/numpy) + Apple Vision (`cutout_video.py`) | Chạy local 100% |
| Dựng phim, hiệu ứng, phụ đề, trộn nhạc, xuất video & ảnh bìa | **Remotion 4** + **ffmpeg** + **earshot** (`make_cover.py`, `cover_first.py`) | Chạy local 100% |

---

## 2. Các nguyên tắc đỏ (Bắt buộc tuân thủ)

1. **Không mạo danh người thật**:
   - Chỉ dùng nhân vật người ảo nguyên bản (tạo bằng text) hoặc ảnh/giọng của chính bạn hay người đã đồng ý rõ ràng.
   - Tuyệt đối không dùng khuôn mặt, giọng nói nhân bản, bối cảnh y hệt hoặc câu cửa miệng nguyên văn của nhà sáng tạo có thật. Chỉ học cấu trúc và kỹ thuật dựng.
2. **Gắn nhãn nội dung AI**:
   - Video thành phẩm mặc định gắn dòng chú thích `"内容由 AI 数字人演绎"` (Nội dung do người ảo AI thể hiện); cảnh B-roll/động vật do AI tạo gắn góc `"AI 生成"`.
   - Nếu bạn yêu cầu bỏ chữ trên khung hình, vẫn phải tích chọn khai báo nội dung AI khi đăng lên nền tảng.
3. **Mọi con số đều phải có nguồn (đặc biệt với `finance-explainer` và phong cách A)**:
   - Số liệu đưa vào kịch bản phải đối chiếu được trong `facts.md` (ghi rõ ngày + nguồn + URL). Không bịa số; điều gì không tra được thì để MC nói thẳng *"phần này chưa có số liệu chính thức"*.
   - Đánh giá sản phẩm bên thứ ba phải có nguồn hoặc ghi rõ *"ý kiến người dùng / trải nghiệm cá nhân"*.
4. **Kiểm soát chi phí credit trước khi gọi Renoise thật**:
   - Khi `VIDEO_PROVIDER=renoise`, trước mọi lệnh `create_tasks` phải báo rõ: **số đoạn · tổng số giây · model · dự toán credits · số dư hiện tại** và đợi bạn xác nhận.
   - Luôn quay thử **đoạn 1** (hoặc 10 giây mẫu) để duyệt âm sắc, khẩu hình, ngoại hình trước khi chạy hàng loạt.
   - Với chế độ lip-sync theo audio (Wan 3.0): chỉ tạo video sau khi **file audio đã chốt hoàn toàn**, tránh trả tiền 2 lần.

---

## 3. Bước 0: Chuẩn bị môi trường & cấu hình `.env`

### Yêu cầu
1. **Cấu hình file `.env` ở thư mục gốc workspace** (`/Users/hoangkien/Project/project-human-koubo/.env`):
   ```dotenv
   # Tạo ảnh: custom (dùng 2 API của bạn) | renoise
   IMAGE_PROVIDER=custom
   IMAGE_API_BASE_URL=https://neuravibemmo.dpdns.org   # hoặc http://127.0.0.1:5918 khi chạy proxy local
   IMAGE_API_KEY=sk-...
   IMAGE_API_MODEL=gemini-pro                          # gemini-pro | gemini-flash | gemini-flash-thinking | gemini-flash-lite

   # Tạo video: inspect (dừng trước Renoise & xuất cURL đầy đủ) | renoise (chạy Renoise thật)
   VIDEO_PROVIDER=inspect
   ```
2. **Kiểm tra cấu hình tạo ảnh & chế độ video**:
   ```bash
   python3 .agents/skills/digital-human-koubo/scripts/gen_image.py --check
   python3 .agents/skills/digital-human-koubo/scripts/export_renoise_curl.py --check
   ```
3. **Kiểm tra công cụ máy local** (bắt buộc khi đến bước ghép, căn chữ và dựng Remotion):
   ```bash
   bash .agents/skills/digital-human-koubo/scripts/doctor.sh
   ```
   Cần có đủ: `ffmpeg`, `python3` (+ `numpy`, `Pillow`), `node >= 18`, `whisper-cli` (`whisper.cpp`) và model `ggml-medium-q5_0.bin` (đặt tại `~/models/` hoặc đặt biến `WHISPER_MODEL`).
4. **Khóa nghiên cứu / stock (chỉ cần cho `finance-explainer`)**:
   - Lưu trong `~/.config/xiaolin-explainer/keys.env` (`EXA`, `TAVILY`, `SERPER`, `FIRECRAWL`, `UNSPLASH`, tùy chọn `PEXELS`, `PIXABAY`).
5. **Khóa Xiaomi MiMo (tùy chọn — chỉ cần khi vá câu đọc sai hoặc làm giọng nháp)**:
   - Lưu trong `~/.config/ai-teardown/mimo.env`.

### Lưu ý
- **Không commit file `.env`** chứa API key vào Git (file `.gitignore` ở cả workspace lẫn `digital-human-koubo/` đã chặn sẵn `.env`).
- Chỉ cần cài Remotion 1 lần: script `new_edit.sh` / `setup_engine.sh` sẽ ưu tiên sao chép `node_modules` từ dự án Remotion có sẵn trên máy (`cp -c`) trước khi chạy `npm install`.

---

## 4. Luồng 1: Quy trình chi tiết với `digital-human-koubo` (8 bước)

### Bước 1: Chẩn đoán nội dung, chọn phong cách & lập `brief.json`

- **Yêu cầu**:
  - Bạn cung cấp chủ đề, văn bản gốc hoặc tư liệu (ảnh chụp sản phẩm, demo, số liệu).
  - Agent chẩn đoán nhanh loại nội dung, gợi ý 2 phong cách phù hợp nhất trong 5 phong cách:

    | Mã | Phong cách | Tỷ lệ | Thời lượng | Phù hợp cho | Template Remotion |
    |---|---|---|---|---|---|
    | **A** | Giải thích kiểu Tiểu Lin | `16:9` | 3 – 20 phút | Phân tích sự kiện, tài chính, công nghệ, "tại sao..." | `templates/lin-169` |
    | **B** | Khẩu bá hoa chữ bắt mắt | `9:16` | 30 – 120 giây | Review, bán hàng, chia sẻ quan điểm ngắn (TikTok/Reels/Shorts) | `templates/huazi-916` |
    | **C** | Giải mã ra mắt sản phẩm | `16:9` | 30 – 90 giây | Tin nhanh ra mắt model/tính năng mới, so sánh thông số | `templates/reference/launch-169` |
    | **D** | Hướng dẫn cầm tay chỉ việc | `16:9` | 3 – 8 phút | Tutorial cài đặt, thao tác giao diện, dòng lệnh từng bước | `templates/reference/tutorial-169` |
    | **E** | Đa MC · Đa ngôn ngữ · Đa bối cảnh | `16:9` | 3 – 7 phút | Video nhiều nhân vật tiếp sức, đa ngôn ngữ, nhiều bối cảnh (live/cửa hàng/đường phố) | `templates/reference/multihost-169` |

  - Chốt 4 thông số ngay một lượt: **Phong cách** · **Tỷ lệ & thời lượng** · **Cường độ hoa chữ / nhịp đóng gói** (Tiết chế / Tiêu chuẩn / Sôi động) · **Nhân vật MC** (MC mặc định / MC cá nhân của bạn / 2 MC tiếp sức / nhân vật mèo-chó).
  - Ghi kết quả vào `brief.json` trong thư mục dự án.

- **Lưu ý**:
  - **Phải chốt phong cách trước khi viết kịch bản**, vì mỗi phong cách có độ dài câu, tỷ lệ xuất hiện toàn màn hình/cửa sổ nhỏ và chi phí tạo video hoàn toàn khác nhau.
  - Có thể làm combo **1 bản ngang A dài + cắt 3–4 đoạn hay nhất ghép vào mẫu dọc B** mà không cần quay lại đoạn nói chuyện.

---

### Bước 2: Viết kịch bản & chia đoạn (`script.json`)

- **Yêu cầu**:
  - Chia kịch bản thành mảng các đoạn trong `script.json`, mỗi đoạn gồm:
    - `id`: mã đoạn (`s1`, `s2`, ...)
    - `shot`: loại khung hình:
      - `full`: toàn màn hình MC (mặc định `720p`)
      - `pip`: cửa sổ nhỏ hình-trong-hình (`480p` nếu cửa sổ rất nhỏ, hoặc `720p` nếu cửa sổ lớn)
      - `vlog`: phong cách tự quay cầm tay thoải mái
      - `depth`: trung cảnh chừa khoảng trống trên đầu và hai bên vai để đặt **chữ sau lưng nhân vật**
    - `t`: lời thoại đọc thực tế
    - `host` *(tùy chọn)*: `tank` (mặc định `9:16`), `me` (`16:9`), hoặc nhân vật khác trong `persona.json`
    - `lang` *(tùy chọn)*: mặc định tiếng Trung phổ thông; nếu nói tiếng Anh/Nhật/Hàn/Pháp/Tây Ban Nha/Ả Rập thì viết thẳng thoại bằng ngôn ngữ đích
    - `sub` *(tùy chọn)*: bảng ánh xạ từ cách đọc sang cách viết hiển thị phụ đề (ví dụ `"sub": {"SKILL 点 M D": "SKILL.md"}`)
  - Với **phong cách A**, tạo thêm file `disp.txt` (mỗi dòng tương ứng 1 đoạn, giữ nguyên số lượng dấu ngắt câu) để hiển thị số Ả Rập (`2.5%`) trong khi `script.json` viết bằng chữ theo cách đọc (`百分之二点五`).

- **Lưu ý cực kỳ quan trọng**:
  - **Giới hạn độ dài mỗi đoạn**: Grok Video 1.5 tối đa **15 giây/đoạn**. Mỗi đoạn nên dài khoảng **10 giây** (~40–55 chữ tiếng Trung theo tốc độ 5.4 chữ/giây; tiếng Anh ~2.6 từ/giây; tiếng Nhật/Hàn ~7 ký tự/giây). Đoạn nào vượt 15 giây sẽ bị `build_tasks.py` báo lỗi — bắt buộc tách đôi.
  - **Chữ đầu tiên của đoạn 1 rất dễ bị nuốt âm hoặc đọc méo**: tránh đặt danh từ chuyên ngành/từ khóa quan trọng ngay chữ đầu tiên; hãy đệm một cụm ngắn mở đầu trước.
  - **Từ viết tắt, tên model, URL**: phải phiên âm thành cách đọc dễ phát âm trong `t` (ví dụ `A100` → đọc rõ chữ số), rồi dùng `sub` hoặc `disp.txt` để đổi ngược lại khi hiện phụ đề.

---

### Bước 3: Chuẩn bị hình ảnh bổ trợ (Nhân vật mới / Ghép bối cảnh / Sticker)

- **Yêu cầu**:
  - **Tạo nhân vật mới (4 góc nhìn)** từ 1 ảnh chân dung (chính diện, ánh sáng đều, miệng khép, tóc không che mặt):
    ```bash
    python3 scripts/gen_image.py \
      --ref <duong_dan_anh_chan_dung.jpg> \
      --ratio 16:9 --size 2K \
      --out fourview.png \
      --prompt "Four-view character turnaround sheet (front, left, right, back), same person, same outfit and hairstyle, plain light gray seamless studio background, no text"
    ```
  - **Ghép nhân vật vào bối cảnh mới** (phòng livestream, quán cà phê, đường phố...) trước khi cho nói:
    ```bash
    python3 scripts/gen_image.py \
      --ref <anh_nhan_vat.jpg> \
      --ratio 9:16 --size 2K \
      --out scene_open.png \
      --prompt "<mô tả bối cảnh + giữ nguyên mặt, tóc, trang phục nhân vật>"
    ```
  - **Tạo lưới sticker 2×2 nền trắng** (cho phong cách A):
    ```bash
    python3 scripts/gen_image.py \
      --ratio 1:1 --size 2K \
      --out stickers_grid.png \
      --prompt "<mô tả 4 sticker 3D bố cục lưới 2x2 trên nền trắng thuần, không chữ>"
    ```
    Sau đó cắt local làm 4 file `public/stickers/sticker_0..3.png` và xóa nền trắng từ 4 góc.

- **Lưu ý**:
  - Khi `IMAGE_PROVIDER=custom` (mặc định):
    - Có `--ref` → tự động chuyển file local sang `data:image/...;base64,...` và gọi `POST {IMAGE_API_BASE_URL}/v1/images/edits`.
    - Không có `--ref` → gọi `POST {IMAGE_API_BASE_URL}/v1/images/generations`.
    - Tham số `--size` nhận cả `"2K"` lẫn `"1080x1920"` như nhau.
  - Nếu muốn quay lại dùng ảnh của Renoise (GPT Image 2.5, ~23 credits/tấm), đổi `IMAGE_PROVIDER=renoise` hoặc chỉ định rõ trong yêu cầu.

---

### Bước 4: Đóng gói tác vụ video & Dừng xuất cURL (hoặc sinh video thật)

- **Yêu cầu**:
  1. Tạo file tác vụ `tasks.json`:
     ```bash
     python3 scripts/build_tasks.py script.json tasks.json \
       --purpose "teaching a beginner tutorial step by step" [--all-720p]
     ```
     Lệnh này tự tính số giây từng đoạn, tổng số đoạn, dự toán credits và xuất mảng JSON chuẩn cho Renoise.
  2. Nếu dùng phong cách A có B-roll, chuẩn bị thêm `broll_tasks.json` (Wan 3.0, `720p`, 5 giây/đoạn, `audioGeneration=false`, prompt có `"No readable text, no logos, no watermark"`).
  3. **Rẽ nhánh theo `VIDEO_PROVIDER` trong `.env`**:
     - **Nhánh 1 — `VIDEO_PROVIDER=inspect` (chế độ đang bật)**:
       - **Dừng ngay tại đây, không gọi lên Renoise**.
       - Chạy script xuất lần lượt toàn bộ lệnh `curl` đã điền đầy đủ nội dung thật (bỏ qua `API_KEY` của Renoise) và ghi chú rõ từng ảnh/audio truyền kèm:
         ```bash
         python3 scripts/export_renoise_curl.py \
           --upload reference_image=<duong_dan_anh_local> \
           --tasks tasks.json \
           [--tasks broll_tasks.json] \
           --batch-size 10
         ```
       - Kết quả in ra lần lượt: `Lần gọi #1: upload_files` → `Lần gọi #2: estimate_cost` → `Lần gọi #3..N: create_tasks` (mỗi batch 10 đoạn).
     - **Nhánh 2 — `VIDEO_PROVIDER=renoise` (khi chạy Renoise thật)**:
       - Nếu ảnh tham chiếu là ảnh mới sinh ở Bước 3, gọi `upload_files` để lấy `material:<id>`.
       - Gọi `estimate_cost`, báo giá cho người dùng xác nhận.
       - Quay thử đoạn 1 duyệt giọng/khẩu hình trước, rồi mới gửi từng batch 10 đoạn qua `create_tasks` → `wait_tasks` → `download_results`.
       - Tải video về máy bằng `rangedl.py` (chia 6 luồng Range song song, hỗ trợ tiếp tục khi đứt mạng và giải mã kiểm tra lỗi bằng `ffmpeg`):
         ```bash
         python3 scripts/rangedl.py
         ```

- **Lưu ý quan trọng**:
  - **Quy tắc chọn độ phân giải (`--all-720p`)**: Đoạn `480p` chỉ có kích thước gốc `400×736`. Nếu MC bị phóng to, cắt nửa thân hoặc đặt trong khung chữ nhật lớn (như phong cách A), **bắt buộc dùng `--all-720p`** cho toàn bộ các đoạn có mặt MC để tránh bị mờ vỡ hình.
  - **CDN của Renoise hay bị chậm/ngắt kết nối**: khi tải thật phải luôn dùng `rangedl.py` (không tải đơn luồng dễ hỏng file).
  - Nếu dùng ngoại ngữ, đảm bảo lời thoại đã được dịch tự nhiên trước khi đưa vào `script.json`.

---

### Bước 5: Nghe kiểm tra, phát hiện đọc sai, rút khung hình & ghép nối

*(Áp dụng sau khi đã có đầy đủ các file video `.mp4` từng đoạn trên máy)*

- **Yêu cầu**:
  1. **Ghép các đoạn & căn bằng độ dài hình-tiếng**:
     ```bash
     python3 scripts/assemble.py script.json ids.json --out thanh_pham_tho.mp4
     ```
     - Dùng `whisper.cpp` chuyển âm từng đoạn, cắt gọn phần thừa sau khi nói xong `0.25s`, bù/cắt audio từng đoạn cho khớp tuyệt đối với số khung hình của video, chuẩn hóa âm lượng `-16 LUFS`, xuất ra `cut/joined.mov` để đưa vào Remotion.
  2. **Rút 4 khung hình mỗi đoạn để mắt kiểm tra**: phát hiện đoạn nào bị Grok tự động đốt phụ đề vào hình hoặc biến dạng mặt.
  3. **Kiểm tra từ đọc sai (không bỏ sót)**:
     ```bash
     python3 scripts/misread_check.py script.json
     ```
  4. **Vá câu đọc sai (0 credit, giữ nguyên khẩu hình)**:
     ```bash
     python3 scripts/patch_words.py script.json patch.json --ref <2-3_doan_sach> --synth-only
     # Điền mốc thời gian câu cần thay vào patch.json → chạy lại patch_words.py → ghép lại:
     python3 scripts/assemble.py script.json ids.json --rejoin
     ```

- **Lưu ý xương máu**:
  - **Không dùng `--prompt <nguyên văn kịch bản>` khi kiểm tra phát âm**: Whisper sẽ tự "sửa lỗi dùm" theo prompt (ví dụ đọc sai *tōng zhèng* vẫn báo đúng *tōng zhàng*). Phải dùng prompt trung tính như `"以下是普通话的句子。"` như trong `misread_check.py`.
  - **Ngôn ngữ Nhật / Hàn / Ả Rập**: tuyệt đối **không** truyền cờ `-ml 1` cho whisper vì sẽ cắt đứt ký tự đa byte thành lỗi font.
  - **Cách xử lý lỗi đọc**:
    - Thiếu từ đệm cảm thán đầu câu không đổi nghĩa → sửa phụ đề theo lời đọc thực tế, không cần quay lại.
    - Đọc sai chữ → vá **nguyên cả câu tại điểm ngắt nghỉ** bằng `patch_words.py` (không vá lẻ 1–2 chữ vì mối nối nghe rất giả).
    - **Không đổi giọng toàn bộ video** (sẽ lệch khẩu hình toàn tập). Chỉ quay lại đoạn nếu khẩu hình lệch nặng hoặc hình bị đốt chữ.
  - Luôn kiểm tra log cuối của `assemble.py`: **độ dài video và độ dài audio của `cut/joined.mov` phải khớp nhau**, tránh ghép 30–40 đoạn bị trôi tiếng 0.3–0.4 giây về cuối phim.

---

### Bước 6: Căn chữ theo từng từ & Dựng phim trên Remotion

- **Yêu cầu**:
  1. **Xuất timeline từng chữ**:
     ```bash
     python3 scripts/align.py script.json --out <du_an>/src/tl.json
     ```
  2. **Khởi tạo dự án Remotion theo phong cách đã chọn**:
     - **Phong cách B (Hoa chữ `9:16`)**:
       ```bash
       bash scripts/new_edit.sh huazi-916 <du_an>
       # Viết <du_an>/src/edit.json → kiểm tra hợp lệ:
       python3 scripts/check_edit.py <du_an>/src
       ```
     - **Phong cách A (Tiểu Lin `16:9`)**:
       ```bash
       bash scripts/new_edit.sh lin-169 <du_an>
       python3 scripts/lin_subs.py script.json --disp disp.txt   # xuất phụ đề cues.json
       # Viết plan.json (mốc thời gian dạng "@s07:từ_khóa") → sinh scenes.json + tự đo vị trí mặt MC:
       python3 scripts/lin_scenes.py plan.json --tl src/tl.json --out src/scenes.json --face
       ```
     - **Phong cách C / D / E**:
       ```bash
       bash scripts/new_edit.sh reference/<thu_muc_mau> <du_an>
       ```
  3. **Xử lý hiệu ứng "chữ nằm sau lưng người" (Depth Text)** (nếu có đoạn `shot: "depth"`):
     ```bash
     python3 scripts/cutout_video.py cut/<doan>.mp4 public/cut/<doan>.webm
     ```
  4. **Đóng gói đồ họa (48 component)**:
     - Cài đặt theo bộ mặc định của từng phong cách trong `references/packaging-presets.json` (móc câu 30 giây đầu, tần suất đổi kích thích thị giác mỗi `stimulus_every_s` giây, thẻ số liệu, ảnh bằng chứng, bản đồ, comment bay, bảng tổng kết cuối chương...).
  5. **Xử lý âm thanh & trộn cuối (Audio Mixing)**:
     - Đồng bộ âm sắc & độ vang phòng giữa nhiều đoạn Grok:
       ```bash
       python3 scripts/voicefx/unify.py <thu_muc_ra> <cac_doan...>
       ```
     - Tự xếp hiệu ứng âm thanh (SFX) theo cảnh (whoosh, punch, pop, bell):
       ```bash
       python3 scripts/lin_sfx.py <du_an>/src/scenes.json --out audio
       ```
     - Chọn BGM (`earshot rank`) và trộn cuối đạt `-16 LUFS` (có thể thêm `--speed 1.1` để tăng tốc 1.1x hình+tiếng+SFX trong khi giữ BGM nguyên tốc độ):
       ```bash
       python3 scripts/lin_mix.py --voice cut/joined.mov --bgm <nhac.mp3> --sfx audio/sfx_bus.wav --out public/mix.wav
       ```
  6. **Render video thành phẩm**:
     ```bash
     npx remotion render src/index.ts <CompositionId> out/thanh_pham.mp4
     ```

- **Lưu ý quan trọng**:
  - **Track video người ảo trong Remotion bắt buộc đặt `muted`**; lời thoại phải chạy từ 1 track audio duy nhất (`mix.wav`) để không bị vọng tiếng đôi hoặc lệch nhịp.
  - **Cân bằng âm lượng chuẩn**: nhạc nền (BGM) nén thấp hơn giọng nói khoảng **20 dB**; hiệu ứng âm thanh (SFX) phải nổi hơn nền (giọng + nhạc) **8–10 dB** mới nghe rõ lực.
  - **Nhịp hình (phong cách A)**: thay đổi loại cảnh mỗi **6–9 giây**; tổng thời lượng MC toàn màn hình không quá **20%** cả video; mỗi con số đọc ra đều phải hiển thị trên màn hình.
  - **Cảnh B-roll dài hơn 5 giây**: không kéo giãn chậm quá mức (tối thiểu 0.55x + zoom chậm); nếu cảnh dài trên 9 giây hãy chia làm 2 B-roll hoặc chèn bảng tiêu đề.

---

### Bước 7: Kiểm tra chất lượng (QC) trước khi bàn giao

- **Yêu cầu**:
  - Rút ít nhất **2 khung hình/cảnh** (đầu cảnh `+0.15s` và giữa cảnh) cùng các **khung hình chuyển cảnh (transition mid-frames)** và điểm nối không khoảng nghỉ.
  - Đo độ lệch âm thanh – hình ảnh ở **3 vị trí (đầu, giữa, cuối video)**: sai lệch âm thanh phải `< 10 ms`, hình ảnh `±1 frame`.
  - Kiểm tra bằng `earshot timeline mix.wav --cues audio/cues_earshot.json` để chắc chắn SFX không bị chìm dưới giọng nói.

- **Lưu ý cần soi kỹ**:
  - Cửa sổ nhỏ MC (`circle-tl`, `circle-bl`, `rect-l`, `rect-r`) có che mất công thức hay chữ không.
  - Có bảng nào bị rỗng nội dung, có dư ảnh bóng mờ lúc chuyển cảnh phóng to/thu nhỏ không.
  - Phụ đề không bị thẻ đồ họa đè lên và không tràn ra ngoài khung hình.

---

### Bước 8: Tạo ảnh bìa & ghép làm khung hình đầu tiên (Mặc định luôn làm)

- **Yêu cầu**:
  1. Rút 12 khung hình ứng viên từ video MC để chọn khuôn mặt đẹp nhất:
     ```bash
     python3 scripts/make_cover.py cover.json --candidates
     ```
  2. Điền thông tin vào `cover.json`:
     - `ratios`: bắt buộc có tỷ lệ khớp video (`16:9` hoặc `9:16`), có thể kèm `3:4` cho nền tảng ảnh dọc.
     - `kicker` (tên chuyên mục nhỏ), `title` (móc câu ≤8 chữ), `accent` (câu nhấn đỏ/vàng ≤6 chữ), `sub` (1 câu phụ đề lợi ích), `tags` (≤3 thẻ), `url` (link/CTA), `host` (`video + t` hoặc `image`), `props` (≤2 ảnh bằng chứng/giao diện sản phẩm cắt đúng vùng sáng giá).
  3. Xuất ảnh bìa & kiểm tra bản thu nhỏ `thumb_*.jpg` (ở chiều rộng 540px chữ vẫn phải đọc rõ, không đè lên thẻ):
     ```bash
     python3 scripts/make_cover.py cover.json
     ```
  4. Ghép ảnh bìa vào đầu video (dừng 0.5 giây rồi cắt thẳng vào phim, đẩy toàn bộ âm thanh lùi 0.5 giây):
     ```bash
     python3 scripts/cover_first.py thanh_pham.mp4 cover/cover_16x9.jpg giao_khach.mp4
     ```
     Lưu bản không có khung bìa thành `*_khong_bia.mp4`.

- **Lưu ý**:
  - **Chọn khung hình MC cho ảnh bìa**: chọn khung đang cười hoặc ngậm miệng tự nhiên, mắt mở rõ, tay không che mặt, đồng bộ trang phục với chính video.
  - **Kiểm tra 3 mốc thời gian** sau khi ghép: `0.00s` và `0.45s` phải là ảnh bìa; `0.55s` phải vào thẳng nội dung chính.

---

## 5. Luồng 2: Quy trình chi tiết với `finance-explainer` (8 bước)

Áp dụng cho video giải thích tài chính / kinh tế / công nghệ dạng dài (2–25 phút, ngang `16:9`) theo cấu trúc kênh "Tiểu Lin nói".

### Bước 1: Chấm điểm đề tài & đặt tiêu đề
- **Yêu cầu**:
  - Chấm theo **thẻ 5 tiêu chí** (đạt **≥ 3/5** mới làm):
    1. Khán giả "nghe tên nhiều nhưng chưa giải thích rõ được"?
    2. Có chuỗi nhân quả nhiều bước ngoặt?
    3. Có những con số cụ thể gây ấn tượng khi phóng đại?
    4. Đủ chiều sâu cho 15–25 phút mà không loãng? (bản test/demo có thể làm 2 phút trước)
    5. Có một điểm nghịch lý khiến người xem phải hỏi *"Tại sao lại thế?"*?
  - Đề xuất **3 phương án tiêu đề** theo công thức hiệu quả cao (tiền tố `[Hardcore]`, có con số cụ thể, câu hỏi nghịch lý, tiêu đề phụ tiếng Anh...).
- **Lưu ý**: Không dùng nguyên xi tên chuyên mục thương hiệu của kênh gốc; hãy đặt tên series riêng của bạn.

### Bước 2: Lập bảng sự thật có trích nguồn (`facts.md`)
- **Yêu cầu**:
  - Dùng `python3 scripts/research.py multi "<truy vấn>"` tìm nguồn → mở bài gốc kiểm chứng bằng `python3 scripts/research.py scrape <url>`.
  - Viết `facts.md` chia theo nhóm, mỗi dòng theo chuẩn: `Sự kiện (số liệu chính xác) — Ngày tháng — Nguồn + URL`, kèm mục cuối *"Những chỗ dễ hiểu nhầm / dễ nói sai"*.
- **Lưu ý**: Nếu dùng subagent tìm song song, **bắt buộc tự kiểm tra chéo lại các con số then chốt** trước khi viết kịch bản. Số nào không kiểm chứng được đánh dấu `⚠` và không đưa vào lời thoại.

### Bước 3: Viết kịch bản dạng bảng nhịp (`episode.json`) & bản đọc thu âm
- **Yêu cầu**:
  - Chọn 1 trong 3 khung xương: **A. Khủng hoảng / Sụp đổ** (chết như thế nào) · **B. Thâu tóm / Đối đầu** (đánh nhau ra sao) · **C. Nghịch lý** (tại sao vô lý mà vẫn xảy ra).
  - Mỗi nhịp (`beat`) gồm: lời thoại có gắn điểm kích hoạt đồ họa `[[cue]]` + màn hình chính (`host: full/side/pip/off`, `stage` biểu đồ, hoặc `bg` B-roll) + các thẻ chồng lớp (`overlay`).
  - Chỉ tiêu văn phong: tốc độ thành phẩm ~6 chữ/giây (khi thu âm ~4.8 chữ/giây), **1–2 câu hỏi dẫn dắt/phút**, **3–4 con số có vật quy chiếu/phút**, **1 thuật ngữ chuyên ngành tiếng Anh/phút**, và tối thiểu **3 kỹ thuật tạo "cảm giác người thật"** (chia sẻ trạng thái mở đầu, nói hộ nghi ngờ của khán giả, nhân cách hóa độc thoại, ví von đời thường, thẳng thắn nhận chưa tra được, dừng đố vui, nói đáp án trước...).
  - Xuất đồng thời bản đọc sạch (bỏ thẻ `[[cue]]`, ghi rõ cách đọc từ viết tắt và năm).
- **Lưu ý**: Bản đọc sạch giúp MC thu âm không bị vấp và tránh TTS đọc nhầm ký hiệu (như `CLI`, `GPU`, `H20`).

### Bước 4: Sản xuất âm thanh (Voice)
- **Yêu cầu**:
  - **Ưu tiên 1 — MC tự thu âm thật**:
    ```bash
    python3 scripts/align_recording.py thu_am.m4a episode.json voice/
    ```
    Script tự tách đoạn theo khoảng lặng ≥0.45s, căn câu bằng whisper, nếu thu nhầm nói lại thì tự lấy lần cuối, nén khoảng lặng trong câu >0.28s xuống 0.16s, xuất `voice/timings.json`.
  - **Ưu tiên 2 — Giọng nháp bằng MiMo (khi cần dựng demo nhanh)**:
    ```bash
    python3 scripts/narrate_mimo.py narration.json voice --gap 0.22 --lead 0.3
    ```
- **Lưu ý**: Các nhịp bị đánh dấu `⚠` (độ khớp <80%) trong báo cáo của `align_recording.py` phải nghe lại bằng tai để kiểm tra. Khi thay giọng nháp bằng bản thu âm thật, toàn bộ đường ống phía sau giữ nguyên.

### Bước 5: Tạo ảnh định trang & Video người ảo
- **Yêu cầu**:
  1. **Ảnh định trang (`16:9`, `2K`)** — bố cục trung cảnh phòng làm việc, MC ở giữa, đầu ở 1/3 trên, **chừa trống hai bên** để đặt biểu đồ/thẻ, có đạo cụ nhận diện riêng (đèn bàn/đèn neon tên kênh/linh vật):
     - Mặc định (`IMAGE_PROVIDER=custom`):
       ```bash
       # Tạo mới bằng text:
       python3 scripts/gen_image.py --ratio 16:9 --size 2K --out host.png --prompt "<mô tả phòng làm việc + MC>"
       # Giữ khuôn mặt từ ảnh gốc người dùng cung cấp:
       python3 scripts/gen_image.py --ref <anh_mat_goc.jpg> --ratio 16:9 --size 2K --out host.png --prompt "<mô tả + keep face, hairstyle and outfit exactly the same>"
       ```
     - Dự phòng (`IMAGE_PROVIDER=renoise`): Seedream 5.0 Pro `16:9` `2k` (~6 credits).
  2. **Video người ảo** (chọn 1 trong 2 phương án hoặc kết hợp):
     - **Phương án W (Wan 3.0 audio-driven)**: Ảnh định trang + audio từng nhịp → nhép theo đúng audio của bạn (`480p` ~6 credits/giây, 2–30s). **Bắt buộc điền `offset: 0.23` trong `host.json`** vì đầu ra Wan có tiếng trễ hơn hình 0.23 giây.
     - **Phương án G (Grok Video 1.5)**: Ảnh định trang + thoại trong prompt → biểu cảm mắt/tay sinh động hơn hẳn (`720p` 15s = 255 credits). Dùng `scripts/grok_beats.py` cắt nhịp khớp `episode.json`. Sau đó tùy chọn đổi giọng giữ nhịp (Seed Audio 1.0 re-voicing).
  3. **Xử lý theo `VIDEO_PROVIDER`**:
     - Nếu `VIDEO_PROVIDER=inspect` (đang bật): gom toàn bộ task MC + B-roll thành file JSON rồi chạy `scripts/export_renoise_curl.py` để dừng tại đây và xuất tuần tự toàn bộ lệnh `curl` thật (bỏ `API_KEY`).
- **Lưu ý tối ưu chi phí**:
  - Cảnh cửa sổ tròn nhỏ (`pip`) chỉ cần dùng **3 đoạn nói chuyện chung dài 10 giây xoay vòng (`loops`)** là tiết kiệm được khoảng **40%** chi phí lip-sync.
  - Phối hợp chuẩn: cảnh toàn màn hình & lệch bên dùng Phương án G (`720p`); cảnh cửa sổ nhỏ/bị B-roll che dùng Phương án W hoặc vòng lặp.
  - Luôn test 10 giây đầu tiên và rút khung lúc ngừng nói xem miệng có khép tự nhiên không trước khi chạy hàng loạt.

### Bước 6: B-roll, Meme 3D & Sticker hoạt hình
- **Yêu cầu**:
  - **Stock miễn phí có bản quyền rõ ràng (ưu tiên để tiết kiệm)**:
    ```bash
    python3 scripts/fetch_stock.py <id> "<tu_khoa_tieng_anh>" engine/public/assets --kind photo|video
    ```
    Script tự tải từ Unsplash / Pexels / Pixabay / Wikimedia (chỉ lấy giấy phép CC0 / CC BY / CC BY-SA / PD) và tự ghi vào `credits.json` để cảm ơn cuối video.
  - **B-roll & Meme 3D bằng AI**: Wan 3.0 (`480p`, 5–10s, `audioGeneration=false`, không dùng cảnh phim điện ảnh/truyền hình). Nếu `VIDEO_PROVIDER=inspect`, xuất chung vào danh sách `curl` ở Bước 5.
  - **Sticker hoạt hình nền xanh lá**:
    - Mặc định (`IMAGE_PROVIDER=custom`):
      ```bash
      python3 scripts/gen_image.py --ratio 1:1 --size 2K --out sticker_raw.png \
        --prompt "<mô tả sticker hoạt hình>, plain solid pure green background"
      ```
    - Dự phòng (`IMAGE_PROVIDER=renoise`): `grok-image` (~3 credits).
    - Sau đó chạy đoạn tách phông xanh local (PIL/numpy) thành PNG nền trong suốt.
- **Lưu ý**: Nhớ cấu hình tọa độ khuôn mặt `face` tương đối trong ảnh định trang (ví dụ `[0.5, 0.33]`) để avatar hình tròn `PiP` cắt đúng giữa mặt.

### Bước 7: Dựng & Xuất phim trên Remotion Engine
- **Yêu cầu**:
  1. Khởi tạo engine: `bash scripts/setup_engine.sh <thu_muc_du_an>`.
  2. Xây dựng timeline:
     ```bash
     python3 scripts/build_timeline.py episode.json voice/timings.json <engine>/public \
       --assets assets.json --host host.json --bgm music/bgm.mp3 --badge "AI 生成数字人演示 · 非商用"
     ```
     *(Có thể dùng `--from c01 --to c11` để xuất thử một đoạn ngắn.)*
  3. Rút khung hình kiểm tra:
     ```bash
     npx remotion still Episode out/check.jpg --frame=<so_frame>
     ```
  4. Render bản thô:
     ```bash
     npx remotion render Episode out/raw.mp4 --concurrency=6
     ```
  5. Chuẩn hóa âm lượng & nén xuất bản cuối cùng (Remotion xuất thô chỉ đạt ~`-22 LUFS`, hơi nhỏ):
     ```bash
     ffmpeg -i out/raw.mp4 -c:v libx264 -crf 21 -pix_fmt yuv420p \
       -af loudnorm=I=-16:TP=-1.5:LRA=11 -c:a aac -b:a 192k \
       -movflags +faststart thanh_pham.mp4
     ```

### Bước 8: Checklist nghiệm thu cuối cùng
- [ ] Phụ đề ngắt dòng đúng dấu câu gốc và mỗi dòng ≤ 13 chữ (hoặc vừa 1 dòng gọn mắt).
- [ ] Thẻ đồ họa / biểu đồ không đè lên phụ đề và không cắt lẹm mép khung hình.
- [ ] Khung chuyển cảnh phóng to/thu nhỏ MC không có bóng mờ (ghosting).
- [ ] Khẩu hình khớp âm thanh (đã điền `offset: 0.23` nếu dùng Wan 3.0).
- [ ] Mọi số liệu trên màn hình trùng khớp 100% với `facts.md`.
- [ ] Có nhãn khai báo AI ở góc khung hình và danh sách ghi nguồn dữ liệu + stock (`credits.json`) ở cuối video.
- [ ] Độ ồn chuẩn `-16 LUFS`, video mở nhanh trên web (`+faststart`).

---

## 6. Bảng tra cứu lỗi thường gặp & cách xử lý

| Vấn đề / Lỗi gặp phải | Nguyên nhân | Cách xử lý đúng |
|---|---|---|
| Muốn đổi server ảnh từ domain sang máy local | Đang để `IMAGE_API_BASE_URL=https://neuravibemmo.dpdns.org` | Đổi trong `.env` thành `IMAGE_API_BASE_URL=http://127.0.0.1:5918` hoặc truyền `--base-url http://127.0.0.1:5918` |
| Muốn tạo ảnh bằng Renoise thay vì Custom API | Đang để `IMAGE_PROVIDER=custom` | Đổi `IMAGE_PROVIDER=renoise` trong `.env` hoặc yêu cầu trực tiếp trong câu lệnh |
| Muốn chạy Renoise tạo video thật thay vì chỉ xem cURL | Đang để `VIDEO_PROVIDER=inspect` | Đổi `VIDEO_PROVIDER=renoise` trong `.env` (nhớ kết nối Renoise MCP trước) |
| Hình MC bị mờ khi cắt nửa thân / đặt cửa sổ lớn | Quay bằng `480p` (`400×736`) rồi phóng to trên nền `1080p` | Luôn thêm cờ `--all-720p` khi chạy `build_tasks.py` |
| Grok Video tự chèn chữ phụ đề rác lên khung hình | Lỗi ngẫu nhiên của Grok khi quay ngang | Rút 4 khung hình/đoạn ngay sau khi tải; đoạn nào dính chữ thì chỉ quay lại đúng đoạn đó |
| Video ghép nhiều đoạn bị trôi tiếng về cuối phim | Ghép thẳng `concat -c copy` mà không đồng bộ độ dài audio từng đoạn | Luôn dùng `assemble.py` và dựng từ file `cut/joined.mov` |
| Whisper báo chính xác 100% dù MC đọc sai chữ | Truyền nguyên văn kịch bản vào `--prompt` của Whisper | Dùng `misread_check.py` (ngắt theo khoảng lặng, không truyền nguyên văn) và nghe kiểm tra các chữ bị đánh dấu |
| Khẩu hình Wan 3.0 đi trước tiếng | Đặc tính xuất file của Wan 3.0 trên Renoise | Đặt `"offset": 0.23` trong `host.json` |
| Lỗi hooks khi viết biểu đồ Remotion | Gọi hook (như `useK`) bên trong vòng lặp `.map()` | Tách từng dòng biểu đồ thành component React riêng (`BarRow`, `FallBar`, `Term`) |
| `ffmpeg` thiếu bộ lọc `drawtext` trên macOS | Bản cài `ffmpeg` mặc định không biên dịch kèm freetype | Mọi thao tác vẽ chữ/nhãn trên ảnh tĩnh xử lý bằng Python `Pillow` (`PIL`) |
