---
name: coordinate-transform-audit
description: Audit or convert asset coordinates, axes, headings, scales and parent transforms for Unity 6 worlds. Use for rotated, mirrored or displaced imports and cross-frame mapping.
---

# 坐标与朝向转换核验

核对单个资产、路径、地标或场景组的空间映射。Unity 端只以 Unity 6 为目标。
本技能只做核验与换算，不导入素材、不修改场景。已知同一坐标系内的普通编辑无需调用。

## 确定能回答的问题

- 如果用户已经给出完整变换，直接计算所需量。区分公式推导和实际导入结果，缺少现场探针时仍可给出计算值。
- 如果要定位导入异常，先核对源资产版本、目标场景与对象路径、实际导入文件和设置。以项目合同、当前序列化数据和实测为依据。旧截图和日志只能提供线索。
- 明确单位、原点、轴序与正方向、手性、up/forward、pivot 和 local/world 空间。旋转需指定平面、绕轴、零度、正方向、顺序和角度单位。地理角度还需区分网格北、真北与磁北。
- 从平面图或截图恢复坐标时，先确认像素原点、行列方向、裁切、投影和标定点。缺少标定时不要声称得到米制坐标。

## 组合变换

沿源几何烘焙、对象根节点、导出轴转换、导入设置、Prefab 实例及父级链逐段核对。检查实际求值后的变换和 parent-inverse，避免重复补偿。Unity 端核对完整的 `Transform.localToWorldMatrix`。

采用列向量时，`p_T = T_{T←S} p_S`，`T_{C←A} = T_{C←B} T_{B←A}`。先统一乘法约定。绕不同轴或父级的欧拉角不能直接相加。绕错 pivot 会同时改变位置。分别核对对象原点、网格锚点、包围盒中心、质心、端口和边界。

设线性部分为 `A`，平移为 `t`。先判明数据含义。

| 要换算的量 | 计算与 Unity 6 对照 |
| --- | --- |
| 位置 | `Ap + t`，对应 `TransformPoint`。 |
| 几何位移、切线或包含缩放的轴向探针 | `Av`，对应 [TransformVector](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Transform.TransformVector.html)。需要单位向量时，对非零结果归一化。 |
| 只随对象世界旋转的朝向 | 用 `transform.rotation * localDirection`。父级有负缩放时，单独核对 [TransformDirection](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Transform.TransformDirection.html) 的实际返回值。 |
| 法线 | 用 `(A⁻¹)ᵀ n` 再归一化。矩阵奇异时无法这样求解。 |

`det(A) < 0` 表示手性翻转，纯旋转或四元数无法代替。核查面绕序、法线和背面显示。不要盲加负缩放。仅凭行列式为正也不能证明没有缩放或剪切。

### 父节点负缩放

把负缩放从子节点移到父节点时，即使子节点的局部到世界矩阵保持不变，`TransformDirection` 也可能返回相反的方向。仅凭该矩阵可以计算几何向量和手性，但无法确定这个 API 的返回值。

以下为 Unity `6000.0.67f1` 编辑器实测。父子节点的局部旋转均为单位四元数，Y、Z 缩放均为 1。在子节点 `child` 上取 `v = Vector3.right`。表中三个向量列仅列出 X 分量，Y、Z 分量均为 0。

| 父节点 X 缩放 | 子节点 X 缩放 | `child.TransformVector(v)` | `child.TransformDirection(v)` | `child.rotation * v` | `det(A)` |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 1 | 2 | 1 | 1 | 2 |
| 1 | -2 | -2 | 1 | 1 | -2 |
| -2 | 1 | -2 | -1 | 1 | -2 |
| -2 | -1 | 2 | -1 | 1 | 2 |

最后一行中两次反射抵消，`TransformDirection` 仍指向 −X。判断几何镜像时，用完整的 `child.localToWorldMatrix` 核对行列式和三个有向基向量。排查脚本朝向时，记录每一级的 `localScale` 和 `localRotation`，在目标版本和实际层级上复核脚本所用的 API。

## 判断证据是否足够

- 用非对称标记、原点及三个独立轴向探针检查几何。按任务选择独立锚点，报告位置、角度残差和适用容差。用于拟合的点不能充当独立验证。
- 两点只能约束一条基线，无法排除绕线旋转或镜像。排除三维镜像可用有向基或四个非共面的对应点比较有向体积。道路朝向要看有序端点或切线，主轴无法区分相反方向。
- 方向异常时结合顶视与侧视区分倾倒、上下轴和镜像。几何吻合但画面异常时再查相机、投影和视锥。可逆往返、对称轮廓或相同 FBX 导入设置都不足以证明映射正确。
- 对证据不足的部分标 `OPEN`，指出能区分候选解释的最小补充观测。已过期的依据标 `STALE`，相互矛盾的当前证据标 `CONFLICTED`。继续给出不受影响的结论。只有通过独立探针和容差检验的范围可标 `VERIFIED`。

## 可复用映射记录

需要交付可复用记录时，沿用项目格式或以下字段。单次换算直接给结果、假设和限制。

```text
源资产/版本与目标场景/对象：
源/目标坐标系：单位、轴序与方向、手性、up/forward、原点/pivot：
导出/导入与已烘焙变换：
完整父级链及 source→target 变换/乘法约定：
角度基准与旋转表示：
独立锚点/轴向探针、位置与角度残差、容差：
证据层与状态：VERIFIED / OPEN / STALE / CONFLICTED：
假设与未决输入：
```
