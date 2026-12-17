"""뜨개 도안 뷰어 - PC 프로그램 창.

화면(web/index.html)을 Edge WebView2 창으로 띄우고,
프로젝트 목록·진행 상태(projects.json)와 프로젝트별 PDF 사본(projects\\<id>.pdf)을
%APPDATA%\\KnitViewer 폴더에 저장한다.
"""
import base64
import json
import os
import sys
import threading

import webview

# KNITVIEWER_DATA 가 있으면 그 폴더를 쓴다(테스트용 - 실제 사용 데이터와 섞이지 않게).
if sys.platform == "darwin":
    _BASE = os.path.expanduser("~/Library/Application Support")
else:
    _BASE = os.environ.get("APPDATA", os.path.expanduser("~"))
APP_DIR = os.environ.get("KNITVIEWER_DATA") or os.path.join(_BASE, "KnitViewer")
STATE = os.path.join(APP_DIR, "state.json")       # 기본 선 설정 + 예전 버전의 선 기록
DB = os.path.join(APP_DIR, "projects.json")        # 프로젝트 목록과 각 프로젝트의 마지막 상태
PDIR = os.path.join(APP_DIR, "projects")           # 프로젝트별 PDF 사본
PENDING = os.path.join(APP_DIR, "pending.pdf")     # 고른 뒤 아직 프로젝트로 만들지 않은 PDF
_lock = threading.Lock()
_window = None


def resource(*parts):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def _read_state():
    try:
        with open(STATE, encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return {}


def _write_atomic(path, data, mode="w"):
    tmp = path + ".tmp"
    kw = {"encoding": "utf-8"} if "b" not in mode else {}
    with open(tmp, mode, **kw) as f:
        f.write(data)
    os.replace(tmp, path)


def _pdf_path(pid):
    safe = "".join(c for c in str(pid) if c.isalnum())
    if not safe:
        raise ValueError("bad id")
    return os.path.join(PDIR, safe + ".pdf")


class Api:
    # ---- 기본 선 설정 / 예전 버전 기록 ----
    def kv_get(self, key):
        with _lock:
            return _read_state().get(key)

    def kv_set(self, key, value):
        with _lock:
            s = _read_state()
            s[key] = value
            _write_atomic(STATE, json.dumps(s, ensure_ascii=False))
        return True

    # ---- 프로젝트 목록 ----
    def db_get(self):
        with _lock:
            try:
                with open(DB, encoding="utf-8-sig") as f:
                    return f.read()
            except Exception:
                return None

    def db_set(self, text):
        json.loads(text)  # 깨진 내용은 저장하지 않는다
        with _lock:
            _write_atomic(DB, text)
        return True

    # ---- 프로젝트 PDF ----
    def pick_pdf(self):
        """Windows 기본 열기 창으로 PDF를 고른다. 프로젝트로 만들 때까지 임시로 보관한다."""
        if _window is None:
            return None
        kind = getattr(getattr(webview, "FileDialog", None), "OPEN", None)
        if kind is None:
            kind = webview.OPEN_DIALOG
        paths = _window.create_file_dialog(kind, file_types=("PDF 파일 (*.pdf)", "모든 파일 (*.*)"))
        if not paths:
            return None
        path = paths[0] if isinstance(paths, (list, tuple)) else paths
        with open(path, "rb") as f:
            raw = f.read()
        with _lock:
            _write_atomic(PENDING, raw, "wb")
        return {"name": os.path.basename(path), "size": len(raw),
                "data": base64.b64encode(raw).decode("ascii")}

    def pdf_commit(self, pid, b64=None):
        """프로젝트용 PDF 사본을 저장한다. b64 가 없으면 방금 고른 파일을 쓴다."""
        dest = _pdf_path(pid)
        with _lock:
            os.makedirs(PDIR, exist_ok=True)
            if b64:
                _write_atomic(dest, base64.b64decode(b64), "wb")
            else:
                os.replace(PENDING, dest)
        return True

    def pdf_load(self, pid):
        try:
            with open(_pdf_path(pid), "rb") as f:
                return base64.b64encode(f.read()).decode("ascii")
        except Exception:
            return None

    def pdf_delete(self, pid):
        with _lock:
            try:
                os.remove(_pdf_path(pid))
            except Exception:
                pass
        return True

    def set_title(self, title):
        if _window is not None:
            try:
                _window.title = title
            except Exception:
                try:
                    _window.set_title(title)
                except Exception:
                    pass
        return True


def main():
    global _window
    os.makedirs(PDIR, exist_ok=True)
    _window = webview.create_window(
        "뜨개 도안 뷰어",
        url=resource("web", "index.html") + "#app",
        js_api=Api(),
        width=1360,
        height=900,
        min_size=(900, 560),
        background_color="#E4E2DE",
    )
    # 프로젝트는 위 Api 가 파일로 저장하므로 창 자체의 저장소/캐시는 쓰지 않는다.
    # (캐시를 남기면 프로그램을 업데이트해도 예전 화면이 보일 수 있음)
    webview.start(http_server=True, private_mode=True)


if __name__ == "__main__":
    main()
