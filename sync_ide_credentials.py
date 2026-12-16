"""从当前已登录的 CodeBuddy IDE 同步会话凭据到转换器的 auth 目录。

用途：IDE 重新登录后，运行本脚本刷新 000-codebuddy-ide.info，再重启 converter.py。
仅在本机、当前 Windows 用户下读取 IDE 自己的加密存储，不联网、不上传任何凭据。
"""

import base64
import ctypes
import json
import pathlib
import sqlite3
from ctypes import wintypes

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

IDE_DATA = pathlib.Path.home() / "AppData" / "Roaming" / "CodeBuddy CN"
AUTH_DIR = pathlib.Path.home() / "AppData" / "Local" / "CodeBuddyExtension" / "Data" / "Public" / "auth"
TARGET = AUTH_DIR / "000-codebuddy-ide.info"
SECRET_KEY_LIKE = "%planning-genie.new.accessTokencn%"


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def dpapi_decrypt(blob: bytes) -> bytes:
    src = ctypes.create_string_buffer(blob, len(blob))
    inp = DATA_BLOB(len(blob), ctypes.cast(src, ctypes.POINTER(ctypes.c_char)))
    out = DATA_BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(inp), None, None, None, None, 0, ctypes.byref(out)
    ):
        raise RuntimeError("DPAPI 解密失败：不是加密凭据所属的 Windows 用户？")
    data = ctypes.string_at(out.pbData, out.cbData)
    ctypes.windll.kernel32.LocalFree(out.pbData)
    return data


def load_ide_session() -> dict:
    local_state = json.loads((IDE_DATA / "Local State").read_text(encoding="utf-8"))
    encrypted_key = base64.b64decode(local_state["os_crypt"]["encrypted_key"])
    key = dpapi_decrypt(encrypted_key[5:])  # 去掉 "DPAPI" 前缀

    db = IDE_DATA / "User" / "globalStorage" / "state.vscdb"
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        row = con.execute(
            "SELECT value FROM ItemTable WHERE key LIKE ?", (SECRET_KEY_LIKE,)
        ).fetchone()
    finally:
        con.close()
    if row is None:
        raise RuntimeError("未找到 IDE 登录凭据，请先在 CodeBuddy IDE 中登录")

    blob = bytes(json.loads(row[0])["data"])
    if not blob.startswith(b"v10"):
        raise RuntimeError("未知的凭据加密格式")
    return json.loads(AESGCM(key).decrypt(blob[3:15], blob[15:], b"").decode("utf-8"))


def main():
    session = load_ide_session()
    auth, account = session.get("auth") or {}, session.get("account") or {}
    if not auth.get("accessToken") or not account.get("uid"):
        raise RuntimeError("IDE 凭据缺少 accessToken / uid，可能登录已失效")

    payload = {
        "account": account,
        "accounts": session.get("accounts") or [],
        "auth": auth,
    }
    AUTH_DIR.mkdir(parents=True, exist_ok=True)
    tmp = TARGET.with_suffix(".info.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(TARGET)

    import time
    expires = auth.get("expiresAt", 0)
    print("已同步 IDE 凭据 ->", TARGET)
    print("账号 uid:", account["uid"])
    print("token 过期时间:", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(expires / 1000)) if expires else "未知")
    print("若 converter.py 正在运行，请重启它以加载新凭据。")


if __name__ == "__main__":
    main()
