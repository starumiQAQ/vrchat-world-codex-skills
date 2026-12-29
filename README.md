# VRChat World Codex Skills

为 **GPT‑6.3 Astra** 调整的三项 Codex 技能，面向 **Unity 6** 的 VRChat 世界开发。Unity 2022 仅作为迁移来源，不提供旧版维护、构建或发布流程。

## 选择技能

| 任务 | 技能 | 产出 |
| --- | --- | --- |
| 设计空间、玩家路线和模块接口 | [design-modular-vrchat-world](design-modular-vrchat-world/SKILL.md) | 空间职责、连接条件和可检验的灰盒方案 |
| 实施、迁移、诊断或修复 | [build-vrchat-world](build-vrchat-world/SKILL.md) | 范围内的修改、验证依据与未解决的问题 |
| 检查位置、朝向、镜像或比例 | [coordinate-transform-audit](coordinate-transform-audit/SKILL.md) | 变换结果、独立探针与证据范围 |

按需安装，可以单独使用。局部修复直接使用实施技能。设计与坐标核验本身不授权导入素材、改场景或运行 Unity。

## 在 Codex 中使用

将所需的技能目录完整复制到项目的 `.agents/skills/` 或个人的 `~/.agents/skills/`。若已有同名技能，请核对[技能路径](https://learn.chatgpt.com/docs/build-skills)，避免选中旧副本。在 Codex 选择 GPT‑6.3 Astra，或从目标项目目录启动一次指定模型的 CLI 会话。

```sh
codex -m gpt-6.3-astra '请用 $build-vrchat-world 只读核对当前项目的 Unity 6 和 VRChat SDK 版本，告诉我还有什么会阻碍迁移。'
```

也可以直接在会话中输入以下请求。

- `$design-modular-vrchat-world 只设计大厅与安静室之间的门。安静室会独立移动，给出门框归属和对接验收条件。`
- `$coordinate-transform-audit 导入后招牌文字左右颠倒。检查完整父级链，区分镜像和旋转，先别修改模型。`

模型由 Codex 会话选择。技能目录包含指令、参考资料和辅助脚本，安装不会修改模型配置或连接编辑器。实际操作仍需遵守项目规则和本次授权。游戏设计、MCP 和 Blender 相关工具见[外部推荐](docs/RECOMMENDED_OPEN_SOURCE_SKILLS.md)。

## Unity 6 版本与迁移

截至 2026-12-29，[VRChat 公开测试版](https://vrc-beta-docs.netlify.app/sdk/upgrade/current-unity-version/)指定 `6000.0.67f1`，沿用内置渲染管线。本分支已核对 [Worlds 与 Base SDK 3.11.0-beta.1 至 beta.3](https://vrc-beta-docs.netlify.app/releases/release-3-11-0/)。[SDK 3.10.7](https://creators.vrchat.com/releases/release-3-10-7/) 属于旧版迁移来源。

**先保留完整工程副本。** 根据 [VRChat 迁移指南](https://vrc-beta-docs.netlify.app/sdk/upgrade/unity-6000/)，首次用 Unity 6 成功上传后，同一个世界 ID 无法再用 Unity 2022 上传。迁移、编译、测试和上传各自需要对应的授权和验证。

在本仓库根目录运行版本检查。将路径换成包含 `ProjectSettings` 和 `Packages` 的项目根目录。

```sh
python3 build-vrchat-world/scripts/audit_vrchat_world.py --project "/path/to/World" --summary
```

| 状态 | 退出码 | 含义 |
| --- | --- | --- |
| `PASS` | 0 | 保存的 Editor 版本和已解析的 Worlds、Base 版本符合目标组合。 |
| `FAIL` | 1 | 版本不符、记录冲突或清单错误。查看 `errors`。 |
| `BLOCKED` | 1 | 证据不足、声明待核对或 SDK 未覆盖。查看 `unity6.unverified`。 |
| 参数或目录错误 | 2 | 检查命令及项目路径。 |

JSON 接口已升级为 `schemaVersion: 2`。所有调用都检查 Unity 6，旧参数 `--unity6` 仍可使用。去掉 `--summary` 会额外收集文件哈希、Git 工作区识别结果和全局场景清单，保留场景顺序及启用状态。离线结果无法证明当前 Build Profile、编译结果或上传场景。具体步骤见 [Unity 6 迁移与编辑器操作](build-vrchat-world/references/unity6.md)。

## 验证与维护

审计脚本只用 Python 标准库。下面的回归测试使用临时项目，无需 Unity 或模型调用。

```sh
python3 -B -m unittest discover -s tests -v
```

按照 [OpenAI 的 GPT‑6.3 Astra 迁移建议](https://developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra.md#prompting-best-practices)，技能保留必要的输出约定和授权边界，根据任务选择证据和交付深度。可用[八项对照用例](tests/ASTRA.md)复测技能选择、判断和验证范围。

## License

本仓库采用 [MIT License](LICENSE)。
