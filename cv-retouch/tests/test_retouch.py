import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import retouch_core as core
from retouch import DEFAULT, SRGB, load, metadata
from retouch_core import cv2, np, process, validate
from PIL import Image


def recipe():
    return json.loads(DEFAULT.read_text(encoding="utf-8-sig"))


def square(a,b):
    return [[a,a],[b,a],[b,b],[a,b]]


def sample():
    rng = np.random.default_rng(123)
    gray = rng.normal(140,5,(780,860,1))
    pixels = (gray+[40,0,-15]).astype(np.uint8)
    pixels[:,550:,:] //= 2
    r = recipe()
    r["skin"].update(strength=.95,texture=.1,include=[square(.02,.98)],
                     exclude=[square(.4,.55)],radius=.006)
    r["warp"]["protect"] = [square(.1,.2)]
    return pixels,r


class Effects(unittest.TestCase):
    def test_off_and_exposure(self):
        ramp = np.repeat(np.arange(256,dtype=np.uint8)[None,:,None],3,axis=2)
        r = recipe()
        np.testing.assert_array_equal(process(ramp.copy(),r)[0],ramp)
        r["color"]["ev"] = 1
        edited = process(ramp.copy(),r)[0]
        linear = lambda n: ((n/255+.055)/1.055)**2.4
        self.assertAlmostEqual(linear(float(edited[0,120,0]))/linear(120),2,delta=.025)
        for name in r["color"]:
            s = recipe()
            s["color"][name] = 1 if name=="ev" else 30
            self.assertFalse(np.array_equal(process(sample()[0],s)[0],sample()[0]),name)

    def test_move_and_lock(self):
        rgb = np.zeros((1001,1001,3),np.uint8)
        rgb[500,500] = 255
        r = recipe()
        move = dict(start=[.5,.5],end=[.51,.5],radius=.15)
        r["warp"]["moves"] = [move]
        out = process(rgb,r)[0]
        self.assertEqual(out[500,510,0],255)
        self.assertFalse(out[:340].any())
        r["warp"]["moves"].append(dict(start=[.51,.5],end=[.52,.5],radius=.15))
        self.assertEqual(process(rgb,r)[0][500,520,0],255)
        r["warp"]["protect"] = [square(.35,.66)]
        np.testing.assert_array_equal(process(rgb,r)[0],rgb)
        r["warp"] = dict(protect=[],moves=[dict(start=[0,.5],end=[.01,.5],radius=.15)])
        with self.assertRaisesRegex(ValueError,"bounds"):
            process(rgb,r)

    def test_rgba_edges(self):
        rgba = np.zeros((201,201,4),np.uint8)
        rgba[:,:101] = [213,61,115,255]
        r = recipe()
        r["warp"]["moves"] = [dict(start=[.5,.5],end=[.5125,.5],radius=.2)]
        out = process(rgba,r)[0]
        partial = (out[:,:,3]>0)&(out[:,:,3]<255)
        self.assertTrue(partial.any())
        self.assertTrue((out[partial,:3]==[213,61,115]).all())
        r["warp"]["moves"] = []
        r["color"]["ev"] = .4
        np.testing.assert_array_equal(process(rgba.copy(),r)[0][:,:,3],rgba[:,:,3])

    def test_skin(self):
        rgb,r = sample()
        result = process(rgb.copy(),r)[0]
        for region in (np.s_[:10],np.s_[100:130,100:130],np.s_[320:390,360:450]):
            np.testing.assert_array_equal(result[region],rgb[region])
        roi = np.s_[220:300,210:310,1]
        self.assertLess(result[roi].std(),rgb[roi].std())
        r["skin"]["texture"] = .95
        self.assertGreater(process(rgb.copy(),r)[0][roi].std(),result[roi].std())
        r["skin"]["include"] = []
        np.testing.assert_array_equal(process(rgb.copy(),r)[0],rgb)

    def test_crop_and_seams(self):
        rgb,r = sample()
        r["warp"]["moves"] = [dict(start=[.6,.65],end=[.607,.65],radius=.18)]
        r["color"].update(warmth=8,contrast=4,saturation=7)
        rect = np.s_[410:620,410:620]
        full = process(rgb.copy(),r)[0]
        crop = process(rgb.copy(),r,region=rect)[0]
        np.testing.assert_array_equal(full[rect],crop[rect])
        with patch.object(core,"TILE",2048):
            other = process(rgb.copy(),r)[0]
        np.testing.assert_array_equal(full,other)

    def test_invalid(self):
        source = dict(sha256="abcd",width=1001,height=1001)
        r = recipe()
        r["source"] = source.copy()
        validate(r,source)
        for section,key,value in [
            ("source","width",13),("source","sha256","x"),("color","ev",float("nan")),
            ("color","blue",0),("color","warmth",101),("skin","radius",0),
            ("warp","moves",[dict(start=[.1,.2],end=[.5,.2],radius=.4)]),
            ("skin","exclude",[[[0,0],[.9,.9],[1,.1],[.1,.8]]])]:
            bad = copy.deepcopy(r)
            bad[section][key] = value
            with self.assertRaises(ValueError):
                validate(bad,source)


class Commands(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as name:
            base = Path(name)
            filename = base/"测试.png"
            img,r = sample()
            Image.fromarray(img).save(filename,icc_profile=SRGB.tobytes())
            original = filename.read_bytes()

            def run(command,folder,*args,ok=True):
                result = subprocess.run([sys.executable,str(ROOT/"scripts/retouch.py"),command,
                    "--input",str(filename),"--out",str(base/folder),*map(str,args)],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                self.assertEqual(result.returncode==0,ok,result.stdout+result.stderr)
                self.assertEqual(json.loads(result.stdout)["ok"],ok)
            run("inspect","a")
            run("inspect","a",ok=False)
            neutral = base/"a/v00.json"
            run("export","b","--recipe",neutral)
            np.testing.assert_array_equal(img,np.array(Image.open(base/"b/retouched.png")))
            r["source"] = json.loads(neutral.read_text())["source"]
            r["color"]["ev"] = .2
            r["warp"]["moves"] = [dict(start=[.3,.5],end=[.31,.5],radius=.1)]
            active = base/"v01.json"
            active.write_text(json.dumps(r))
            run("preview","c","--recipe",active,"--debug","--crop","150,200,100,100")
            self.assertTrue((base/"c/debug.png").exists())
            with Image.open(base/"c/crop.jpg") as crop:
                self.assertEqual(crop.size,(200,100))
            run("export","d","--recipe",active)
            run("export","e","--recipe",base/"c/recipe.json")
            np.testing.assert_array_equal(np.array(Image.open(base/"d/retouched.png")),
                                          np.array(Image.open(base/"e/retouched.png")))
            self.assertEqual(original,filename.read_bytes())

    def test_formats(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)/"图.jpg"
            exif = Image.Exif()
            exif[274] = 6
            Image.new("RGB",(3200,1800),"red").save(path,exif=exif)
            self.assertEqual(metadata(path)[0]["width"],1800)
            self.assertEqual(load(path,True).shape,(1280,720,3))
            self.assertEqual(load(path,False).shape,(3200,1800,3))
            path = path.with_suffix(".png")
            Image.new("I;16",(40,40)).save(path)
            with self.assertRaisesRegex(ValueError,"8-bit"):
                metadata(path)


if __name__=="__main__":
    unittest.main()
