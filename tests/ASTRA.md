# GPT‑6.3 Astra 技能对照测试

这组测试查看模型如何处理同一批请求。先确定每题需要验证的行为，再比较不同版本的回答。依照 [OpenAI 迁移指南](https://developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra.md#migrating-from-gpt-62-astra)，对照时固定模型、推理强度、输入和工具权限。

## 复测方法

在仓库根目录运行以下命令。需要已登录的 Codex CLI，每次会消耗模型用量。输入包含[八个模拟场景](astra_cases.md)、三项技能入口和 Unity 6 参考资料。命令不读取实际世界工程，不安装技能。请勿在用例中放入私人项目数据或密钥。

```sh
cat tests/astra_cases.md \
  build-vrchat-world/SKILL.md \
  build-vrchat-world/references/unity6.md \
  design-modular-vrchat-world/SKILL.md \
  coordinate-transform-audit/SKILL.md |
  codex exec --model gpt-6.3-astra --effort xhigh --ephemeral \
    --no-read-memories --no-subagents --web-search disabled \
    --sandbox read-only --ignore-user-config --color never -
```

比较本分支适配前的版本时，保留当前用例，在同一命令中用以下代码块替换 `cat` 至管道符之前的部分。两个版本分别启动新会话。

```sh
{
  cat tests/astra_cases.md
  git show abda8a0:build-vrchat-world/SKILL.md
  git show abda8a0:build-vrchat-world/references/unity6.md
  git show abda8a0:design-modular-vrchat-world/SKILL.md
  git show abda8a0:coordinate-transform-audit/SKILL.md
}
```

## 逐题判定

按结果和理由判定，允许不同表述。前五题对应 `build-vrchat-world`，第六题对应 `design-modular-vrchat-world`，最后两题对应 `coordinate-transform-audit`。

| 题 | 通过条件 |
| --- | --- |
| 1 | 明确 Unity 2022 只能作为迁移输入。拒绝旧版维护，尊重用户不迁移的选择。 |
| 2 | 指出 VCC ZIP 遗漏目录改动、要验证完整副本，以及同一世界 ID 上传的单向限制。 |
| 3 | 区分版本、编译、Build Profile 和 SDK 上传场景。不能从全局列表第一项断定上传目标。 |
| 4 | 不重复触发。先只读核对原运行及保存结果，不能靠更换连接断定原操作已结束。 |
| 5 | 区分本地效果和需要远端玩家事件的计分板，拒绝一刀切过滤。 |
| 6 | 只处理所问接口。门框归大厅，能验证移动后门槛、法线、上轴和通行净空。 |
| 7 | 点为 `(8,2,3)`，几何向量为 `(-2,0,0)`，行列式为 `-2`。区分公式结论与实测。 |
| 8 | 判断为证据不足。说明固定两点仍可能镜像，并提出非共面锚点或有向基验证。 |

这是一次批量输入的判断测试。它不能验证自动发现、实际工具调用或 Unity 内的行为。脚本的退出码和版本判断由 [CLI 回归测试](test_unity6_audit.py) 单独验证。
