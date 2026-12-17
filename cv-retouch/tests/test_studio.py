import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from retouch import DEFAULT, metadata, np, cv2
from PIL import Image
from inference_cache import InferenceCache
from retouch_core import sample


class Studio(unittest.TestCase):
    def test_cache_and_repair(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = InferenceCache(Path(folder),"input","RTX 2060","masks")
            calls = []
            def run():
                calls.append(1)
                return np.array([1,2]),{"provider":"DmlExecutionProvider"}
            first = cache.run("pose","test",run)
            second = cache.run("pose","test",run)
            np.testing.assert_array_equal(first[0],second[0])
            self.assertEqual(len(calls),1)
            next(cache.folder.glob("*.npz")).write_bytes(b"truncated")
            cache.run("pose","test",run)
            self.assertEqual(cache.rebuilt,["pose"])
            cache.run("pose","other",run)
            self.assertEqual(len(calls),3)

    def test_recipe_replay_quality_and_mask_integrity(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            src = base/"测试.png"
            rng = np.random.default_rng(2026)
            original = rng.integers(90,160,(351,521,4),dtype=np.uint8)
            original[:,:,3] = 255
            original[:30,:,3] = 0
            Image.fromarray(original).save(src)
            recipe = json.loads(DEFAULT.read_text(encoding="utf-8-sig"))
            recipe["source"] = metadata(src)[0]
            mask = np.zeros((256,256),np.uint8)
            mask[64:192,64:192] = 1
            packed = base64.b64encode(np.packbits(mask)).decode()
            recipe["parts"] = {"face":{"rect":[0,0,1,1],"angle":0,"semantic_mask":packed}}
            recipe["edits"] = {}
            legacy = base/"legacy.json"
            legacy.write_text(json.dumps(recipe))
            settings = base/"settings.json"
            settings.write_text(json.dumps({"preset":"neutral","frequency":{"face":{"high":.3,"low":.4}}}))

            def run(path,output,*extra,ok=True):
                cmd = [sys.executable,str(ROOT/"scripts/studio.py"),"--input",str(src),
                       "--recipe",str(path),"--out",str(base/output),*map(str,extra)]
                result = subprocess.run(cmd,capture_output=True)
                self.assertEqual(result.returncode==0,ok,result.stdout+result.stderr)
                self.assertEqual(json.loads(result.stdout)["ok"],ok)
            run(legacy,"a","--settings",settings)
            portable = base/"a/recipe.json"
            self.assertNotIn("semantic_mask",portable.read_text())
            run(portable,"b")
            with Image.open(base/"a/portrait.jpg") as jpg:
                self.assertEqual(jpg.size,(521,351))
            a = np.array(Image.open(base/"a/retouched.png"))
            b = np.array(Image.open(base/"b/retouched.png"))
            np.testing.assert_array_equal(a,b)
            np.testing.assert_array_equal(original[:,:,3],a[:,:,3])
            np.testing.assert_array_equal(original[:70],a[:70])
            self.assertTrue(np.any(a!=original))
            (base/"a/mask_00.png").write_bytes(b"corrupt")
            run(portable,"c",ok=False)
            self.assertFalse((base/"c").exists())

    def test_cubic_transparent_boundary(self):
        rgba = np.zeros((32,32,4),np.uint8)
        rgba[:,16:] = [30,90,135,255]
        y,x = np.indices(rgba.shape[:2],dtype=np.float32)
        result = sample(rgba,x+.5,y,cv2.INTER_CUBIC)
        np.testing.assert_array_equal(result[12,15,:3],[30,90,135])
        self.assertTrue(0<result[12,15,3]<255)

