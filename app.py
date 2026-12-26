"""GP4 Vision. Đọc kết quả và ảnh từ camera Omron qua mạng nội bộ."""
import base64
import http.client
from ipaddress import IPv4Address
import os
import json
import socket
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Cấu hình bên ngoài mã nguồn để có thể dùng chung bản demo.
dia_chi = os.getenv("GP4_CAMERA_IP", "").strip()
IP_CAMERA = str(IPv4Address(dia_chi)) if dia_chi else ""
CONG_CAMERA = 10001
CONG_NGHE = 10002  # Chỉ nhận dữ liệu, không phát lệnh
LENH_CHUP = b"< >"  # Ba byte 3C 20 3E. Ở giữa là một dấu cách.

IP_WEB = "127.0.0.1"
CONG_WEB = 8080
DIA_CHI_WEB = f"{IP_WEB}:{CONG_WEB}"


def chup():
    """Điều phối một lần chụp và đọc mã."""
    anh_cu = lay_anh()
    try:
        ma, thong_bao = doc_ma()
    except socket.timeout:
        ma, thong_bao = "", "Hết thời gian chờ"
    except OSError:
        return {"ma": "", "trangThai": "Lỗi kết nối TCP"}

    return ket_qua_anh(anh_cu, ma, thong_bao)


def ket_qua_anh(anh_cu, ma, thong_bao):
    # Nếu WebLink chưa cập nhật, chỉ tải lại ảnh. Không chụp lần hai.
    anh_moi = b""
    for giay in (0.12, 0.35):
        time.sleep(giay)
        anh = lay_anh()
        if anh and anh != anh_cu:
            anh_moi = anh
            break

    # Base64 chuyển ảnh thành chuỗi để gửi cùng mã trong một bản tin JSON.
    return {
        "ma": ma,
        "trangThai": thong_bao,
        "anh": base64.b64encode(anh_moi).decode("ascii"),
        "daSoSanh": bool(anh_cu)
    }


def doc_ma():
    """Nhận kết quả camera đã giải mã qua TCP."""
    with socket.create_connection((IP_CAMERA, CONG_CAMERA), timeout=1.5) as camera:
        camera.sendall(LENH_CHUP)
        return nhan_ma(camera)


def nhan_ma(camera):
    du_lieu = camera.recv(128)
    if not du_lieu:
        return "", "Camera đã đóng kết nối"

    # TCP có thể chia chuỗi thành nhiều phần. Không nhận nhầm '12' là '1'.
    camera.settimeout(0.08)
    try:
        while len(du_lieu) < 128:
            phan_tiep = camera.recv(128 - len(du_lieu))
            if not phan_tiep:
                break
            du_lieu += phan_tiep
    except socket.timeout:
        pass  # Đã có dữ liệu và không còn byte mới trong 80 ms.

    ma = du_lieu.rstrip(b"\r\n")  # Bỏ ký tự xuống dòng nếu camera gửi kèm.
    if ma in (b"1", b"2"):
        return ma.decode("ascii"), "Hợp lệ"
    if ma.upper() in (b"NOREAD", b"NO READ", b""):
        return "", "Không đọc được mã"
    return "", "Mã ngoài danh sách"


def lay_anh():
    """Đọc ảnh PNG gần nhất, độc lập với kết quả giải mã."""
    web = http.client.HTTPConnection(IP_CAMERA, 80, timeout=3)
    try:
        web.request("GET", f"/api/v1/image?format=png&cb={time.time_ns()}")
        phan_hoi = web.getresponse()
        if phan_hoi.status != 200:
            return b""
        anh = phan_hoi.read(4_000_000)  # Tối đa 4 MB.
        if anh.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND" in anh:
            return anh
    except (OSError, http.client.HTTPException):
        pass
    finally:
        web.close()
    return b""


# Từ đây là phần kết nối trình duyệt với ba hàm trên.
THU_MUC = Path(__file__).resolve().parent
KHOA = threading.Lock()  # Hai thẻ trình duyệt không được chụp cùng lúc.


# Mỗi lần đọc có số riêng, kể cả khi hai khuôn có cùng mã.
moi_nhat = {"luot": 0}
dang_nghe = False
anh_truoc = b""


def cap_nhat(kq):
    global moi_nhat, anh_truoc
    if kq.get("anh"):
        anh_truoc = base64.b64decode(kq["anh"])
    moi_nhat = dict(kq, luot=moi_nhat["luot"] + 1)
    return moi_nhat


def theo_doi():
    """Khi PLC kích chụp, chỉ nghe đầu đọc và tải ảnh WebLink."""
    global dang_nghe, anh_truoc
    kenh = None
    while True:
        try:
            if kenh is None:
                kenh = socket.create_connection((IP_CAMERA, CONG_NGHE), timeout=1.5)
                dang_nghe = True
            kenh.settimeout(2)
            ma, thong_bao = nhan_ma(kenh)
            if thong_bao == "Camera đã đóng kết nối":
                raise ConnectionError
            # Nút chụp tay đã xử lý cùng lượt qua cổng 10001.
            if KHOA.acquire(blocking=False):
                try:
                    cap_nhat(ket_qua_anh(anh_truoc, ma, thong_bao))
                finally:
                    KHOA.release()
            continue
        except socket.timeout:
            if kenh is None:
                time.sleep(1)
        except OSError:
            dang_nghe = False
            if kenh is not None:
                kenh.close()
                kenh = None
            time.sleep(2)

        # Nếu chỉ có ảnh, không gán mã cũ cho ảnh vừa nhận.
        if not KHOA.locked():
            cu = anh_truoc
            anh = lay_anh()
            if anh and anh != cu and KHOA.acquire(blocking=False):
                try:
                    if cu == anh_truoc:
                        cap_nhat({"ma": "", "trangThai": "Chưa nhận mã TCP",
                                  "anh": base64.b64encode(anh).decode(), "daSoSanh": bool(cu)})
                finally:
                    KHOA.release()


class GiaoDien(BaseHTTPRequestHandler):
    def gui(self, noi_dung, loai):
        self.send_response(200)
        self.send_header("Content-Type", loai)
        self.send_header("Content-Length", str(len(noi_dung)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(noi_dung)

    def do_GET(self):
        if self.headers.get("Host") != DIA_CHI_WEB:
            return self.send_error(403)
        if self.path == "/":
            trang = (THU_MUC / "index.html").read_text(encoding="utf-8")
            if IP_CAMERA:
                trang = trang.replace('data-camera=""', f'data-camera="{IP_CAMERA}"', 1)
            self.gui(trang.encode(), "text/html; charset=utf-8")
        elif self.path.startswith("/theo-doi?luot="):
            kq = moi_nhat
            if self.path == f"/theo-doi?luot={kq['luot']}":
                kq = {"luot": kq["luot"]}
            self.gui(json.dumps(dict(kq, dangNghe=dang_nghe)).encode(), "application/json")
        elif self.path == "/style.css":
            self.gui((THU_MUC / "style.css").read_bytes(), "text/css; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        if not IP_CAMERA:
            return self.send_error(409)

        # Chỉ nhận lệnh từ trang GP4 Vision do máy này mở.
        if (self.path != "/chup" or self.headers.get("Host") != DIA_CHI_WEB
                or self.headers.get("Origin") != "http://" + DIA_CHI_WEB
                or self.headers.get("X-Thu-Tay") != "1"):
            return self.send_error(403)
        if not KHOA.acquire(blocking=False):
            return self.send_error(409)
        try:
            ket_qua = cap_nhat(chup())
            self.gui(json.dumps(ket_qua).encode(), "application/json")
        finally:
            KHOA.release()


if __name__ == "__main__":
    try:
        web = ThreadingHTTPServer((IP_WEB, CONG_WEB), GiaoDien)
    except OSError as loi:
        raise SystemExit(f"Khong mo duoc cong {CONG_WEB}. Kiem tra GP4 Vision da mo chua. {loi}")
    with web:
        url = f"http://{DIA_CHI_WEB}/"
        print("GP4 Vision:", url, "| Ctrl+C de dung.", flush=True)
        if IP_CAMERA:
            threading.Thread(target=theo_doi, daemon=True).start()
        else:
            print("Demo mode. No camera connection.")
        webbrowser.open(url)
        try:
            web.serve_forever()
        except KeyboardInterrupt:
            pass
