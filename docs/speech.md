# 双引擎配音

在 F:\video-object\AI-Video-Studio 下运行。主程序沿用 D:\anaconda\python.exe，GGUF 推理由 Windows Vulkan 独立进程执行。environments/breeze 用于本地转换，无需启动常驻服务。

## 使用范围

未设置 usage 或商业项目默认 Qwen。仅在项目根配置 project.yaml 明确指定 noncommercial 或 research 才允许 Breeze。不得把 Breeze 自托管输出用于商业发布、广告或变现。禁止未经授权使用真人声音。切换用途时用 Qwen 和可商用参考音频重新生成。系统按路径、时间轴和伴随标记拦截已知受限素材，无法识别移除标记后另行复制的音频。Qwen 选择本身不能保证参考素材的商业授权。

[模型许可证](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE) · [原项目](https://github.com/breezeblue-ai/breeze-tts) · [推理框架](https://github.com/HoppouAI/Breeze-TTS-2.cpp)

## 一次试听

```powershell
python scripts/voice.py "今天先把角色跑起来。" --project voice_lab --engine auto
python scripts/voice.py "今天先把角色跑起来。" --project voice_lab --engine breeze --emotion "先迟疑，再轻笑" --rate 1.05
python scripts/voice.py "今天先把角色跑起来。" --project voice_lab --engine qwen --design "年轻男声，普通话，轻松自然" --reference "这是我的第一期游戏开发日志。"
python scripts/voice.py "今天先把角色跑起来。" --project voice_lab --engine breeze --preset resources/voice_presets/young.wav --reference "我刚装好游戏引擎，就被一群小兵围住了。"
```

design 从描述生成锚点音频，reference 为锚点台词。preset 为工作站根目录相对路径或绝对 WAV 路径，reference 必须与录音一致。每次运行会打印输出文件路径。固定 seed、参考音与台词有助于音色稳定，无法保证完全相同。

## 项目配置

```yaml
usage: noncommercial
speech:
  engine: auto
  seed: 42
  rate: 1.0
  emotion: 自然
```

可选 engine 为 qwen、breeze、auto。原 melo 兼容分支保留。auto 在非商业项目串行试听前两个有台词的镜头，用识别相似度、削波与异常语速评分，整片使用胜出引擎，平分选 Qwen。结果写入 reports/audition.json。算法不衡量自然度、情绪感染力或音色相似度。试听后可用 speech.preferred 指定 qwen 或 breeze。商业 auto 直接选 Qwen。

分镜 planning/storyboard.json 每条生成独立音频。text 是字幕，spoken 可替换读法，rate 为 0.5 到 2 倍语速，emotion 为本句语气。Breeze 支持自然语言指导。Qwen VoiceDesign 通过 design 和 design_emotion 设定音色，Base 克隆以音高和节奏模拟自然、开心、兴奋、平静、低落、严肃六档。auto 使用这六档共同词汇。speed 在分镜中控制视频速度。声音合成使用文件锁串行，关闭进程后才启动下个模型。长文案请按句分镜。

```powershell
python main.py all --project voice_lab
python main.py all --project breeze_nc
```

第一条运行双引擎自动选择，第二条固定 Breeze。新建项目请准备自己的 brief.md、project.yaml、input/videos 及 planning/storyboard.json。局部修改用 plan 重建时间轴，再用 preview 和 final 渲染。缓存随音色参考、文本、随机种子、语气及语速变化。语音文件位于 generated/voice，非商业 Breeze 输出位于 breeze-nc。示例素材与原录屏为硬链接，不要原位改写。

## 来源与校验

[国内权重](https://modelscope.cn/models/BreezeBlue/Breeze-TTS-2) 仅取转换所需配置、分片、词表、音频分词器和许可。按框架默认 Q8_0 转换，未传 --depth。所得文件与 [标准 GGUF](https://huggingface.co/HoppouAI/Breeze-TTS-2.cpp/blob/main/breeze-tts-2-q8_0.gguf) 的 SHA-256 一致。来源、环境与哈希见 manifests/breeze.json。模型材料条款见 models/speech/breeze/LICENSE 与 NOTICE。

Derived from Breeze TTS 2 by BreezeBlue and licensed for research and non-commercial use only.
