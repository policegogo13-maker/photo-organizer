"""만든 모델을 위키미디어 공용 사진으로 확인: 주제별로 어떤 점수가 나오는지 출력 (조정용)."""
import io
import json
import os
import sys
import urllib.parse
import urllib.request

import numpy as np
import onnxruntime as ort
from PIL import Image

OUT = sys.argv[1]
meta = json.load(open(os.path.join(OUT, "clip_topics.json"), encoding="utf-8"))
sess = ort.InferenceSession(os.path.join(OUT, "clip_image.onnx"))
UA = {"User-Agent": "PhotoOrganizerModelCheck/1.0 (github actions)"}


def prep(im):
    im = im.convert("RGB")
    s = 224 / min(im.size)
    im = im.resize((max(224, round(im.width * s)), max(224, round(im.height * s))), Image.BICUBIC)
    l, t = (im.width - 224) // 2, (im.height - 224) // 2
    a = np.asarray(im.crop((l, t, l + 224, t + 224)), dtype=np.float32) / 255
    a = (a - meta["mean"]) / meta["std"]
    return a.transpose(2, 0, 1)[None].astype(np.float32)


T = np.array(list(meta["topics"].values()), dtype=np.float32)
N = np.array(meta["negatives"], dtype=np.float32)
names = list(meta["topics"])


def score(e):
    logits = meta["logit_scale"] * np.concatenate([T @ e, N @ e])
    p = np.exp(logits - logits.max())
    p /= p.sum()
    return p[:len(names)]


queries = {"뜨개질": "knitting", "조경 현장": "landscaping construction", "요리": "cooking dish", "운동": "gym workout",
           "반려동물": "pet cat", "꽃·식물": "flowers bouquet", "카페·디저트": "latte art", "아이": "toddler playing",
           "등산": "hiking trail", "인테리어": "living room interior", "책·공부": "books desk", "영수증": "receipt",
           "-": "selfie", "--": "city street", "---": "beach", "----": "dog", "-----": "receipt"}
for want, q in queries.items():
    url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6"
           f"&gsrlimit=6&gsrsearch={urllib.parse.quote(q)}&prop=imageinfo&iiprop=url&iiurlwidth=400")
    try:
        pages = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))["query"]["pages"]
    except Exception as ex:
        print("search failed", q, ex)
        continue
    for pg in pages.values():
        try:
            u = pg["imageinfo"][0]["thumburl"]
            im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read()))
            e = sess.run(None, {"pixel_values": prep(im)})[0][0]
            p = score(e)
            best = int(p.argmax())
            top = sorted(zip(names, p), key=lambda x: -x[1])[:2]
            print(f"[{want:6}] {q:22} → " + ", ".join(f"{n} {v:.2f}" for n, v in top) + f"  {pg['title'][:45]}")
        except Exception as ex:
            print("img failed", ex)
