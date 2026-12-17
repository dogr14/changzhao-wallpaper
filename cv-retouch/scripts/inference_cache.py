"""Local numeric cache. Entries contain arrays and JSON only, never pickled objects."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
from zipfile import BadZipFile

import numpy as np


class InferenceCache:
    def __init__(self, root, digest, gpu, mode):
        self.folder = root/digest
        self.mode = mode
        self.hits = []
        self.misses = []
        self.rebuilt = []
        # Invalidate preprocessing and model changes. The provider also checks
        # the published model SHA before any fresh inference.
        import onnxruntime
        import cv2
        code = Path(__file__).resolve().parent
        versions = [gpu,onnxruntime.__version__,cv2.__version__,np.__version__]
        for name in ("parts_gpu.py","sam_gpu.py","segment_gpu.py","inference_cache.py"):
            versions.append(hashlib.sha256((code/name).read_bytes()).hexdigest())
        for path in sorted((code.parent/"models").glob("*.onnx*")):
            stat = path.stat()
            versions.append((path.name,stat.st_size,stat.st_mtime_ns))
        self.namespace = versions

    def run(self, name, key, compute):
        if self.mode=="off" or (name=="embedding" and self.mode!="features"):
            self.misses.append(name)
            return compute()
        signature = json.dumps([self.namespace,name,key],sort_keys=True,allow_nan=False)
        token = hashlib.sha256(signature.encode()).hexdigest()
        self.folder.mkdir(parents=True,exist_ok=True)
        path = self.folder/f"{name}-{token}.npz"
        if path.exists():
            try:
                with np.load(path,allow_pickle=False) as saved:
                    meta = json.loads(saved["meta"].item())
                    if meta["token"]!=token:
                        raise ValueError("cache metadata mismatch")
                    values = [saved[f"v{i}"] for i in range(meta["count"])]
                self.hits.append(name)
                return (*values,meta["report"])
            except (OSError,ValueError,KeyError,EOFError,BadZipFile):
                self.rebuilt.append(name)
        self.misses.append(name)
        *values,report = compute()
        meta = json.dumps(dict(token=token,count=len(values),report=report),allow_nan=False)
        with tempfile.NamedTemporaryFile(dir=self.folder,delete=False) as tmp:
            temp = Path(tmp.name)
        try:
            with temp.open("wb") as stream:
                np.savez(stream,meta=meta,**{f"v{i}":v for i,v in enumerate(values)})
            os.replace(temp,path)
        finally:
            temp.unlink(missing_ok=True)
        return (*values,report)

    def stats(self):
        return dict(mode=self.mode,hits=self.hits,computed=self.misses,rebuilt=self.rebuilt)


def cached(cache,name,key,compute):
    return compute() if cache is None else cache.run(name,key,compute)


def pixel_key(rgb):
    return hashlib.sha256(np.ascontiguousarray(rgb)).hexdigest()

