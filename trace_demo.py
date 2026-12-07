"""#14352 demo: trace a synthetic scan in a sketch with Snap to point-cloud samples on.

usage: python trace_demo.py <solidcraft.exe> <repo> <scan.ply> <out dir>
"""

import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

exe, repo, scan, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
sys.path.insert(0, str(repo / "examples" / "demo"))
from enclosure_mcp import control  # noqa: E402
from enclosure_ui_mcp import Demo  # noqa: E402

OUTLINE = [(0, 0), (60, 0), (60, 30), (50, 40), (0, 40)]
TOP = 20.0
out.mkdir(parents=True, exist_ok=True)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


work = Path(tempfile.mkdtemp(prefix="cloud-snap-demo-"))
port = free_port()
os.environ["SOLIDCRAFT_CONTROL_TOKEN"] = secrets.token_hex(32)
env = dict(os.environ, SOLIDCRAFT_SETTINGS_DIR=str(work / "settings"), LANG="en_US.UTF-8", SOLIDCRAFT_NO_TELEMETRY="1")
(work / "settings").mkdir()
log = open(work / "app.log", "w")
app = subprocess.Popen([exe, "--control", str(port)], env=env, stdout=log, stderr=subprocess.STDOUT)


def wait_ready():
    for _ in range(1800):
        if app.poll() is not None:
            raise RuntimeError(f"the app exited ({app.returncode}); see {log.name}")
        try:
            r = control(port, "ui.inspect")
            if r.get("ok") and r.get("result", {}).get("viewport"):
                return
        except OSError:
            pass
        time.sleep(0.1)
    raise RuntimeError("the app did not answer")


class D(Demo):
    def execute(self, command, params=None):
        self.settle_camera()
        r = self.ui("engine.execute", {"command": command, "params": params or {}})
        self.settle_camera()
        return r

    def shot(self, name):
        self.settle_camera()
        time.sleep(0.4)
        r = self.ui("ui.screenshot", {"path": str(out / f"{name}.png")})
        print(f"{name}: {r}")

    def resize(self, w, h):
        self.ui("ui.resize", {"width": w, "height": h})
        for _ in range(100):
            vp = self.ui("ui.inspect").get("viewport") or [0, 0, 0, 0]
            if vp[0] + vp[2] >= w - 10:
                break
            time.sleep(0.1)
        self.settle_camera()


try:
    wait_ready()
    d = D(port, None, None, speed=1.0, minimum_caption=0)
    d.resize(1280, 720)
    # An earlier demo's autosave asks to be recovered: leave it for later (nothing is deleted).
    if (d.ui("ui.recover") or {}).get("dialog"):
        d.ui("ui.recover", {"action": "later"})
    if d.ui("ui.home").get("open"):
        d.ui("ui.home", {"open": False})
    d.settle_camera()

    # 1. The preference, on its page.
    d.ui("ui.prefs", {"sketch_snap_to_point_clouds": True, "open": "Sketch"})
    d.shot("1-preference")
    names = [h["name"] for h in d.ui("ui.handles") if "point_clouds" in h["name"]]
    print("preference handles:", names)
    d.ui("ui.prefs", {"button": "ok"})
    d.settle_camera()

    # 2. The scan, a sketch on XY under it, a view from the side.
    d.execute("pointcloud.insert", {"path": scan, "name": "Bracket scan", "point_size": 2})
    d.execute("sketch.create", {"plane": "XY"})
    d.ui("ui.camera", {"target": [30, 20, 10], "yaw": -0.5, "pitch": 0.45, "distance": 160})
    d.settle_camera()

    # 3. Line tool, hover a corner of the scan's top face.
    d.tool("sketch.line")
    corner = d.ui("ui.worldToScreen", {"points": [[60, 0, TOP]]})[0]
    d.glide((corner[0] + 1, corner[1] + 1), 0.6)
    d.glide(tuple(corner), 0.3)
    d.wait(0.5)
    print("hover:", json.dumps(d.ui("ui.inspect").get("hover")))
    d.shot("2-hover-sample")

    # 4. Trace the outline: click each corner sample, then the first point again to close.
    for x, y in OUTLINE + OUTLINE[:1]:
        p = d.ui("ui.worldToScreen", {"points": [[x, y, TOP]]})[0]
        d.click(tuple(p), dur=0.5, settle=0.4)
    d.key("Escape")
    sk = d.execute("sketch.inspect")
    (out / "sketch.json").write_text(json.dumps(sk, indent=1))
    print("curves:", len(sk.get("curves", [])))
    vp = d.ui("ui.inspect")["viewport"]
    d.glide((vp[0] + vp[2] * 0.25, vp[1] + vp[3] * 0.85), 0.4)
    d.key("Escape")
    d.shot("3-traced")

    # 5. A small window: the hover feedback by the view's right edge stays inside it.
    d.resize(800, 560)
    vp = d.ui("ui.inspect")["viewport"]
    print("small viewport:", vp)
    # The free part of the view lies between the floating Browser and Sketch panels: put the
    # scan's middle there.
    # (window points, at the view's middle; the outline's first corner falls clear of both).
    d.ui("ui.camera", {"target": [30, 20, 10], "yaw": -0.5, "pitch": 0.45, "distance": 200})
    d.settle_camera()
    d.tool("sketch.line")
    corner = d.ui("ui.worldToScreen", {"points": [[0, 0, TOP]]})[0]
    print("corner on screen:", corner)
    print("corner on screen:", corner)
    d.glide((corner[0] + 1, corner[1] + 1), 0.6)
    d.glide(tuple(corner), 0.3)
    d.wait(0.5)
    print("hover:", json.dumps(d.ui("ui.inspect").get("hover")))
    print("label rect:", [h for h in d.ui("ui.handles") if "cloud_snap" in h["name"]])
    d.shot("4-small-window")
    d.key("Escape")
    d.key("Escape")
    d.ui("ui.prefs", {"open": "Sketch"})
    d.settle_camera()
    d.glide((790, 300), 0.3)
    d.ui("ui.scroll", {"x": 600, "y": 400, "delta": -290, "unit": "point"})
    d.settle_camera()
    d.glide((790, 120), 0.3)
    d.shot("5-preference-small-window")
    d.ui("ui.prefs", {"button": "cancel"})
finally:
    try:
        control(port, "app.quit", {"force": True})
        app.wait(15)
    except Exception:
        app.kill()
    log.close()
    print("work:", work)
