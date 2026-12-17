# 个人剪辑工作台

Windows 本地视频剪辑、语音合成与字幕对齐工程。保留工作目录 AI-Video-Studio，方便继续使用剪映草稿中的绝对路径。Git 只保存代码、配置、说明和示例分镜。模型、第三方工具、独立环境、素材和成片留在工作站，单独克隆代码不会包含这些资源。

## 中文预设音色

在工作站根目录执行。CustomVoice 使用 Qwen3-TTS 12Hz 1.7B Q8_0，通过 audio.cpp 的 Vulkan 后端串行合成。

```powershell
python scripts/voice.py "今天，本来只想试试走路。" --project customvoice_demo --speaker Dylan --emotion "像和朋友聊天，带一点笑意"
python scripts/audition_customvoice.py
```

合辑位于 projects/customvoice_demo/preview/CustomVoice.wav。依次为 Dylan、Eric、Uncle_Fu、Vivian、Serena。合辑只做响度匹配和句间留白。独立原音保存在 generated/voice/customvoice，识别结果见 reports/speakers.json。

项目配置 project.yaml 可以加入下列内容。已有 speech 字段时合并配置，移除 design。

```yaml
speech:
  engine: qwen
  speaker: Dylan
  emotion: 前半句随意，后半句惊讶，带点笑意。
  rate: 1.0
```

指定 speaker 时使用原生情绪指令，无需参考录音。命令行另支持 Ryan、Aiden、Ono_Anna、Sohee。分镜中的 emotion 和 rate 可逐句覆盖。未指定 speaker 的项目沿用原配置。更多选择见 [语音说明](docs/speech.md)。

## 制作视频

```powershell
python main.py init --project my_video
python main.py all --project my_video
```

在两步之间准备项目下 input/videos、brief.md、project.yaml 和 planning/storyboard.json，分镜可参考 projects/demo_project。使用本机视觉模型时可用 all --ai 自动生成和复审分镜，执行前建议另存人工编辑过的分镜。预览与成片分别在项目 preview 和 output/videos。自托管 Breeze 仅限研究和非商业使用。

## 本地依赖

主环境使用 Python、.deps、FFmpeg、ffprobe。CustomVoice 依赖 tools/audio/audiocpp_cli.exe 及 [权重清单](manifests/customvoice.json) 中的文件。对比试听另需 models/asr 下的 Qwen3-ASR 模型。视频合成需要 NVENC 和已配置的字体。第三方项目与各模型保留各自许可。

[官方音色文档](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice) · [GGUF 上游](https://huggingface.co/audio-cpp/audio.cpp-gguf)
