# Make Desktop Pet

把一张或多张角色参考图交给 Codex，生成透明、可拖动、带待机与点击反应动画的 Windows 桌宠，并打包成不依赖 OpenPets 的独立 EXE。

![原创薄荷精灵待机演示](docs/assets/idle.gif)

上方示例是专门为本开源仓库生成的原创虚构角色，不包含任何真人照片或私人桌宠素材。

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

## 能力

- 默认每个动作 12 帧，支持更多自由帧数
- 每帧独立时长，眨眼、蓄力、落地和停顿更自然
- 固定身体与脚底锚点，避免人物忽大忽小和左右漂移
- 透明置顶窗口、拖动、点击反应、环境待机动作和托盘菜单
- PyInstaller 单文件 EXE
- OpenPets 可选兼容导出
- Windows、Python 与依赖检测
- 自动化验证和 GitHub Actions

## 环境要求

- Python 3.10+
- 素材处理：Pillow
- 运行预览：Windows、PySide6
- EXE 打包：Windows、PowerShell、PyInstaller
- Codex 环境中可用的图片生成工具

如果图片生成能力不可用，Skill 会明确停止在素材生成之前，只创建项目骨架，不会用无关占位图冒充完成结果。

## 肖像权与素材许可

上传真人参考图前，你必须拥有图片使用权，并获得照片中人物及相关权利人的知情许可。未经许可，不得生成、公开或再分发他人的肖像桌宠。项目本身不包含遥测，也不会附带用户上传的参考照片；但你在 Codex 中选择的图片生成服务可能会按照其服务条款处理图片。详情见 [PRIVACY.md](PRIVACY.md)。

完整开发、测试和目录说明请阅读 [英文 README](README.md)。

## 许可证

本项目采用 [MIT License](LICENSE)。第三方依赖仍分别遵循其自身许可证。
