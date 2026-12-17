"""GPU-only human parsing on Windows via DirectML."""
import ctypes as ct
import hashlib
import json
from pathlib import Path
import tempfile
import uuid

from retouch_core import check, cv2, np

MODEL = Path(__file__).resolve().parents[1]/"models"/"selfie.onnx"
SHA = "35ec1ecd9ee7f85073c99c00020b7f6751b69506eeacf683bc8665f6117f85b0"
LABELS = ("background","hair","body_skin","face_skin","clothes","accessories")


def adapters():
    # DirectML device_id follows IDXGIFactory::EnumAdapters order.
    ptr = ct.c_void_p
    factory = ptr()
    iid = uuid.UUID("7b7166ec-21c7-44ae-b21a-c9ae321ae369").bytes_le
    ct.OleDLL("dxgi").CreateDXGIFactory(iid, ct.byref(factory))

    def invoke(obj, slot, types, *values):
        table = ct.cast(obj, ct.POINTER(ct.POINTER(ptr)))[0]
        method = ct.WINFUNCTYPE(ct.c_long, ptr, *types)(table[slot])
        return method(obj, *values)

    names = []
    try:
        while True:
            adapter = ptr()
            status = invoke(factory, 7, (ct.c_uint,ptr), len(names), ct.byref(adapter))
            if status & 0xffffffff == 0x887A0002:
                break
            check(status == 0, "DXGI adapter enumeration failed")
            try:
                desc = ct.create_unicode_buffer(256)
                check(invoke(adapter, 8, (ptr,), desc) == 0, "DXGI description failed")
                names.append(desc.value)
            finally:
                invoke(adapter, 2, ())
    finally:
        invoke(factory, 2, ())
    return names


def predict(pixels, gpu_name):
    import onnx

    data = MODEL.read_bytes()
    check(hashlib.sha256(data).hexdigest()==SHA, "Unexpected model SHA-256")
    model = onnx.load_from_string(data)
    # Include class selection in the graph so only the class map is downloaded.
    graph = model.graph
    graph.node.append(onnx.helper.make_node("ArgMax",[graph.output[0].name],
                                           ["labels"],axis=3,keepdims=0))
    graph.output[0].CopyFrom(onnx.helper.make_tensor_value_info(
        "labels",onnx.TensorProto.INT64,[1,256,256]))
    batch = cv2.resize(pixels,(256,256),interpolation=cv2.INTER_AREA)
    feed = {graph.input[0].name: batch[None].astype(np.float32)/255}
    outputs,report = run_gpu(model.SerializeToString(),feed,gpu_name,{})
    report["model_sha256"] = SHA
    return outputs[0][0].astype(np.uint8),report


def run_gpu(model_data, inputs, gpu_name, dimensions):
    import onnxruntime as ort

    provider = "DmlExecutionProvider"
    check(provider in ort.get_available_providers(), "DirectML unavailable")
    devices = adapters()
    matches = [i for i,name in enumerate(devices)
               if gpu_name and gpu_name.lower() in name.lower() and "Microsoft Basic" not in name]
    check(len(matches)==1, f"Select one hardware GPU with --gpu. Found {devices}")
    device = matches[0]
    options = ort.SessionOptions()
    options.enable_mem_pattern = False
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    options.add_session_config_entry("session.disable_cpu_ep_fallback","1")
    options.enable_profiling = True
    options.intra_op_num_threads = 1
    for name,size in dimensions.items():
        options.add_free_dimension_override_by_name(name,size)
    with tempfile.TemporaryDirectory() as folder:
        options.profile_file_prefix = str(Path(folder)/"trace")
        session = ort.InferenceSession(model_data,options,
                                      providers=[(provider,{"device_id":device})])
        session.disable_fallback()
        check(session.get_providers()[0]==provider, "GPU session initialization failed")
        outputs = session.run(None,inputs)
        events = json.loads(Path(session.end_profiling()).read_text(encoding="utf-8"))
        nodes = [e["args"]["provider"] for e in events
                 if e["cat"]=="Node" and e["args"].get("provider")]
        check(set(nodes)=={provider}, f"GPU verification failed: {set(nodes)}")
    return outputs,dict(adapter=devices[device],device_id=device,provider=provider,
                       runtime=ort.__version__,gpu_events=len(nodes))


def segment(pixels, rgb, gpu_name, target, recipe, out):
    import base64
    from PIL import Image


    labels,report = predict(rgb,gpu_name)
    if pixels.shape[2]==4:
        alpha = cv2.resize(pixels[:,:,3],(256,256),interpolation=cv2.INTER_AREA)
        labels[alpha==0] = 0
    classes = {"face":[3],"body":[2],"both":[2,3]}[target]
    selected = np.isin(labels,classes)
    recipe["skin"]["semantic_mask"] = base64.b64encode(np.packbits(selected)).decode("ascii")
    palette = np.array([[0,0,0],[133,78,217],[255,163,54],[75,214,137],
                        [48,149,248],[240,78,132]],dtype=np.uint8)
    full = cv2.resize(labels,(rgb.shape[1],rgb.shape[0]),interpolation=cv2.INTER_NEAREST)
    overlay = cv2.addWeighted(rgb,.5,palette[full],.5,0)
    out.mkdir(parents=True,exist_ok=False)
    Image.fromarray(labels).save(out/"labels.png")
    Image.fromarray(overlay).save(out/"overlay.jpg",quality=95)
    Image.fromarray(selected.astype(np.uint8)*255).save(out/"skin.png")
    report["target"] = target
    report["selected_pixels"] = int(selected.sum())
    report["class_pixels"] = dict(zip(LABELS,np.bincount(labels.ravel(),minlength=6).tolist()))
    return report

