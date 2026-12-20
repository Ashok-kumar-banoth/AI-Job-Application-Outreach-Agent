"""Explicit, opt-in download of pinned MiniLM files; never downloads resume data."""
import argparse, hashlib
from pathlib import Path
import requests
from .semantic import REVISION, EXPECTED_SHA256

def main():
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,default=Path("models/minilm"));args=p.parse_args()
    args.directory.mkdir(parents=True,exist_ok=True)
    for name in ("onnx/model.onnx","tokenizer.json"):
        dest=args.directory/name.split("/")[-1];tmp=dest.with_suffix(dest.suffix+".tmp")
        url=f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REVISION}/{name}"
        with requests.get(url,stream=True,timeout=60) as res:
            res.raise_for_status()
            with tmp.open("wb") as stream:
                for chunk in res.iter_content(1024*1024): stream.write(chunk)
        if hashlib.sha256(tmp.read_bytes()).hexdigest()!=EXPECTED_SHA256[dest.name]:
            tmp.unlink();raise ValueError("Downloaded model failed integrity check")
        tmp.replace(dest)
        print(dest.name,hashlib.sha256(dest.read_bytes()).hexdigest())
if __name__=="__main__":main()
