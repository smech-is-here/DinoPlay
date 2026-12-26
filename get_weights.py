"""Downloads the trained DinoPlay weights from this repository's GitHub release into model_ft/."""
import urllib.request
from pathlib import Path

URL = "https://github.com/smech-is-here/DinoPlay/releases/download/v1.0/"
OUT = Path(__file__).resolve().parent / "model_ft"
OUT.mkdir(exist_ok=True)
for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "model.safetensors"):
    print("downloading", name, flush=True)
    urllib.request.urlretrieve(URL + name, OUT / (name + ".part"))
    (OUT / (name + ".part")).replace(OUT / name)
print("done")
