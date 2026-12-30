# Hướng dẫn triển khai Ôn thi CNXHKH (SP1035) lên Streamlit Cloud

Bản Streamlit chạy song song trên branch `streamlit` (giữ nguyên toàn bộ file web tĩnh `index.html`, `app.js`, `styles.css`, `data.js` để sau này dễ `git merge main` khi repo gốc cập nhật câu hỏi mới).

## 1. Fork repo và push branch `streamlit`

1. Đăng nhập GitHub và **Fork** repo gốc `https://github.com/haitran311/Cnxhkh-Onthi` về tài khoản của bạn.
2. Tại máy local, thêm remote trỏ tới repo fork và push branch `streamlit`:
   ```bash
   git remote add fork https://github.com/<USERNAME>/Cnxhkh-Onthi.git
   git push -u fork streamlit
   ```

## 2. Tạo GitHub Token và Secret Gist để lưu tiến trình đa hồ sơ

1. Vào **GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)** (hoặc Fine-grained token).
   - Classic: chọn **Generate new token (classic)**, chỉ tích duy nhất quyền **`gist`**.
   - Sao chép mã token (`ghp_...`).
2. Vào **https://gist.github.com/** để tạo **1 Secret Gist** mới:
   - Đặt tên file bất kỳ (vd: `README.md`), nhập nội dung ngắn như `CNXHKH SP1035 progress store`.
   - Bấm **Create secret gist**.
   - Lấy `GIST_ID` là chuỗi ký tự cuối URL của Gist (vd: `https://gist.github.com/<user>/<GIST_ID>`).

## 3. Deploy lên `streamlit.app`

1. Vào **https://share.streamlit.io/** → đăng nhập bằng GitHub → bấm **Create app**.
2. Chọn:
   - **Repository**: `<USERNAME>/Cnxhkh-Onthi`
   - **Branch**: `streamlit`
   - **Main file path**: `app.py`
3. Bấm **Advanced settings…** (hoặc sau khi tạo app vào **Settings → Secrets**) và dán nội dung:
   ```toml
   GITHUB_TOKEN = "ghp_your_token_here"
   GIST_ID = "your_secret_gist_id_here"
   ```
4. Bấm **Deploy!** — hoàn tất. Mỗi người dùng tự tạo hồ sơ (Tên + PIN) trên thanh sidebar, tiến trình sẽ lưu thành file `progress_<tên>.json` riêng biệt trong cùng Secret Gist.

## 4. Chạy thử trên máy local

```bash
pip install -r requirements.txt
# (Tuỳ chọn) Copy .streamlit/secrets.toml.example thành .streamlit/secrets.toml và điền token + gist id
streamlit run app.py
```

Nếu không có `secrets.toml`, app vẫn chạy bình thường ở **chế độ khách** (lưu tạm trong phiên + xuất/nhập JSON dự phòng).
