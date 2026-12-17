"""Regression tests for source-aligned part selection, movement, and grading."""
import base64
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import retouch_core as core
from retouch_core import np, process, validate
from retouch import DEFAULT


def fixture():
    r = json.loads(DEFAULT.read_text(encoding="utf-8-sig"))
    r["source"] = {"width":801,"height":801,"sha256":"test"}
    region = np.zeros((256,256),np.uint8)
    region[48:208,48:208] = 1
    part = {"angle":0,"rect":[.25,.25,.75,.75],
            "semantic_mask":base64.b64encode(np.packbits(region)).decode("ascii")}
    r["parts"] = {"face":part}
    r["edits"] = {"face":{}}
    return np.full((801,801,4),[100,100,100,255],np.uint8),r


class LocalEdits(unittest.TestCase):
    def test_neighboring_finger_warning(self):
        from parts_gpu import check_finger
        bounds = (np.zeros(2),np.ones(2))
        scale = np.array([800,800])
        selected = np.zeros((256,256),np.uint8)
        selected[40:210,70:94] = 255
        self.assertIsNone(check_finger(selected,bounds,scale,{"points":[[.32,.5]]}))
        self.assertIn("disagrees",check_finger(selected,bounds,scale,{"negative":[[.32,.5]]}))
        selected[40:210,94:160] = 255
        self.assertIn("broad",check_finger(selected,bounds,scale,{}))

    def test_neutral_disabled_and_invalid(self):
        rgb,r = fixture()
        validate(r,r["source"])
        np.testing.assert_array_equal(process(rgb.copy(),r)[0],rgb)
        r["edits"]["face"] = {"enabled":False,"color":{"ev":1},"width":-5}
        np.testing.assert_array_equal(process(rgb.copy(),r)[0],rgb)
        for edits in ({"unknown":{}},{"face":{"width":13}},{"face":{"color":{"bad":1}}},
                      {"face":{"opacity":-1}},{"face":{"moves":[{"start":[0,0],"end":[1,1],"radius":.1}]}}):
            r["edits"] = edits
            with self.assertRaises(ValueError):
                validate(r,r["source"])

    def test_area_only_and_overlap(self):
        rgb,r = fixture()
        rgb[400,410,3] = 0
        polygon = [[[.43,.43],[.47,.43],[.47,.47],[.43,.47]]]
        r["edits"]["face"] = {"color":{"ev":1},"exclude":polygon,"opacity":.5}
        result = process(rgb.copy(),r)[0]
        self.assertGreater(result[400,400,0],100)
        self.assertLess(result[400,400,0],130)
        self.assertEqual(result[360,360,0],100)
        self.assertEqual(result[400,410,0],100)
        np.testing.assert_array_equal(result[:,0:250],rgb[:,0:250])
        np.testing.assert_array_equal(result[:,:,3],rgb[:,:,3])
        r["parts"]["second"] = copy.deepcopy(r["parts"]["face"])
        r["edits"]["second"] = {"color":{"ev":.5}}
        self.assertGreater(process(rgb.copy(),r)[0][400,400,0],result[400,400,0])

    def test_axis_scale_and_mask_tracking(self):
        rgb,r = fixture()
        rgb[:,:,3] = 0
        rgb[275:526,275:526,3] = 255
        r["edits"]["face"] = {"width":10,"color":{"ev":1},"feather":0}
        out = process(rgb.copy(),r)[0]
        self.assertEqual(out[400,535,3],255)
        self.assertGreater(out[400,535,0],125)
        self.assertEqual(out[535,400,3],0)
        r["edits"]["face"]["angle"] = 90
        rotated = process(rgb.copy(),r)[0]
        self.assertEqual(rotated[400,535,3],0)
        self.assertEqual(rotated[535,400,3],255)
        r["edits"]["face"] = {"length":-10}
        self.assertEqual(process(rgb,r)[0][520,400,3],0)

    def test_brush_locks_and_tile_seams(self):
        rgb,r = fixture()
        rgb[400,400,:3] = 255
        r["edits"]["face"] = {"moves":[{"start":[.5,.5],"end":[.51,.5],"radius":.10}]}
        out = process(rgb.copy(),r)[0]
        self.assertEqual(out[400,408,0],255)
        with patch.object(core,"TILE",100):
            np.testing.assert_array_equal(process(rgb.copy(),r)[0],out)
        lock = [[[.45,.45],[.55,.45],[.55,.55],[.45,.55]]]
        r["edits"]["face"].update(protect=lock,color={"ev":.5})
        out = process(rgb.copy(),r)[0]
        np.testing.assert_array_equal(out[370:430,370:430],rgb[370:430,370:430])
        r["edits"]["face"].pop("protect")
        r["warp"]["protect"] = lock
        r["edits"]["face"]["moves"] = []
        out = process(rgb.copy(),r)[0]
        np.testing.assert_array_equal(out[370:430,370:430],rgb[370:430,370:430])
