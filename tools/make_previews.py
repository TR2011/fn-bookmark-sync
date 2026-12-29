#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从真实界面重新生成两张预览图（docs/插件面板预览.png、docs/连接卡片预览.png）。

做法：
  1. 用本地静态服务渲染插件面板 popup.html（注入示例数据），Edge 无头截屏；
  2. 起一个临时数据目录的服务端实例，灌入示例设备与书签，再用 Edge 无头截管理端页面；
  3. 用 Pillow 裁切到界面区域，2 倍像素降采样输出。

只依赖标准库 + Pillow + 本机 Edge，不改动仓库里的界面代码。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_edge() -> str:
    for p in EDGE_PATHS:
        if Path(p).exists():
            return p
    raise SystemExit("找不到 Microsoft Edge，无法无头截屏")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def port_busy(port: int) -> bool:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return False
        except OSError:
            return True


def wait_http(url: str, timeout: float = 15) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as r:
                if r.status < 500:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def shot(edge: str, url: str, size: str, out: Path, scale: int = 2) -> Path:
    profile = Path(tempfile.mkdtemp(prefix="edge-preview-"))
    cmd = [
        edge, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        f"--window-size={size}", f"--force-device-scale-factor={scale}",
        f"--user-data-dir={profile}", "--virtual-time-budget=4000",
        f"--screenshot={out}", url,
    ]
    subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    shutil.rmtree(profile, ignore_errors=True)
    if not out.exists():
        raise SystemExit(f"截屏失败：{url}")
    return out


def crop(src: Path, box, dst: Path, resize=None) -> None:
    from PIL import Image
    img = Image.open(src)
    img = img.crop(box)
    if resize:
        img = img.resize(resize, Image.LANCZOS)
    img.save(dst)
    print(f"生成 {dst.name} {img.width}x{img.height}")


# ---------------------------------------------------------------- 插件面板
PANEL_FILL = r"""
<script>
(function () {
  function $(id) { return document.getElementById(id); }
  document.body.style.margin = '10px';
  document.body.style.background = '#eef1f3';
  $('serverUrl').value = 'http://192.168.1.10:8765';
  $('serverUrlAlt').value = 'https://fav.example.com:8765';
  $('username').value = 'oldkevin';
  $('password').value = 'favsync1';
  $('deviceName').value = '办公台式 Edge';
  $('deviceHint').textContent = '设备指纹 3f9a2c41 · 重装也认回';
  $('stateBadge').className = 'state ok';
  $('stateText').textContent = '已同步';
  $('userTag').textContent = 'oldkevin';
  $('channelTag').textContent = '内网 · 192.168.1.10:8765';
  $('channelTag').className = 'mono';
  $('channelTag').title = '内网 · http://192.168.1.10:8765';
  $('lastSync').textContent = '今天 22:32';
  $('localCount').textContent = '128';
  $('cloudCount').textContent = '128';
  $('deviceCount').textContent = '3';
  $('autoSync').checked = false;
  $('syncOnChange').checked = true;
  $('pullEnabled').checked = false;
  document.querySelectorAll('#intervalSeg button').forEach(function (b) {
    b.classList.toggle('active', b.dataset.min === '15');
  });
  $('snapChips').innerHTML = ['21:32|128', '12/17 19:32|126', '12/16 19:32|126', '12/15 16:32|119']
    .map(function (s, i) {
      var a = s.split('|');
      return '<button type="button" class="chip' + (i === 0 ? ' active' : '') + '">' +
        a[0] + '<small>' + a[1] + '</small></button>';
    }).join('');
  $('restoreBtn').disabled = false;
  $('pullDevices').innerHTML = '<button type="button" class="chip active">全部</button>' +
    '<button type="button" class="chip">MacBook Air 96</button>' +
    '<button type="button" class="chip">家里 Chrome 74</button>';
  $('pullBtn').disabled = false;
  $('syncBtn').disabled = false;
  $('webBtn').disabled = false;
})();
</script>
"""


def build_popup_preview(web_root: Path) -> Path:
    html = (ROOT / "extension" / "popup.html").read_text("utf-8")
    html = html.replace('<script type="module" src="popup.js"></script>', PANEL_FILL)
    out = web_root / "extension" / "_preview_panel.html"
    out.write_text(html, "utf-8")
    return out


# ---------------------------------------------------------------- 管理端
def bookmarks_tree(n: int):
    """造一棵带文件夹、网址不重复的书签树。"""
    sites = [
        ("飞牛 OS 官网", "https://www.fnnas.com/"),
        ("GitHub", "https://github.com/"),
        ("MDN Web Docs", "https://developer.mozilla.org/zh-CN/"),
        ("国家统计局", "https://www.stats.gov.cn/"),
        ("中国天气网", "https://www.weather.com.cn/"),
        ("B 站", "https://www.bilibili.com/"),
        ("知乎", "https://www.zhihu.com/"),
        ("少数派", "https://sspai.com/"),
        ("掘金", "https://juejin.cn/"),
        ("Docker Hub", "https://hub.docker.com/"),
        ("Python 文档", "https://docs.python.org/zh-cn/3/"),
        ("SQLite", "https://www.sqlite.org/"),
        ("Stack Overflow", "https://stackoverflow.com/"),
        ("飞牛论坛", "https://club.fnnas.com/"),
        ("阿里云", "https://www.aliyun.com/"),
        ("腾讯云", "https://cloud.tencent.com/"),
    ]
    folders = ["常用", "技术文档", "工作", "收藏夹栏", "稍后读"]
    children = []
    i = 0
    while i < n:
        name = folders[len(children) % len(folders)]
        sub = []
        for k in range(min(n - i, 26)):
            title, url = sites[(i + k) % len(sites)]
            sub.append({"id": str(1000 + i + k), "title": f"{title} {i + k + 1}", "url": url + f"?p={i + k + 1}"})
        children.append({"id": str(len(children) + 1), "title": name, "children": sub})
        i += len(sub)
    return [{"id": "0", "title": "", "children": children}]


def seed(port: int) -> str:
    base = f"http://127.0.0.1:{port}"
    req = urllib.request.Request(
        base + "/api/v1/setup/register",
        data=json.dumps({"username": "oldkevin", "password": "Favsync@2026", "displayName": "管理员"}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    token = json.load(urllib.request.urlopen(req, timeout=10))["token"]

    def call(path, payload):
        r = urllib.request.Request(base + path, data=json.dumps(payload).encode(),
                                   headers={"Content-Type": "application/json",
                                            "Authorization": "Bearer " + token}, method="POST")
        return json.load(urllib.request.urlopen(r, timeout=20))

    call("/api/v1/network", {"lanUrl": "http://192.168.1.10:8765",
                             "wanUrl": "https://fav.example.com:18080"})

    devices = [
        ("8f1c2a4e-6b33-4f8a-9a11-2c0d5e7f9a01", "办公台式 Edge", "Microsoft Edge 131", 128, 5),
        ("a3d7f942-1c58-4b26-8d7e-6f0a1b2c3d4e", "MacBook Air Safari", "Safari 18", 96, 2),
        ("c5e1b8d0-77aa-4c19-9f3b-8a2e4d6c0b7f", "家里 Chrome", "Chrome 131", 74, 2),
    ]
    for cid, name, browser, count, times in devices:
        for t in range(times):
            call("/api/v1/sync", {"clientId": cid, "deviceName": name, "browser": browser,
                                  "bookmarkCount": count, "pull": False, "reason": "manual",
                                  "tree": bookmarks_tree(count)})
    # 最后同步主设备，让「办公台式 Edge」排在设备卡片第一位
    call("/api/v1/sync", {"clientId": devices[0][0], "deviceName": devices[0][1],
                          "browser": devices[0][2], "bookmarkCount": devices[0][3],
                          "pull": False, "reason": "manual", "tree": bookmarks_tree(devices[0][3])})
    return token


def build_admin_preview(web_root: Path, token: str) -> Path:
    html = (web_root / "index.html").read_text("utf-8")
    inject = ('<script>try{localStorage.setItem("fn_session", %s);}catch(e){}</script>\n'
              % json.dumps(token))
    html = html.replace("</head>", inject + "</head>", 1)
    out = web_root / "_preview_admin.html"
    out.write_text(html, "utf-8")
    return out


def main() -> None:
    PY = sys.executable
    tmp = Path(tempfile.mkdtemp(prefix="favsync-preview-"))
    http_port = free_port()
    srv_port = 8765 if not port_busy(8765) else free_port()
    edge = find_edge()

    static = subprocess.Popen([PY, "-m", "http.server", str(http_port), "--bind", "127.0.0.1"],
                              cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    server = subprocess.Popen([PY, str(ROOT / "server" / "server.py"),
                               "--host", "127.0.0.1", "--port", str(srv_port),
                               "--data", str(tmp / "data"), "--config", str(tmp / "config.json"),
                               "--web", str(ROOT / "server" / "web")],
                              cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_http(f"http://127.0.0.1:{http_port}/extension/popup.html"):
            raise SystemExit("静态服务启动失败")
        if not wait_http(f"http://127.0.0.1:{srv_port}/api/v1/health"):
            raise SystemExit("服务端启动失败")

        # ① 插件面板
        panel_html = build_popup_preview(ROOT)
        raw = tmp / "panel.png"
        shot(edge, f"http://127.0.0.1:{http_port}/extension/{panel_html.name}", "800,470", raw)
        crop(raw, (0, 0, 1600, 906), DOCS / "插件面板预览.png", (796, 451))

        # ② 管理端连接卡片
        token = seed(srv_port)
        admin_html = build_admin_preview(ROOT / "server" / "web", token)
        raw2 = tmp / "admin.png"
        shot(edge, f"http://127.0.0.1:{srv_port}/{admin_html.name}", "1400,860", raw2)
        crop(raw2, (0, 0, 2800, 1380), DOCS / "连接卡片预览.png", (1280, 631))
    finally:
        for p in (static, server):
            p.terminate()
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()
        for f in (ROOT / "extension" / "_preview_panel.html",
                  ROOT / "server" / "web" / "_preview_admin.html"):
            if f.exists():
                f.unlink()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
