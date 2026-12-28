"""CLIP(ViT-B/32) 사진 인코더를 ONNX(8비트)로 만들고, 주제별 글 벡터를 미리 계산해 둠.
프로그램(PC)은 사진 인코더만 받아서 PC 안에서 사진을 분석함 (사진을 인터넷으로 보내지 않음)."""
import hashlib
import json
import os
import sys

import numpy as np
import torch
from transformers import CLIPModel, CLIPTokenizer

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
NAME = "openai/clip-vit-base-patch32"
model = CLIPModel.from_pretrained(NAME).eval()
tok = CLIPTokenizer.from_pretrained(NAME)
cfg = json.load(open(os.path.join(os.path.dirname(__file__), "topics.json"), encoding="utf-8"))


class Vision(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.v, self.p = m.vision_model, m.visual_projection

    def forward(self, pixel_values):
        e = self.p(self.v(pixel_values=pixel_values).pooler_output)
        return e / e.norm(dim=-1, keepdim=True)


fp32 = os.path.join(OUT, "clip_image_fp32.onnx")
torch.onnx.export(Vision(model), torch.randn(1, 3, 224, 224), fp32, input_names=["pixel_values"],
                  output_names=["embeds"], dynamic_axes={"pixel_values": {0: "n"}, "embeds": {0: "n"}},
                  opset_version=17, dynamo=False)
from onnxruntime.quantization import QuantType, quantize_dynamic
q = os.path.join(OUT, "clip_image.onnx")
quantize_dynamic(fp32, q, weight_type=QuantType.QUInt8)


@torch.no_grad()
def text_vec(phrases):
    texts = [t.format(p) for p in phrases for t in cfg["templates"]]
    t = tok(texts, padding=True, return_tensors="pt")
    out = model.text_model(input_ids=t["input_ids"], attention_mask=t["attention_mask"])
    e = model.text_projection(out.pooler_output)
    e = e / e.norm(dim=-1, keepdim=True)
    m = e.mean(0)
    return (m / m.norm()).tolist()


topics = {k: text_vec(v) for k, v in cfg["topics"].items()}
negs = [text_vec([n]) for n in cfg["negatives"]]
meta = {"model": NAME, "dim": 512, "size": 224, "mean": [0.48145466, 0.4578275, 0.40821073],
        "std": [0.26862954, 0.26130258, 0.27577711], "logit_scale": float(model.logit_scale.exp()),
        "topics": topics, "negatives": negs, "negative_names": cfg["negatives"]}
json.dump(meta, open(os.path.join(OUT, "clip_topics.json"), "w", encoding="utf-8"), ensure_ascii=False)
for f in ("clip_image.onnx", "clip_topics.json"):
    p = os.path.join(OUT, f)
    print(f, os.path.getsize(p), hashlib.sha256(open(p, "rb").read()).hexdigest())
os.remove(fp32)
