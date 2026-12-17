from pathlib import Path
import sys
import shutil
import numpy as np
import torch
from train import load, encode, read


def gguf_model(model, path):
    import gguf

    w = gguf.GGUFWriter(path, "llama")
    v, d = model.emb.weight.shape
    w.add_name("LvW-NextCmd")
    w.add_context_length(64)
    w.add_embedding_length(d)
    w.add_block_count(len(model.blocks))
    w.add_head_count(d // 64)
    w.add_head_count_kv(model.blocks[0].k)
    w.add_feed_forward_length(model.blocks[0].down.in_features)
    w.add_layer_norm_rms_eps(1e-5)
    w.add_rope_freq_base(float(model.theta))
    w.add_rope_dimension_count(64)
    w.add_file_type(7)
    w.add_tokenizer_model("llama")
    w.add_token_list(
        ["<unk>", "<s>", "</s>"] + [f"<0x{i:02X}>" for i in range(256)] + [f"cmd{i}" for i in range(259, v)]
    )
    w.add_token_scores([0.0] * v)
    w.add_token_types([2, 3, 3] + [6] * 256 + [1] * (v - 259))
    w.add_bos_token_id(1)
    w.add_eos_token_id(2)

    def add(key, t, rope=False):
        a = t.detach().numpy()
        if rope:
            a = a.reshape(-1, 2, 32, d).transpose(0, 2, 1, 3).reshape(-1, d)
        if a.ndim == 2:
            q = gguf.GGMLQuantizationType.Q8_0
            w.add_tensor(key + ".weight", gguf.quants.quantize(a, q), raw_dtype=q)
        else:
            w.add_tensor(key + ".weight", a)

    add("token_embd", model.emb.weight)
    add("output_norm", model.norm.weight)
    for i, b in enumerate(model.blocks):
        p = f"blk.{i}."
        q, k, v = b.qkv.weight.split((d, b.k * 64, b.k * 64))
        gate, up = b.gate_up.weight.chunk(2)
        for key, t in [
            ("attn_norm", b.n1.weight),
            ("attn_q", q),
            ("attn_k", k),
            ("attn_v", v),
            ("attn_output", b.o.weight),
            ("ffn_norm", b.n2.weight),
            ("ffn_gate", gate),
            ("ffn_up", up),
            ("ffn_down", b.down.weight),
        ]:
            add(p + key, t, key in ("attn_q", "attn_k"))
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()


class Norm(torch.nn.RMSNorm):
    def forward(self, x):
        return x * torch.rsqrt((x * x).mean(-1, keepdim=True) + self.eps) * self.weight


@torch.no_grad()
def export(name):
    import mlx.core as mx
    import onnxruntime as rt
    from onnxruntime.quantization import quantize_dynamic, QuantType
    from mlx_infer import forward

    assert name == "tiny"
    torch.set_num_threads(4)
    out = Path("out")
    out.mkdir(exist_ok=True)
    m = load(name)
    gguf_model(m, out / "nextcmd.gguf")
    print("GGUF written")
    shutil.copy("commands.txt", out)
    shutil.copy("mlx_infer.py", out)
    shutil.copy(f"runs/{name}/model.safetensors", out)
    ids = np.array(
        [
            encode(r, p)
            for r in read("data/test.jsonl")[:50]
            for p in ("", r["target"][: len(r["target"]) // 2])
        ],
        dtype=np.int32,
    )
    expected = m(torch.from_numpy(ids)).argmax(1).numpy()
    np.savetxt("runs/parity.txt", np.column_stack((expected, ids)), fmt="%d")
    weights = {k: mx.array(t.numpy()).astype(mx.float16) for k, t in m.state_dict().items()}
    mx.save_safetensors("out/mlx.safetensors", weights)
    scores = forward(mx.load("out/mlx.safetensors"), mx.array(ids), m.size)
    print("mlx", sum(expected == np.array(scores.argmax(-1))), "/", len(ids))
    for module in m.modules():
        if isinstance(module, torch.nn.RMSNorm):
            module.__class__ = Norm
    x = torch.from_numpy(ids[:1])
    for precision in ["int8", "fp16"]:
        file = f"out/nextcmd-{precision}.onnx"
        if precision == "fp16":
            m.half()
        tmp = "runs/fp32.onnx" if precision == "int8" else file
        torch.onnx.export(
            m,
            (x,),
            tmp,
            input_names=["ids"],
            output_names=["scores"],
            opset_version=18,
            dynamo=False,
            external_data=False,
        )
        if precision == "int8":
            quantize_dynamic(tmp, file, weight_type=QuantType.QInt8, op_types_to_quantize=["MatMul"])
        opt = rt.SessionOptions()
        opt.intra_op_num_threads = 2
        session = rt.InferenceSession(file, opt, providers=["CPUExecutionProvider"])
        actual = [session.run(None, {"ids": row[None, :]})[0].argmax() for row in ids]
        print(precision, sum(expected == actual), "/", len(ids))


if __name__ == "__main__":
    export(sys.argv[1])
