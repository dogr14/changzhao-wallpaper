"""Meta SAM 2.1 Hiera Tiny static-image prompt segmentation."""
from pathlib import Path
import hashlib
import base64
import numpy as np
import onnx
from PIL import Image
from segment_gpu import run_gpu, check, cv2
from inference_cache import cached, pixel_key

ROOT = Path(__file__).resolve().parents[1]/"models"
ENC = "vision_encoder.onnx"
DEC = "prompt_encoder_mask_decoder.onnx"
HASHES = {
    ENC:"4f30aacd3aaefbca81a0b7fe4c1fc96345570ea0a6f80ced599493d1b3be2e8c",
    ENC+"_data":"e83df9866a5afe68ea7f0f721f18f65137fc3acbf0da1c74e946d363e09c69cc",
    DEC:"874414704c5d686db7d206a35f6e15d26563d50c8c4468fccc6739bd7e491dcf",
    DEC+"_data":"e9874d900dd4134ed60eab1e97910327c2419e0b2954485d8fd6e7f1a1470f47",
}


def gpu_decoder(use_box):
    model = onnx.load(ROOT/DEC)
    graph = model.graph
    # This exact export scatters complete x/y columns or complete corner
    # embedding rows. Select the updated stripe by broadcasting a boolean mask.
    rows = {"/ScatterND":0,"/ScatterND_1":0,"/ScatterND_2":1,"/ScatterND_3":1}
    columns = {prefix+suffix:i for prefix in ("/shared_embedding","/shared_embedding_1")
               for i,suffix in enumerate(("/ScatterND","/ScatterND_1"))}
    for node in graph.node:
        if node.op_type=="ScatterND":
            if node.name in columns:
                flag = (np.arange(2)==columns[node.name]).reshape(1,1,1,2)
            else:
                flag = (np.arange(2)==rows[node.name]).reshape(1,1,2,1)
            key = node.name+"_stripe"
            graph.initializer.append(onnx.numpy_helper.from_array(flag,key))
            node.CopyFrom(onnx.helper.make_node("Where",[key,node.input[2],node.input[0]],
                                              list(node.output),name=node.name))
        elif node.name=="/Concat_15" and not use_box:
            # Drop the two box tokens for point-only prompts.
            node.CopyFrom(onnx.helper.make_node("Identity",[node.input[1]],list(node.output)))
    return model.SerializeToString()


def prompt_inputs(opt):
    points = (opt.point or []) + (opt.negative or [])
    kinds = [1]*len(opt.point or []) + [0]*len(opt.negative or [])
    check(opt.box or opt.point, "sam: provide --box or --point")
    if opt.box:
        x,y,right,bottom = opt.box
        check(0<=x<right<=1 and 0<=y<bottom<=1,"sam: invalid box")
    check(all(0<=v<=1 for point in points for v in point),"sam: points must be in [0,1]")
    if not points:
        points,kinds = [[0,0]],[-10]
    return {
        "input_points":np.array([[points]],np.float32)*1024,
        "input_labels":np.array([[kinds]],np.int64),
        "input_boxes":np.array([[opt.box or [0,0,1,1]]],np.float32)*1024,
    }


def encode(rgb,gpu):
    for file,expected in HASHES.items():
        with (ROOT/file).open("rb") as handle:
            check(hashlib.file_digest(handle,"sha256").hexdigest()==expected,"hash mismatch: "+file)
    image = cv2.resize(rgb,(1024,1024),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
    image -= np.array([.485,.456,.406],np.float32)
    image /= np.array([.229,.224,.225],np.float32)
    encoded,encoder = run_gpu(str(ROOT/ENC),{"pixel_values":image.transpose(2,0,1)[None]},
                              gpu,{"batch_size":1})
    return (*encoded,encoder)


def predict_mask(opt,rgb,cache=None):
    inputs = prompt_inputs(opt)
    region = [rgb.shape,pixel_key(rgb)] if cache is not None else None
    key = [region,opt.box,opt.point,opt.negative]
    def infer():
        *encoded,encoder = cached(cache,"embedding",region,lambda:encode(rgb,opt.gpu))
        return decode(opt,inputs,encoded,encoder)
    scores,logits,report = cached(cache,"sam",key,infer)
    index = opt.candidate if opt.candidate is not None else int(scores[0,0].argmax())
    return logits[0,0,index],dict(report,box=opt.box,positive=opt.point,negative=opt.negative,
                                  candidate=index,iou_scores=scores[0,0].tolist())


def decode(opt,inputs,encoded,encoder):
    for i,feature in enumerate(encoded):
        inputs[f"image_embeddings.{i}"] = feature
    dims = dict(batch_size=1,num_boxes_per_image=1,num_points_per_image=inputs["input_labels"].size)
    (scores,logits,_),decoder = run_gpu(gpu_decoder(bool(opt.box)),inputs,opt.gpu,dims)
    check(np.isfinite(scores).all() and np.isfinite(logits).all(),"sam: non-finite prediction")
    return scores,logits,dict(model="SAM 2.1 Hiera Tiny",encoder=encoder,decoder=decoder)


def sam(opt,pixels,rgb,recipe):
    mask,report = predict_mask(opt,rgb)
    selected = mask>0
    expanded = cv2.resize(mask,rgb.shape[1::-1])>0
    if pixels.shape[2]==4:
        selected &= cv2.resize(pixels[:,:,3],(256,256),interpolation=cv2.INTER_AREA)>0
        expanded &= pixels[:,:,3]>0
    recipe["skin"]["semantic_mask"] = base64.b64encode(np.packbits(selected)).decode("ascii")
    overlay = rgb.copy()
    overlay[expanded] = overlay[expanded]*.5 + np.array([24,222,145])*.5
    opt.out.mkdir(parents=True,exist_ok=False)
    Image.fromarray(selected.astype(np.uint8)*255).save(opt.out/"mask.png")
    Image.fromarray(overlay).save(opt.out/"overlay.jpg",quality=95)
    report["selected_pixels"] = int(selected.sum())
    return report
