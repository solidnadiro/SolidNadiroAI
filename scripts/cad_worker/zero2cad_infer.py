"""Zero-to-CAD-Qwen3-VL-2B (Autodesk Research, Apache-2.0) yerel çıkarım: görüntüler -> CadQuery kodu (stdout JSON)."""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
model_dir, images = sys.argv[1], sys.argv[2:]
import torch
from PIL import Image
from transformers import AutoProcessor, Qwen3VLForConditionalGeneration
model = Qwen3VLForConditionalGeneration.from_pretrained(model_dir, torch_dtype=torch.bfloat16, device_map="cuda")
proc = AutoProcessor.from_pretrained(model_dir)
views = [Image.open(p).convert("RGB").resize((256, 256)) for p in images[:8]]
msgs = [{"role": "system", "content": "You are a CAD code assistant. Given multiple rendered views of a 3D shape, generate clean, well-structured CadQuery Python code that accurately reproduces the geometry."},
        {"role": "user", "content": [*[{"type": "image", "image": v} for v in views], {"type": "text", "text": "Generate CadQuery code for this shape."}]}]
text = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
inp = proc(text=text, images=views, return_tensors="pt").to(model.device)
out = model.generate(**inp, max_new_tokens=3072, do_sample=False)
code = proc.batch_decode(out[:, inp.input_ids.shape[1]:], skip_special_tokens=True)[0]
print("@@JSON" + json.dumps({"ok": True, "code": code}, ensure_ascii=False))
