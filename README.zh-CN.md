# Make Desktop Pet

把一张或多张角色参考图交给 Codex，生成透明、可拖动、带待机与点击反应动画的 Windows 桌宠。默认输出是精简的 Rust/Win32 原生 EXE；接收者的电脑不需要 Python、Qt、OpenPets、WebView 或安装器。

![原创薄荷精灵待机演示](docs/assets/idle.gif)

上方示例是专门为本开源仓库制作的原创虚构角色，不包含任何真人照片或私人桌宠素材。

## 安装

推荐安装完整 Plugin：

```powershell
codex plugin marketplace add jj199703/make-desktop-pet
codex plugin add make-desktop-pet@make-desktop-pet
```

也可以让 Codex 只安装 Skill：

```text
使用 $skill-installer 安装：
https://github.com/jj199703/make-desktop-pet/tree/main/plugins/make-desktop-pet/skills/make-desktop-pet
```

安装后发送参考图，并输入：

```text
使用 $make-desktop-pet，把这些参考图制作成流畅、可独立运行的 Windows 桌宠并输出 EXE。
```

## 默认流程

- 每个动作默认 12 帧，支持更多自由帧数和逐帧时长
- 固定身体与脚底锚点，避免人物忽大忽小、左右漂移和脚底打滑
- Rust/Win32 原生透明置顶窗口、拖动、点击反应、环境待机动作和托盘菜单
- WebP 素材嵌入 EXE，按动作延迟解码；反向跑动在运行时镜像，减少重复素材
- 最终 EXE 不携带 Python、PySide6 或 PyInstaller
- PySide6 版仅作为兼容回退，OpenPets 仅作为可选导出
- GitHub Actions 会真实编译测试 EXE、运行素材自检并检查体积

## 环境要求

| 阶段 | 要求 |
|---|---|
| 素材制作 | Python 3.10+、Pillow、Codex 中可用的图片生成工具 |
| 原生 EXE 构建 | Windows 10/11、PowerShell、Rust stable、Visual Studio 2022 Build Tools 的“使用 C++ 的桌面开发”组件 |
| 最终 EXE 运行 | 仅需 64 位 Windows 10/11 |
| PySide 兼容回退 | Python 3.10+、PySide6 6.7+、PyInstaller 6.8+ |

检查环境：

```powershell
python plugins/make-desktop-pet/skills/make-desktop-pet/scripts/check_environment.py --phase authoring
python plugins/make-desktop-pet/skills/make-desktop-pet/scripts/check_environment.py --phase native-build
```

安装构建工具：

```powershell
winget install --id Rustlang.Rustup --exact
winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --override "--wait --quiet --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

Rust 和 Build Tools 只在制作 EXE 时使用，最终用户不需要安装。

## 图片生成不可用时

Skill 必须明确停止在素材生成之前，只能创建项目骨架；不得用无关占位图冒充成品，也不得声称已经完成 EXE。

## 肖像权与素材许可

上传真人参考图前，你必须拥有图片使用权，并获得照片中人物及相关权利人的知情许可。未经许可，不得生成、公开或再分发他人的肖像桌宠。本仓库不包含遥测，也不附带用户上传的参考照片；但你在 Codex 中选择的图片生成服务可能按其服务条款处理图片。详见 [PRIVACY.md](PRIVACY.md)。

完整开发、测试和目录说明见 [英文 README](README.md)。

## 许可证

本项目采用 [MIT License](LICENSE)。第三方依赖仍分别遵循其自身许可证。
