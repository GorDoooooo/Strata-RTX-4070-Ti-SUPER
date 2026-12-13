# Strata · RTX 4070 Ti SUPER

**简体中文 · [English](README.md)**

Windows x64 · 16 GB 显存 · CUDA SM 8.9 · Qwen4-35B-A3B · 256K 上下文

面向 **单张 NVIDIA GeForce RTX 4070 Ti SUPER** 的 [Strata](https://github.com/Niko1221/Strata) 非官方优化版，适合本地编程 Agent。使用 SM89 原生编译、按访问频率排序的专家缓存、DFlash2 投机解码和 CPU 视觉编码器。服务仅监听本机。

### 主要配置

| 组件 | 设置 |
|---|---|
| 推理引擎 | 从 [Strata v0.2.29](https://github.com/Niko1221/Strata/tree/3f72fa282604d2405e00a73c928c5076bc0c0df0) 编译，CUDA `89-real`，启用本机 CPU 指令优化 |
| 模型 | Unsloth UD-IQ4_XS，40 层主干，独立 PLE 分片 |
| 专家缓存 | 6,040 / 10,240 槽，约占 9.58 GiB 显存，15 个 CPU 工作线程 |
| 上下文 | 262,144 tokens，INT8 KV，20,480 tokens 常驻显存，3,072 MiB 对话缓存 |
| 投机解码 | RadixArk DFlash2，权重和选择器均为 Q4，原生输出头，`--spec 6 --draft-conf 0.35` |
| 识图 | BF16 投影文件，CPU 8 线程，图片预算 300 tokens |

[build.py](build.py) 校验上游提交并应用[行内反引号解析修复](https://github.com/Niko1221/Strata/pull/8371)。[prepare.py](prepare.py) 从 [expert-order.txt](expert-order.txt) 重建专家优先级，每个数字代表 `层号 × 256 + 专家编号`。CUDA 内核和推理算法来自上游。本版未合入实验性 LSA 移植。

## 编译与运行

建议在 `C:\src` 等简短英文路径下打开 **VS 2022 的 x64 Native Tools 命令提示符**。准备 Git、Python 3.12、CMake、Ninja、MSVC C++ 工具、CUDA Toolkit（实测 13.3）和兼容的 NVIDIA 驱动。参考机器有 32 GB 内存和 NVMe 固态硬盘。建议为模型、转换文件和编译产物预留超过 60 GB 空间。

```bat
git clone https://github.com/GorDoooooo/Strata-RTX-4070-Ti-SUPER.git
cd Strata-RTX-4070-Ti-SUPER
python -m venv .venv
call .venv\Scripts\activate.bat
python build.py
python -m pip install -r Strata\terminal\requirements.txt
```

内存紧张可改用 `python build.py --jobs 4`。脚本会把上游源码下载到本地 `Strata/` 目录，后续运行也需要这个目录。

单独安装 Hugging Face CLI（`hf`），或手动将 [Unsloth GGUF 和视觉文件](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) 与 [RadixArk DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) 下载到下列对应位置。各模型遵循各自的许可条款。

```bat
hf download unsloth/Qwen4-35B-A3B-GGUF --include "UD-IQ4_XS/*.gguf" "mmproj-BF16.gguf" --local-dir models/Qwen4-35B-A3B-GGUF
hf download RadixArk/Qwen4-35B-A3B-Dflash2 model.safetensors config.json --local-dir models/Qwen4-35B-A3B-Dflash2
python prepare.py
Start-Qwen4.cmd
```

准备脚本会核对五个输入文件的 SHA-256，转换目录非空时会停止，避免覆盖已有模型。请保留两个原始分片。以后只需激活虚拟环境并运行 `Start-Qwen4.cmd` 即可离线启动。按 Ctrl+C 停止。

## 接入 Agent

API 地址填 `http://127.0.0.1:8095/v1`，模型名填 `Qwen4-35B-A3B`。可在另一个激活了虚拟环境的终端里运行以下 Python 代码。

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

## 本机实测

Windows 11 · Core Ultra 7 270K Plus · DDR5-6000 32 GB · RTX 4070 Ti SUPER 16 GB。参考测试时间为 2026 年 12 月 8 日。首 token 延迟包含思考内容。

| 输入 tokens | 预填充 tok/s | 解码 tok/s | 首 token 延迟 |
|---|---:|---:|---:|
| 短聊天 | — | 214.5 | 0.28 s |
| 4K | 5,040 | 181.9 | 0.83 s |
| 16K | 6,871 | 179.8 | 2.42 s |
| 123,141 | 6,231 | 178.6 | 19.80 s |
| 215,496 Agent | 6,259 | 176.4 | 34.58 s |

短聊天到 16K 为 Strata standard-v1 三轮中位数。长输入为单独的合成冷启动测试，123K 取三轮中位数，215K 为单次工具调用。基础检查通过 11/12。跑分时跳过模型哈希，仅供本机比较。复测时每次指定新的输出目录。

```bat
python Strata\terminal\strata.py bench run --suite standard-v1 --url http://127.0.0.1:8095 --out logs/benchmark/run01 --skip-model-hash
```

**请留意显存余量。** 默认仅预留 512 MiB。另一次 6,040 槽复测中，16K 预填充降到了 2,297 tok/s。桌面程序占用较多显存时，可以仅将 [strata-qwen4.json](strata-qwen4.json) 中的 `--expert-cache` 改为 `5640`。同日对照测试中，16K 预填充达到 6,948 tok/s，解码为 168 tok/s。减少显存槽会增加系统内存占用，实际速度取决于负载和可用内存。

## 致谢与许可

采用 [MIT 许可](LICENSE)，保留 Niko1221 和 Strata 贡献者的版权声明。本独立版本公开构建脚本、补丁、调优数据和配置。仓库不含模型权重、推理二进制文件、对话或原始路由轨迹。
