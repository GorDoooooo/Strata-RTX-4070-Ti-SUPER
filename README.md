# Strata · RTX 4070 Ti SUPER

**[简体中文](README.zh-CN.md) · English**

Windows x64 · 16 GB VRAM · CUDA SM 8.9 · Qwen4-35B-A3B · 256K context

An unofficial [Strata](https://github.com/Niko1221/Strata) variant for running a local coding agent on **one NVIDIA GeForce RTX 4070 Ti SUPER**. It pairs an SM89 build with a ranked expert cache, DFlash2 speculative decoding and a CPU vision encoder. The server listens on localhost.

### What changes

| Component | Configuration |
|---|---|
| Engine | [Strata v0.2.29](https://github.com/Niko1221/Strata/tree/3f72fa282604d2405e00a73c928c5076bc0c0df0) built from source, CUDA `89-real`, native CPU experts |
| Model | Unsloth UD-IQ4_XS, 40-layer trunk, separate PLE shard |
| Expert residency | 6,040 of 10,240 slots, about 9.58 GiB VRAM, 15 host workers |
| Context | 262,144 tokens, INT8 KV, 20,480 resident tokens, 3,072 MiB conversation cache |
| Draft | RadixArk DFlash2, Q4 weights and selector, native head, `--spec 6 --draft-conf 0.35` |
| Vision | BF16 projector, CPU, 8 threads, 300 image tokens |

[build.py](build.py) checks the upstream commit and applies the [inline backtick parser fix](https://github.com/Niko1221/Strata/pull/8371). [prepare.py](prepare.py) reconstructs the cache ranking from [expert-order.txt](expert-order.txt). Each number represents `layer × 256 + expert` in priority order. The CUDA kernels and inference algorithms come from upstream. The experimental LSA port is excluded.

## Build and run

Use a short ASCII path such as `C:\src` and an **x64 Native Tools Command Prompt for VS 2022**. Install Git, Python 3.12, CMake, Ninja, MSVC C++ tools and the CUDA Toolkit (tested with 13.3). Use an NVIDIA driver compatible with your toolkit. The reference system has 32 GB RAM and NVMe storage. Allow over 60 GB free for weights, conversion and build artifacts.

```bat
git clone https://github.com/GorDoooooo/Strata-RTX-4070-Ti-SUPER.git
cd Strata-RTX-4070-Ti-SUPER
python -m venv .venv
call .venv\Scripts\activate.bat
python build.py
python -m pip install -r Strata\terminal\requirements.txt
```

Use `python build.py --jobs 4` on a memory-constrained machine. The build fetches upstream into the ignored `Strata/` directory. Leave that directory in place.

Install the Hugging Face CLI (`hf`) separately or manually download [Unsloth GGUF and vision](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) and [RadixArk DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) into the same paths. Model licenses apply separately.

```bat
hf download unsloth/Qwen4-35B-A3B-GGUF --include "UD-IQ4_XS/*.gguf" "mmproj-BF16.gguf" --local-dir models/Qwen4-35B-A3B-GGUF
hf download RadixArk/Qwen4-35B-A3B-Dflash2 model.safetensors config.json --local-dir models/Qwen4-35B-A3B-Dflash2
python prepare.py
Start-Qwen4.cmd
```

Preparation verifies five input files by SHA-256 and refuses to overwrite a nonempty converted directory. Keep both original shards. For later starts, activate the virtual environment and run `Start-Qwen4.cmd`. Stop with Ctrl+C. The launcher uses the offline flag.

## Connect your agent

Use `http://127.0.0.1:8095/v1` with model ID `Qwen4-35B-A3B`. Run this example in a second activated environment.

```python
import requests

reply = requests.post(
    "http://127.0.0.1:8095/v1/chat/completions",
    json={"model": "Qwen4-35B-A3B", "messages": [
        {"role": "user", "content": "Write a Python function to reverse a list."}
    ], "max_tokens": 2048},
    timeout=180,
)
reply.raise_for_status()
print(reply.json()["choices"][0]["message"]["content"])
```

## Measured performance

Windows 11 · Core Ultra 7 270K Plus · DDR5-6000 32 GB · RTX 4070 Ti SUPER 16 GB. Reference run on December 8, 2026. Times measure the first token, including reasoning.

| Input tokens | Prefill tok/s | Decode tok/s | First token |
|---|---:|---:|---:|
| Short | — | 214.5 | 0.28 s |
| 4K | 5,040 | 181.9 | 0.83 s |
| 16K | 6,871 | 179.8 | 2.42 s |
| 123,141 | 6,231 | 178.6 | 19.80 s |
| 215,496 Agent | 6,259 | 176.4 | 34.58 s |

Short through 16K are three-run medians from Strata standard-v1. The longer rows are separate cold synthetic tests, three runs and one tool-call run respectively. Standard checks passed 11/12. Model hashing was skipped in the benchmark, so these are local comparisons only. Use a fresh output directory for each run.

```bat
python Strata\terminal\strata.py bench run --suite standard-v1 --url http://127.0.0.1:8095 --out logs/benchmark/run01 --skip-model-hash
```

**VRAM matters.** The 512 MiB reserve is aggressive. A later 6,040-slot run reached only 2,297 tok/s at 16K prefill. If a busy desktop slows prefill, try changing only `--expert-cache` to `5640` in [strata-qwen4.json](strata-qwen4.json). A same-day test reached 6,948 tok/s prefill and 168 tok/s decode at 16K. Lowering the cache increases host RAM use. Results depend on workload and available memory.

## Credits and license

[MIT](LICENSE). Strata © 2026 Niko1221 and the Strata contributors. This independent distribution publishes build scripts, a patch, tuning data and configuration. No weights, inference binaries, conversations or raw routing traces are included.
