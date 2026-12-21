"""Ses modelini indirir (seda-v0.2, ~75 MB). Yalnizca Python standart kutuphanesi kullanir."""
import os
import urllib.request

BASE = "https://huggingface.co/atasoglu/seda-v0.2/resolve/main/"
FILES = ["tokens.txt", "joiner.int8.onnx", "decoder.onnx", "encoder.int8.onnx"]
dest = os.path.join(os.environ.get("LOCALAPPDATA", "."), "KusBakisi", "models", "seda-v0.2")
os.makedirs(dest, exist_ok=True)
for name in FILES:
    path = os.path.join(dest, name)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        print("var:", name)
        continue
    print("indiriliyor:", name, "...")
    urllib.request.urlretrieve(BASE + name, path + ".part")
    os.replace(path + ".part", path)
print("Bitti ->", dest)
