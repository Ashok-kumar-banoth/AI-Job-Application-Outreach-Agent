"""Local MiniLM ONNX inference, attention-mask mean pooling and unit normalization."""
from pathlib import Path
import hashlib
import numpy as np

REVISION="1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
EXPECTED_SHA256={"model.onnx":"6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452","tokenizer.json":"be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"}
def encoder(model_dir:Path):
    if hashes(model_dir)!=EXPECTED_SHA256: raise ValueError("MiniLM model provenance mismatch")
    import onnxruntime as ort
    from tokenizers import Tokenizer
    options=ort.SessionOptions();options.intra_op_num_threads=1;options.inter_op_num_threads=1
    session=ort.InferenceSession(str(model_dir/"model.onnx"),sess_options=options,providers=["CPUExecutionProvider"])
    tokenizer=Tokenizer.from_file(str(model_dir/"tokenizer.json"))
    tokenizer.enable_truncation(max_length=256)
    tokenizer.enable_padding()
    def encode(texts):
        enc=tokenizer.encode_batch(texts)
        ids=np.array([e.ids for e in enc],dtype=np.int64); mask=np.array([e.attention_mask for e in enc],dtype=np.int64)
        inputs={"input_ids":ids,"attention_mask":mask,"token_type_ids":np.array([e.type_ids for e in enc],dtype=np.int64)}
        hidden=session.run(None,{i.name:inputs[i.name] for i in session.get_inputs()})[0]
        pooled=(hidden*mask[:,:,None]).sum(axis=1)/np.maximum(mask.sum(axis=1,keepdims=True),1)
        return pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-12)
    return encode

def hashes(model_dir):
    return {name:hashlib.sha256((model_dir/name).read_bytes()).hexdigest() for name in ("model.onnx","tokenizer.json")}
