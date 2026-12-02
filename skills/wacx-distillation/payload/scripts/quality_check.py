#!/usr/bin/env python3
"""
自动检查生成的 SKILL.md 是否通过 Phase 5 质量标准。

支持三种蒸馏轨道（track-aware），根据产物类型运行对应检查，避免对
知识/技能型 Skill 误报「心智模型缺失」等 persona 专属项：
  - persona（人物蒸馏）：检查心智模型 / 表达DNA / 内在张力 / 一手来源 等
  - knowledge（知识蒸馏 Track B）与 skill（技能蒸馏 Track C）：检查核心框架 /
    流程步骤 / 边界规则 / 示例 等

用法:
    python3 quality_check.py <SKILL.md路径> [--type auto|persona|knowledge|skill]

示例:
    python3 quality_check.py /sandbox/workspace/skills/contract-review/SKILL.md
    python3 quality_check.py /sandbox/workspace/skills/demo-persona-skill/SKILL.md --type persona
    python3 quality_check.py /sandbox/workspace/skills/contract-review-opt/SKILL.md --type skill
"""

import sys
import re
import argparse
from pathlib import Path

# ---------- 轨道自动识别 ----------

def detect_type(content: str) -> str:
    """结构性判断（关键词易误判，如蒸馏技能本身会提及表达DNA/张力）：
    - 含 H2「心智模型 / 角色扮演」section，或 ≥3 个「### ...模型」子章节 → persona
    - 否则视为 knowledge / skill 型
    """
    if re.search(r'^##\s+.*(心智模型|角色扮演)', content, re.MULTILINE | re.IGNORECASE):
        return 'persona'
    model_sections = re.findall(r'^###\s+.*(?:模型|心智模型)', content, re.MULTILINE | re.IGNORECASE)
    if len(model_sections) >= 3:
        return 'persona'
    return 'knowledge'


# ---------- 通用检查 ----------

def check_limitations(content: str) -> tuple[bool, str]:
    """每个框架/模型是否写明局限性。"""
    has = bool(re.search(r'局限|失效|不适用|盲区|limitation|blind spot', content, re.IGNORECASE))
    return has, "有局限性标注 ✅" if has else "❌ 未找到局限性描述"


def check_honest_boundary(content: str) -> tuple[bool, str]:
    """边界规则（至少2条具体局限 / 何时需人工介入；支持列表与表格两种写法）。"""
    boundary_match = re.search(
        r'(?:##\s+.*(边界|不适用|Boundary))(.*?)(?=\n##\s|\Z)',
        content, re.DOTALL | re.IGNORECASE)
    if boundary_match:
        text = boundary_match.group(1) + boundary_match.group(2)
        list_items = re.findall(r'^[-*]\s+', text, re.MULTILINE)
        # 表格数据行（排除分隔行 `|----|`）
        table_rows = re.findall(r'^\|.*\|\s*$', text, re.MULTILINE)
        table_rows = [r for r in table_rows if not re.match(r'^\|[\s:|-]+\|$', r)]
        count = len(list_items) + len(table_rows)
        passed = count >= 2
        return passed, f"边界规则: {count}条(列表{len(list_items)}+表{len(table_rows)}) {'✅' if passed else '❌ (应≥2条)'}"
    # 退路：是否至少写了「何时需人工介入」
    if re.search(r'何时需人工介入|人工介入', content):
        return True, "含「何时需人工介入」✅"
    return False, "❌ 未找到边界规则section / 何时需人工介入"


def check_structure(content: str) -> tuple[bool, str]:
    """文档结构完整性：frontmatter + 适用场景 + 执行流程 + 边界。"""
    has_fm = bool(re.search(r'^---\n.*?name:.*?description:', content, re.DOTALL))
    has_scope = bool(re.search(r'适用|不适合|边界', content))
    has_flow = bool(re.search(r'流程|Phase|步骤|Step', content))
    missing = []
    if not has_fm:
        missing.append("frontmatter")
    if not has_scope:
        missing.append("适用/边界")
    if not has_flow:
        missing.append("执行流程")
    passed = not missing
    return passed, "结构完整 ✅" if passed else f"❌ 缺: {', '.join(missing)}"


# ---------- persona 专属检查 ----------

def check_mental_models(content: str) -> tuple[bool, str]:
    models = re.findall(r'^###\s+(?:模型|Model|心智模型)\s*\d', content, re.MULTILINE)
    if not models:
        in_section = False
        count = 0
        for line in content.split('\n'):
            if re.match(r'^##\s+.*心智模型|Mental Model', line, re.IGNORECASE):
                in_section = True
                continue
            if in_section and re.match(r'^##\s+', line) and '心智模型' not in line:
                break
            if in_section and re.match(r'^###\s+', line):
                count += 1
        if count > 0:
            passed = 3 <= count <= 7
            return passed, f"{count}个心智模型 {'✅' if passed else '❌ (应为3-7个)'}"
    count = len(models)
    if count == 0:
        return False, "未检测到心智模型section"
    passed = 3 <= count <= 7
    return passed, f"{count}个心智模型 {'✅' if passed else '❌ (应为3-7个)'}"


def check_expression_dna(content: str) -> tuple[bool, str]:
    if not re.search(r'表达DNA|Expression DNA|表达风格', content, re.IGNORECASE):
        return False, "❌ 未找到表达DNA section"
    markers = len(re.findall(r'句式|词汇|语气|幽默|节奏|确定性|引用|口头禅', content))
    passed = markers >= 3
    return passed, f"表达DNA特征: {markers}项 {'✅' if passed else '❌ (应≥3项)'}"


def check_tensions(content: str) -> tuple[bool, str]:
    markers = len(re.findall(r'张力|矛盾|tension|paradox|一方面.*另一方面|既.*又', content, re.IGNORECASE))
    passed = markers >= 2
    return passed, f"内在张力: {markers}处 {'✅' if passed else '❌ (应≥2处)'}"


def check_primary_sources(content: str) -> tuple[bool, str]:
    source_section = re.search(
        r'(?:##\s+.*来源|## Source|## Reference)(.*?)(?=\n##\s|\Z)',
        content, re.DOTALL | re.IGNORECASE)
    if not source_section:
        return True, "未找到来源section（跳过检查）"
    text = source_section.group(1)
    primary = len(re.findall(r'一手|primary|本人著作|原始', text, re.IGNORECASE))
    secondary = len(re.findall(r'二手|secondary|转述|评论', text, re.IGNORECASE))
    total = primary + secondary
    if total == 0:
        return True, "未标记来源类型（跳过检查）"
    ratio = primary / total
    passed = ratio > 0.5
    return passed, f"一手来源占比: {primary}/{total} ({ratio:.0%}) {'✅' if passed else '❌ (应>50%)'}"


# ---------- knowledge / skill 专属检查 ----------

def check_core_frameworks(content: str) -> tuple[bool, str]:
    """核心框架数量（3-7个）。"""
    # 统计 ### 级标题中带「框架」的，或 核心框架 section 下列表项
    frameworks = re.findall(r'^###\s+.*(?:框架|Framework)', content, re.MULTILINE | re.IGNORECASE)
    count = len(frameworks)
    if count == 0:
        # fallback: 核心框架 section 下的列表项
        m = re.search(r'(?:##\s+.*核心框架|##\s+.*框架).*?\n(.*?)(?=\n##\s|\Z)',
                      content, re.DOTALL | re.IGNORECASE)
        if m:
            count = len(re.findall(r'^[-*]\s+', m.group(1), re.MULTILINE))
    if count == 0:
        return False, "❌ 未检测到核心框架(3-7个)"
    passed = 3 <= count <= 7
    return passed, f"{count}个核心框架 {'✅' if passed else '❌ (应为3-7个)'}"


def check_flow_clarity(content: str) -> tuple[bool, str]:
    """流程步骤清晰度：存在有序步骤 + 检查点/决策。"""
    has_steps = bool(re.search(r'步骤|Step|Phase\s*\d|第\d+步', content))
    has_check = bool(re.search(r'检查点|确认|决策|如果.*则', content))
    passed = has_steps and has_check
    return passed, ("流程清晰 ✅" if passed else "❌ 缺有序步骤或检查点/决策")


def check_examples(content: str) -> tuple[bool, str]:
    """示例充分性（≥2个具体示例）。"""
    markers = len(re.findall(r'示例|例子|例：|例如|example', content, re.IGNORECASE))
    passed = markers >= 2
    return passed, f"示例标记: {markers}处 {'✅' if passed else '❌ (应≥2个)'}"


# ---------- 主流程 ----------

PERSONA_CHECKS = [
    ("心智模型数量", check_mental_models),
    ("模型局限性", check_limitations),
    ("表达DNA辨识度", check_expression_dna),
    ("诚实边界", check_honest_boundary),
    ("内在张力", check_tensions),
    ("一手来源占比", check_primary_sources),
]

KNOWLEDGE_CHECKS = [
    ("核心框架数量", check_core_frameworks),
    ("框架局限性", check_limitations),
    ("流程步骤清晰度", check_flow_clarity),
    ("边界规则完整性", check_honest_boundary),
    ("示例充分性", check_examples),
    ("文档结构完整性", check_structure),
]


def main():
    parser = argparse.ArgumentParser(description="SKILL.md 质量检查（track-aware）")
    parser.add_argument("skill_path", help="SKILL.md 路径")
    parser.add_argument("--type", default="auto",
                        choices=["auto", "persona", "knowledge", "skill"],
                        help="产物类型（默认 auto 自动识别）")
    args = parser.parse_args()

    skill_path = Path(args.skill_path)
    if not skill_path.exists():
        print(f"❌ 文件不存在: {skill_path}")
        sys.exit(1)

    content = skill_path.read_text(encoding='utf-8')
    track = args.type
    if track == "auto":
        track = detect_type(content)
    if track == "skill":
        track = "knowledge"  # 技能蒸馏产物按知识型 Skill 校验

    checks = PERSONA_CHECKS if track == "persona" else KNOWLEDGE_CHECKS

    print(f"质量检查: {skill_path.name}  [track={track}]")
    print("=" * 50)

    passed_count = 0
    total = len(checks)
    for name, check_fn in checks:
        passed, detail = check_fn(content)
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {name:<14} {status}  {detail}")
        if passed:
            passed_count += 1

    print("=" * 50)
    print(f"结果: {passed_count}/{total} 通过")

    if passed_count == total:
        print("🎉 全部通过，可以交付")
    elif passed_count >= total - 1:
        print("⚠️ 基本通过，建议修复不通过项后交付")
    else:
        print("❌ 多项不通过，建议回到Phase 2迭代")

    sys.exit(0 if passed_count == total else 1)


if __name__ == '__main__':
    main()
