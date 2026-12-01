"""Generate both clips with the same Wan2.2 Fun Control model, noise and starting image."""

import argparse
import json
import time
from pathlib import Path

import torch
from diffusers import FlowMatchEulerDiscreteScheduler
from omegaconf import OmegaConf
from transformers import AutoTokenizer
from videox_fun.models import AutoencoderKLWan3_8, Wan2_2Transformer3DModel, WanT5EncoderModel
from videox_fun.pipeline import Wan2_2FunControlPipeline
from videox_fun.utils.utils import filter_kwargs, get_image_to_video_latent, get_video_to_video_latent, save_videos_grid

PROMPT = ("First-person head camera footage looking down at a seated child's own hands and legs "
          "on a beige woven floor mat in soft daylight. One small red painted wooden block. "
          "The right hand reaches across the mat and then withdraws. Natural finger motion, "
          "dark blue cotton pants, stable camera, ordinary realistic home video.")
NEGATIVE = "extra toys, duplicated hands, extra fingers, illustration, scene cut, camera zoom, text"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("videox", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--condition", choices=("depth","edges"), default="depth")
    p.add_argument("--steps", type=int, default=30)
    p.add_argument("--seed", type=int, default=43)
    args = p.parse_args()
    config = OmegaConf.to_container(OmegaConf.load(args.videox / "config/wan2.2/wan_civitai_5b.yaml"))
    dtype = torch.bfloat16
    transformer = Wan2_2Transformer3DModel.from_pretrained(
        str(args.model), transformer_additional_kwargs=config["transformer_additional_kwargs"],
        low_cpu_mem_usage=True, torch_dtype=dtype)
    vae = AutoencoderKLWan3_8.from_pretrained(
        str(args.model / config["vae_kwargs"]["vae_subpath"]), additional_kwargs=config["vae_kwargs"]).to(dtype)
    txt = config["text_encoder_kwargs"]
    encoder = WanT5EncoderModel.from_pretrained(
        str(args.model / txt["text_encoder_subpath"]), additional_kwargs=txt,
        low_cpu_mem_usage=True, torch_dtype=dtype).eval()
    tokenizer = AutoTokenizer.from_pretrained(str(args.model / txt["tokenizer_subpath"]))
    scheduler = FlowMatchEulerDiscreteScheduler(
        **filter_kwargs(FlowMatchEulerDiscreteScheduler, config["scheduler_kwargs"]))
    pipe = Wan2_2FunControlPipeline(transformer=transformer, transformer_2=None, vae=vae,
                                    tokenizer=tokenizer, text_encoder=encoder, scheduler=scheduler)
    pipe.enable_model_cpu_offload(device="cuda")
    folder = args.folder
    destination = folder if args.condition == "depth" else folder / args.condition
    destination.mkdir(exist_ok=True)
    frames, fps, size = 105, 20, (384, 512)
    ref, mask, _ = get_image_to_video_latent(str(folder / "reference.png"), None,
                                             video_length=frames, sample_size=size)
    details = dict(model="alibaba-pai/Wan2.2-Fun-5B-Control", revision="03b7b533ee2580530b0a6d598cab6191e96c09f9",
                   videox_revision="6183d41df8fbeb44f24b6c617efb8ef0ab690052", prompt=PROMPT,
                   negative_prompt=NEGATIVE, seed=args.seed, steps=args.steps, cfg=6,
                   condition=args.condition, fps=fps, frames=frames, size_hw=size, gpu=torch.cuda.get_device_name(), runs={})
    for name in ("touch", "miss"):
        control, _, _, _ = get_video_to_video_latent(str(destination / f"{name}_{args.condition}.mp4"),
                                                      video_length=frames, sample_size=size, fps=fps)
        assert control.shape[2] == frames
        start = time.monotonic()
        torch.cuda.reset_peak_memory_stats()
        with torch.inference_mode():
            result = pipe(PROMPT, negative_prompt=NEGATIVE, num_frames=frames, height=size[0],
                          width=size[1], guidance_scale=6., num_inference_steps=args.steps,
                          generator=torch.Generator(device="cuda").manual_seed(args.seed),
                          video=ref, mask_video=mask, ref_image=ref[:, :, :1], control_video=control).videos
        save_videos_grid(result, str(destination / f"{name}_wan.mp4"), fps=fps)
        details["runs"][name] = dict(seconds=time.monotonic()-start,
                                     peak_allocated_gib=torch.cuda.max_memory_allocated()/2**30)
        (destination / "generation.json").write_text(json.dumps(details, indent=2))
        print(name, details["runs"][name], flush=True)


if __name__ == "__main__":
    main()
