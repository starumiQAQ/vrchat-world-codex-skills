# VRChat World Codex Skills

面向 Codex 的三项自有技能。按任务选择；常规工作不必先经过模块设计。

## 自有技能

### design-modular-vrchat-world

当任务需要定义或修改空间模块、职责边界或模块接口时，用它整理玩家旅程、模块关系、局部空间约束和实现交接。模块边界已明确时，常规局部修改不需要调用它。

它负责设计，不负责修改 Unity。

### build-vrchat-world

Unity/VRChat 项目的实现、诊断和修复入口。边界已明确时可直接使用；遵循项目规则，只在请求范围内做必要检查和修改。

#### Unity 6 公开测试版

截至 2026-12-26，[VRChat Unity 6 迁移指南](https://vrc-beta-docs.netlify.app/sdk/upgrade/unity-6000/)指定 `6000.0.67f1`。本分支覆盖 [Worlds SDK 3.11.0-beta.1 至 beta.3](https://vrc-beta-docs.netlify.app/releases/release-3-11-0/)，沿用内置渲染管线。[稳定版 3.10.7](https://creators.vrchat.com/releases/release-3-10-7/) 仍使用 Unity 2022.3。

在仓库根目录执行只读检查，将路径换成包含 `ProjectSettings` 和 `Packages` 的项目根目录。

```sh
python3 build-vrchat-world/scripts/audit_vrchat_world.py --project "/path/to/World" --unity6
```

- `PASS` 仅表示项目记录的 Editor 和 Worlds、Base 版本符合已核对的组合。仍需在编辑器内确认编译、场景及运行表现。
- `FAIL` 表示版本不符、记录冲突或清单错误。`BLOCKED` 表示缺少版本依据、依赖声明需核对或 SDK 版本尚未核对。两者均返回退出码 1。省略 `--unity6` 仍可获取原有快照。
- 可直接询问 Codex「`$build-vrchat-world` 只读检查这个世界的 Unity 6 迁移情况，列出 Upgrade Wizard 之后还要人工核对的内容。」

**迁移前保留完整副本。首次用 Unity 6 成功上传后，同一个世界 ID 无法再用 Unity 2022 上传。** 具体迁移步骤、物理与 TMP 检查、Build Profiles 和官方 Unity CLI 连接方式见[技能内的 Unity 6 指南](build-vrchat-world/references/unity6.md)。

### coordinate-transform-audit

核对坐标系、轴向、角度、尺度和父级变换；适用于单个资产导入后旋转、镜像、偏移或比例异常，也适用于多坐标系换算。不要求模块化，也不授权导入素材或修改场景。

## 如何选择

- 需要拆分或调整模块、职责、边界或接口：先用 design-modular-vrchat-world；若还要改 Unity，再交给 build-vrchat-world。
- 模块边界和修改范围已清楚，任务是 Unity 局部实现、诊断或修复：直接用 build-vrchat-world。
- 坐标、轴向或导入角度不明：用 coordinate-transform-audit；若审计后需要改 Unity，再按项目规则使用 build-vrchat-world。

## 外部开源技能推荐

按任务选用游戏设计、Unity MCP 与 Blender 技能；安装技能不等于已经在项目中调用，也不等于 MCP 已连接。来源、适用范围和使用边界见 [外部技能与工具推荐](docs/RECOMMENDED_OPEN_SOURCE_SKILLS.md)。

## 安装

把需要的技能目录复制到 Codex skills 目录：

- design-modular-vrchat-world/
- build-vrchat-world/
- coordinate-transform-audit/

可以只安装当前工作会用到的技能。

## 使用边界

- 目标项目的 AGENTS.md、合同和其他项目规则优先于通用技能。
- 设计技能只负责设计；坐标技能只负责核验或换算；它们都不授权 Unity 修改。
- build-vrchat-world 不会因为技能已安装，就扩大用户请求或推断未授权的副作用。
- 技能只按任务需要提供检查建议；不要求每次工作列出无关的测试或验收层。
- audit_vrchat_world.py 是只读快照工具，不能替代本次任务所需的实际依据。

## 文件结构

- build-vrchat-world/：Unity/VRChat 实施与诊断
- coordinate-transform-audit/：坐标与导入朝向审计
- design-modular-vrchat-world/：模块与空间设计
- docs/：技能说明及外部推荐
- tests/：运行 `python3 -B -m unittest discover -s tests -v` 检查审计脚本，无需安装 Unity。

这是可迁移的工作流包，不是完整的 VRChat 世界模板。使用时以目标项目的实时状态和项目规则为准。

## License

本仓库采用 [MIT License](LICENSE)。
