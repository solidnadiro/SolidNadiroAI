"""Canlı LM Studio kontrolü (pytest dışı): sunucu, VRAM swap, tool-calling ve vision."""
import base64
import io
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw  # noqa: E402

from nadiroforge import lmstudio  # noqa: E402
from nadiroforge.sw_tools import openai_tools  # noqa: E402

print("server:", lmstudio.ensure_server())
t = time.time()
print("coder:", lmstudio.VRAM.ensure("coder"), f"{time.time() - t:.1f}s", "loaded:", lmstudio.loaded_models())
r = lmstudio.chat("coder", [{"role": "system", "content": "SolidWorks ajanısın, araç çağır."},
                            {"role": "user", "content": "Yeni bir parça oluştur."}], tools=openai_tools())
msg = r.choices[0].message
print("tool_calls:", [(c.function.name, c.function.arguments) for c in (msg.tool_calls or [])], "| text:", (msg.content or "")[:200])

img = Image.new("RGB", (320, 240), "white")
d = ImageDraw.Draw(img)
d.rectangle([60, 60, 260, 180], outline="black", width=4)
d.ellipse([140, 100, 180, 140], outline="black", width=4)
d.text((130, 190), "100 x 60 mm", fill="black")
buf = io.BytesIO(); img.save(buf, "PNG")
from nadiroforge.agent import Agent  # noqa: E402
a = Agent(lambda e: None)
t = time.time()
print("vision:", a.vision_json(base64.b64encode(buf.getvalue()).decode(),
                               'Bu çizimde ne var? SADECE JSON: {"shape": "", "holes": 0, "dims_mm": ""}'),
      f"{time.time() - t:.1f}s")
