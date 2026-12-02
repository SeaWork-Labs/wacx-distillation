# 示例：人物蒸馏（写作风格）

## 用户输入

```
把我 IMA 知识库里「写作素材库」文件夹的内容蒸馏成一个写作风格 Skill，
我想用它来模仿自己的文风写公众号文章。
```

## 入口分流

用户意图 = 蒸馏自己的笔记 + 写作风格 → **人物蒸馏·纯知识库模式（Track A-C）** → Phase 1A。

## 需求澄清（Phase 1A）

- 目标类型：写作风格（产出规范型 Skill：风格规则 + 检查清单）
- 知识库范围：用户用 `ima-knowledge` 获取列表，选定「写作素材库」文件夹，全量
- 素材预扫描：`search(source="kb")` 扫描 → 23 篇笔记，约 1.8 万字 → 充足

## 多源采集（Phase 2A 模式 A）

启动 6 个知识库扫描 Agent，重点在 Agent 3（表达 DNA）：
- 高频词：「其实」「说白了」「本质上」
- 句式：短段落 + 先结论后铺垫，疑问句占比高（约 18%）
- 标点：省略号频率高、爱用括号补刀
- 禁忌词：无「赋能」「抓手」等互联网黑话

输出 `references/research/01-writings.md` … `06-timeline.md`，`merge_research.py` 生成摘要。

## 框架提炼（Phase 3A）

- 心智模型：3 个（第一性原理、反常识切入、读者立场）
- 表达 DNA：先结论后论证 / 口语化短句 / 括号补刀式幽默 / 疑问句制造张力
- 诚实边界：笔记未覆盖 technical writing，标「信息不足」

## 构建（Phase 4.2）

填充 `references/skill-template-persona.md`，产出 `skills/my-writing-style-perspective/SKILL.md`。

## 验证（Phase 5）

- 风格测试：写 100 字，能认出是用户自己的文风 ✅
- 已知测试：对比 3 篇笔记中的明确立场，一致 ✅
- 边缘测试：问「怎么写产品说明书」，得到「基于第一性原理推断，可能偏口语化，但不确定」⚠️ 标注

## 蒸馏输出目录

```
my-writing-style-perspective/
├── SKILL.md
├── references/
│   └── research/
│       ├── 01-writings.md
│       ├── 02-conversations.md
│       ├── 03-expression-dna.md
│       ├── 04-external-views.md
│       ├── 05-decisions.md
│       └── 06-timeline.md
└── examples/
    └── example-style-demo.md
```

> 提示：写作风格蒸馏产出的是「规范型 Skill（风格规则+检查清单）」，角色扮演规则可弱化，重点在表达 DNA 的可执行规则。
