"""Create local, role-specific briefs and audit a moderator's decisions. No network I/O."""
from pathlib import Path
import argparse
import hashlib
import json
import sys

DESIGNERS = ("Kimi", "DeepSeek", "Gemini")
ROLES = {
    "visual": ("视觉设计", "用同一组事实给出两种构图。交代主视觉、图例、标注和相同数值时的处理。"),
    "editor": ("叙事与编辑", "提供可连读的标题、图旁限定和结尾请求。指出最可能造成误读的一句话。"),
    "evidence": ("数据复核", "独立复算。给出改变结论的反例和另一种解释，列明假设、分母和舍入方式。"),
    "engineering": ("工程复核", "列明检查的对象、原生数据、渲染结果及复测。区分已运行和仅建议的检查。"),
}
FINAL = {"accepted", "partial", "rejected", "deferred"}
STATES = FINAL | {"pending", "received", "revise"}


def present(s):
    return isinstance(s, str) and bool(s.strip())


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def init(plan, folder):
    """Write just the allowlisted fields for each role. Keep the ledger local."""
    if not isinstance(plan, dict) or any(
        not present(plan.get(k)) for k in ("round", "audience", "decision", "brief", "disclosure")
    ):
        raise ValueError("请填写轮次、听众、判断问题、题面和披露范围")
    roles = plan.get("roles")
    if not isinstance(roles, dict) or not roles or any(
        r not in ROLES or not isinstance(v, str) for r, v in roles.items()
    ):
        raise ValueError("roles 应包含已知角色及其文字要求")
    briefs = {}
    for key, extra in roles.items():
        title, question = ROLES[key]
        brief = (
            f"# {plan['round']} · {title}\n\n听众为{plan['audience']}。\n\n"
            f"本轮需要判断的问题\n\n{plan['decision']}\n\n"
            f"披露范围\n\n{plan['disclosure']}\n\n"
            f"共同材料\n\n{plan['brief']}\n\n"
            f"你的任务\n\n{question}\n\n{extra.strip()}\n\n"
            "独立作答。提供具体问题、证据、修改建议、反例及复测方法。未验证的内容请明确说明。\n"
        ).encode("utf-8")
        briefs[key] = brief
    return write_briefs(plan["round"], briefs, folder)


def write_briefs(round_name, briefs, folder, design=None):
    allowed = set(DESIGNERS if design else ROLES)
    if not briefs or set(briefs) - allowed:
        raise ValueError("任务角色无效")
    folder.mkdir(parents=True, exist_ok=False)
    records = {}
    for key, brief in briefs.items():
        (folder / (key + ".md")).write_bytes(brief)
        records[key] = dict(status="pending", reviewer="", response="", reason="", retest="")
    manifest = {
        "round": round_name,
        "briefs": {r: digest(b) for r, b in briefs.items()},
    }
    if design:
        manifest["design"] = design
    for name, data in [("manifest.json", manifest), ("decisions.json", records)]:
        (folder/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return {"round": round_name, "roles": list(briefs), "sent": 0}


def check(folder):
    manifest = load(folder/"manifest.json")
    records = load(folder/"decisions.json")
    if not isinstance(manifest,dict) or not present(manifest.get("round")):
        raise ValueError("轮次标识缺失")
    briefs = manifest.get("briefs")
    allowed = DESIGNERS if "design" in manifest else ROLES
    if not isinstance(briefs,dict) or not briefs or set(briefs) - set(allowed):
        raise ValueError("任务清单不完整或角色无效")
    if not isinstance(records,dict) or set(briefs) != set(records):
        raise ValueError("任务清单与验收记录的角色不一致")
    errors, outstanding, deferred = [], [], []
    for role, fingerprint in briefs.items():
        if digest((folder/(role+".md")).read_bytes()) != fingerprint:
            errors.append(f"{role} 题面已改变，需按新轮次重审")
        row = records[role]
        status = row.get("status") if isinstance(row,dict) else None
        if not present(status) or status not in STATES:
            errors.append(f"{role} 状态无效")
            continue
        if status not in FINAL:
            outstanding.append(role)
        if status == "deferred":
            deferred.append(role)
        required = []
        if status not in ("pending", "deferred"):
            required.extend(["reviewer", "response"])
        if status in FINAL or status == "revise":
            required.append("reason")
        if status in ("accepted", "partial"):
            required.append("retest")
        for field in required:
            if not present(row.get(field)):
                errors.append(f"{role} 缺少 {field}")
    return dict(round=manifest["round"], errors=errors, outstanding=outstanding,
                deferred=deferred, complete=not (errors or outstanding or deferred))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command", required=True)
    start=sub.add_parser("init")
    start.add_argument("plan", type=Path)
    start.add_argument("folder", type=Path)
    sub.add_parser("check").add_argument("folder", type=Path)
    args=p.parse_args()
    try:
        result = init(load(args.plan),args.folder) if args.command=="init" else check(args.folder)
    except (ValueError,OSError) as exc:
        print(json.dumps({"error":str(exc)},ensure_ascii=False),file=sys.stderr)
        return 2
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result.get("complete", True) else 1


if __name__ == "__main__":
    sys.exit(main())
