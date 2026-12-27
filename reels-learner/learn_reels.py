import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from google import genai

BASE_DIR = Path(__file__).parent
ENV_FILE = BASE_DIR / ".env"
LINKS_FILE = BASE_DIR / "links.txt"
DONE_FILE = BASE_DIR / "done.txt"
NOTES_FILE = BASE_DIR / "notes.md"
PATTERNS_FILE = BASE_DIR / "reel_patterns.md"
COOKIES_FILE = BASE_DIR / "cookies.txt"
TEMP_DIR = BASE_DIR / "_tmp_reel"

VIDEO_PROMPT = """Hãy xem kỹ cả hình ảnh, chữ trên màn hình và âm thanh/lời thoại của video Instagram Reel này rồi phân tích ngắn gọn, thực chiến bằng tiếng Việt:

1. **Hook (3 giây đầu):** Họ giữ chân người xem bằng câu nói, hình ảnh hay tình huống gì?
2. **Nội dung & kiến thức cốt lõi:** Tóm tắt các ý chính (giữ lại số liệu, thuật ngữ, ví dụ cụ thể nếu có).
3. **Cách dựng & nhịp điệu:** Nhịp cắt, visual, caption, âm thanh có gì đáng học?
4. **Bài học áp dụng được ngay:** 2–3 gạch đầu dòng có thể bê sang làm video của mình.
"""

PATTERNS_PROMPT = """Đóng vai đạo diễn video ngắn 9:16 & biên tập viên tối ưu retention. Đọc toàn bộ `notes.md` (và `reel_patterns.md` cũ nếu có bên dưới) để chắt lọc thành đúng 1 file `reel_patterns.md` (gọn, tối đa 1 trang, dạng playbook thực chiến — không tóm tắt lại từng video).

### Quy tắc lọc bắt buộc
- Chỉ giữ quy luật tái sử dụng được cho nhiều chủ đề khác nhau; loại bỏ chi tiết cốt truyện chỉ đúng cho 1 clip.
- Phân biệt rõ: Pattern lặp lại (>=2 clip) -> đưa vào quy tắc chính; Ý tưởng đơn lẻ đắt giá (1 clip) -> đánh dấu `[Test]` để thử nghiệm, không ép thành luật cứng.
- Không viết lời khuyên sáo rỗng. Mọi ý phải đo/kiểm chứng được bằng mắt hoặc tai (giây thứ mấy, mấy từ, chuyển cảnh gì, SFX ở nhịp nào).
- Nếu có `reel_patterns.md` cũ: hợp nhất & nâng cấp, không nhân đôi ý trùng; cập nhật tổng số clip nguồn và gỡ quy tắc nào đã bị clip mới chứng minh là kém hiệu quả.
- Chỉ trả về đúng nội dung Markdown của `reel_patterns.md`, không thêm lời dẫn đầu/cuối.

### Cấu trúc bắt buộc
1. **Nguồn dữ liệu:** tổng số clip đã học + chủ đề/ngách chính.
2. **Hook 0–3s (Giữ chân):** công thức hình ảnh + hành động khung hình đầu + kích thích cảm giác/tò mò + SFX mở màn.
3. **Cấu trúc & Nhịp giữ chân (Retention Engine):** trình tự các nhịp (beats), cách chuyển từ hiện tượng ngoài đời -> cơ chế bên trong, công cụ giữ người xem tới giây cuối.
4. **Visual, Typography & Bố cục Mobile 9:16:** ngôn ngữ hình ảnh, số từ tối đa trên mỗi label, cách trỏ mũi tên/khoanh vùng để đọc kịp trong 0.3–0.5s trên điện thoại.
5. **Sound Design & Pacing:** cách đồng bộ SFX với từng động tác, nhịp cắt cảnh, khoảng nghỉ âm thanh (nếu có).
6. **Lỗi cần tránh (Anti-Patterns):** các thói quen làm tụt giữ chân hoặc làm rối khung hình.
7. **Checklist tiền kỳ (5–7 dòng `[ ]`):** để áp thẳng vào kịch bản mới trước khi xuất video.
"""


def load_env(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def download_reel(url: str, temp_dir: Path) -> Path:
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--no-playlist",
        "-f",
        "b[ext=mp4]/b",
        "-o",
        str(temp_dir / "reel.%(ext)s"),
    ]
    if COOKIES_FILE.exists():
        cmd += ["--cookies", str(COOKIES_FILE)]
    cmd.append(url)

    subprocess.run(cmd, check=True)

    files = [f for f in temp_dir.iterdir() if f.is_file()]
    if not files:
        raise FileNotFoundError("yt-dlp chạy xong nhưng không thấy file video nào.")
    return files[0]


def wait_until_active(client: genai.Client, uploaded_file, timeout_sec: int = 180):
    start = time.time()
    while True:
        state_str = str(uploaded_file.state).upper()
        if state_str.endswith("ACTIVE"):
            return uploaded_file
        if state_str.endswith("FAILED"):
            raise RuntimeError(f"Gemini không xử lý được video (state={uploaded_file.state}).")
        if time.time() - start > timeout_sec:
            raise TimeoutError(f"Chờ xử lý video quá {timeout_sec}s.")
        time.sleep(3)
        uploaded_file = client.files.get(name=uploaded_file.name)


def generate_with_retry(client: genai.Client, model: str, contents):
    for attempt in range(2):
        try:
            return client.models.generate_content(model=model, contents=contents)
        except Exception as e:
            if "429" in str(e) and attempt == 0:
                print("Chạm giới hạn gói Free (429), nghỉ 35 giây rồi thử lại...")
                time.sleep(35)
                continue
            raise


def strip_md_fence(text: str) -> str:
    text = text.strip()
    m = re.match(r"^```(?:markdown|md)?\s*\n(.*?)\n```$", text, flags=re.DOTALL)
    return m.group(1).strip() if m else text


def update_patterns(client: genai.Client, model: str) -> None:
    if not NOTES_FILE.exists():
        return
    notes_text = NOTES_FILE.read_text(encoding="utf-8").strip()
    if not notes_text:
        return

    old_patterns = ""
    if PATTERNS_FILE.exists():
        old_patterns = PATTERNS_FILE.read_text(encoding="utf-8").strip()

    full_prompt = (
        f"{PATTERNS_PROMPT}\n\n"
        f"=== EXISTING reel_patterns.md ===\n{old_patterns or '(Chưa có)'}\n\n"
        f"=== notes.md ===\n{notes_text}"
    )

    print("\nĐang tổng hợp & cập nhật reel_patterns.md...")
    response = generate_with_retry(client, model, full_prompt)
    if not response.text:
        print("Không cập nhật được reel_patterns.md (Gemini trả về rỗng).")
        return

    PATTERNS_FILE.write_text(strip_md_fence(response.text) + "\n", encoding="utf-8")
    print(f"Xong -> đã cập nhật {PATTERNS_FILE.name}")


def main():
    load_env(ENV_FILE)

    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

    if not api_key:
        print("Thiếu GEMINI_API_KEY trong file .env.")
        sys.exit(1)

    if not LINKS_FILE.exists():
        LINKS_FILE.write_text("# Dán mỗi dòng 1 link Reel ở đây\n", encoding="utf-8")
        print(f"Đã tạo {LINKS_FILE.name}. Dán link Reel vào rồi chạy lại.")
        return

    done_urls = set()
    if DONE_FILE.exists():
        done_urls = {
            line.strip()
            for line in DONE_FILE.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }

    urls = [
        line.strip()
        for line in LINKS_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    pending = [u for u in urls if u not in done_urls]

    client = genai.Client(api_key=api_key)
    added_count = 0

    for idx, url in enumerate(pending, 1):
        print(f"\n[{idx}/{len(pending)}] Đang tải: {url}")
        remote_file = None
        try:
            video_path = download_reel(url, TEMP_DIR)
            print(f"Đã tải ({video_path.stat().st_size / 1024 / 1024:.1f} MB). Đang đẩy lên Gemini...")
            remote_file = client.files.upload(file=str(video_path))
            remote_file = wait_until_active(client, remote_file)

            print("Gemini đang xem & phân tích...")
            response = generate_with_retry(client, model, [remote_file, VIDEO_PROMPT])

            if not response.text:
                raise RuntimeError("Gemini không trả về nội dung.")

            with NOTES_FILE.open("a", encoding="utf-8") as f:
                f.write(f"\n## Reel: {url}\n\n{response.text.strip()}\n\n")

            with DONE_FILE.open("a", encoding="utf-8") as f:
                f.write(f"{url}\n")

            added_count += 1
            print(f"Xong -> đã lưu vào {NOTES_FILE.name}")
        except Exception as e:
            print(f"Lỗi với {url}: {e}")
        finally:
            if remote_file is not None:
                try:
                    client.files.delete(name=remote_file.name)
                except Exception:
                    pass
            if TEMP_DIR.exists():
                shutil.rmtree(TEMP_DIR, ignore_errors=True)

        if idx < len(pending):
            time.sleep(5)

    force_sync = "--sync" in sys.argv
    if added_count > 0 or force_sync or (not PATTERNS_FILE.exists() and NOTES_FILE.exists()):
        update_patterns(client, model)
    elif not pending:
        print("Không có link mới và reel_patterns.md đã sẵn sàng.")


if __name__ == "__main__":
    main()