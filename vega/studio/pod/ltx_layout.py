# Runs ON the RunPod pod / GPU box. LTX-2.5 + Layout-To-Render IC-LoRA: each shot follows its blockout clip
# (camera path, character motion, placement) and takes its look from the keyframe + prompt. Model loaded once.
# Inputs in /workspace/job: feed.json + draft/feed/* (from `python3 -m studio.draftfeed`). Output: /workspace/out/NN.mp4
# python3 ltx_layout.py [--h 1024 --w 576] [shot ids...]
import gc, json, os, sys, time, traceback
import torch
torch.set_grad_enabled(False)
from ltx_core.loader import LTXV_LORA_COMFY_RENAMING_MAP, LoraPathStrengthAndSDOps
from ltx_pipelines.ic_lora import ICLoraPipeline, resolve_ic_lora_stages
from ltx_pipelines.utils.model_paths import ModelPaths
from ltx_pipelines.utils.types import ImageConditioningInput, OffloadMode
from ltx_pipelines.utils.media_io.encode import encode_media_segments

M, J, O = "/workspace/models/ltx-2.5", "/workspace/job", "/workspace/out"
LORA = f"{M}/loras/ltx-2.5-22b-ic-lora-layout-to-render-1.0.safetensors"
args = sys.argv[1:]
H = int(args[args.index("--h") + 1]) if "--h" in args else 1024   # both divisible by 64; vertical short draft
W = int(args[args.index("--w") + 1]) if "--w" in args else 576
only = {a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--h", "--w"))}
os.makedirs(O, exist_ok=True)
feed = json.load(open(f"{J}/draft/feed/feed.json"))
paths = ModelPaths.from_split(
    transformer_path=f"{M}/diffusion_models/ltx-2.5-22b-distilled-transformer-bf16.safetensors",
    text_encoder_path=f"{M}/text_encoders/gemma4-12b-with-proj-ltx-2.5-bf16.safetensors",
    video_vae_path=f"{M}/vae/ltx-2.5-video-vae-bf16.safetensors",
    audio_vae_path=f"{M}/vae/ltx-2.5-audio-vae-bf16.safetensors",
    duration_head_path=f"{M}/model_patches/ltx-2.5-duration-head-bf16.safetensors",
)
t0 = time.time()
pipe = ICLoraPipeline(
    model_paths=paths,
    spatial_upsampler_path=f"{M}/latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors",
    loras=(LoraPathStrengthAndSDOps(LORA, 1.0, LTXV_LORA_COMFY_RENAMING_MAP),),
    offload_mode=OffloadMode.CPU,
    stages=resolve_ic_lora_stages(height=H, width=W, stage_2_ic_lora=True),
)
print(f"pipeline loaded in {time.time()-t0:.0f}s", flush=True)
failed = []
for s in feed["shots"]:
    if only and s["id"] not in only:
        continue
    t = time.time()
    try:
        imgs = [ImageConditioningInput.at(f"{J}/{s['keyframe']}", 0, 1.0)] if s.get("keyframe") else []
        chunks, _, _ = pipe.stream_chunks(
            prompt=s["prompt"], seed=s["seed"], height=H, width=W, num_frames=s["frames"],
            frame_rate=float(feed["fps"]), images=imgs, video_conditioning=[(f"{J}/{s['layout']}", 1.0)],
            vae_dtype=torch.bfloat16,
        )
        encode_media_segments(chunks, fps=float(feed["fps"]), output_path=f"{O}/{s['id']}.mp4", video_chunks_number=None,
                              color_space=None, video_marker=None, audio_marker=None)
        print(f"shot {s['id']} ok {s['frames']}f in {time.time()-t:.0f}s", flush=True)
    except Exception:
        failed.append(s["id"])
        print(f"shot {s['id']} FAILED\n{traceback.format_exc()[-1500:]}", flush=True)
    gc.collect(); torch.cuda.empty_cache()
print("FAILED:", failed, flush=True)
print("BATCH_DONE", flush=True)
