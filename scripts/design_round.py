"""Plan page ownership and prepare local briefs. Never sends content or runs a model."""
import argparse
import json
from pathlib import Path
import sys

from check_story import check_plan
from review_round import DESIGNERS, check, digest, load, write_briefs

TOKENS = Path(__file__).resolve().parents[1] / "references" / "brand.tokens.json"
FIELDS = ("layout", "title", "evidence", "limit", "check", "copy", "asset", "table")
CHART_FIELDS = ("categories", "series", "series_names", "unit", "population", "period", "basis")
QUESTION = ("仅提交独立版面建议。逐页给出阅读顺序、构图与裁切、字号配色、原生对象和可能误读。"
            "保留文字、数字、限定语、图序及证据边界。缺少原件时标待核，不补写事实。")


def plan(spec, template=False):
    errors = check_plan(spec)
    if errors:
        raise ValueError(" / ".join(errors))
    data = load(TOKENS)
    profile = data["profiles"]["unified"]
    template = template or bool(spec.get("template"))
    selected = spec.get("profile", "generic")
    if selected != "generic" and selected not in data["profiles"]:
        raise ValueError("profile 只支持 generic、unified 和 r2-warm")
    active = "template" if template else selected
    leads = profile["leads"]
    if set(leads) != set(DESIGNERS):
        raise ValueError("分工配置与设计角色不一致")
    routes = {}
    for lead, layouts in leads.items():
        for layout in layouts:
            if layout in routes:
                raise ValueError("同一页型重复分配")
            routes[layout] = lead
    pages = [{"page": i, "layout": s["layout"],
              "lead": routes.get(s["layout"], profile["fallback"])}
             for i, s in enumerate(spec["slides"], 1)]
    if active in data["profiles"]:
        chosen = data["profiles"][active]
        style = {k: {**profile[k], **chosen.get(k, {})}
                 for k in ("grid", "palette", "fonts", "pt", "spacing", "logo")}
    elif active == "generic":
        style = {**{k: data[k] for k in ("grid", "palette", "fonts")},
                 "pt": data["modes"][spec["mode"]]}
    else:
        style = {}
    if not template:
        style["typography"] = data["typography"]
    return dict(profile=active, style=style, pages=pages, final_owner="host", sent=0)


def approved_page(i, slide):
    # Only copy approved fields. This cannot tell if their contents may be shared.
    out = {"page": i, **{k: slide[k] for k in FIELDS if k in slide}}
    if "chart" in slide:
        chart = slide["chart"]
        out["chart"] = {k: chart[k] for k in CHART_FIELDS if k in chart}
    return out


def fingerprint(spec):
    return digest(json.dumps(spec, sort_keys=True, ensure_ascii=False,
                             allow_nan=False).encode("utf-8"))


def composition_notes():
    """Use the approved table as the single source for both human and model briefs."""
    notes = {}
    for line in TOKENS.with_name("art-direction.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("| "):
            columns = [v.strip() for v in line.strip("|").split("|")]
            if len(columns) == 3 and columns[0].isascii() and columns[0].isidentifier():
                notes[columns[0]] = {"composition": columns[1], "review": columns[2]}
    return notes


def build_briefs(spec, blind=False, template=False):
    selection = plan(spec, template)
    mode = "blind" if blind else "split"
    shared = {k: spec[k] for k in ("audience", "decision", "cutoff", "disclosure")}
    if selection["profile"] == "template":
        shared["design"] = "沿用指定模板。原模板由主持人另行提供，未收到时明确说明。"
    elif blind:
        shared["design"] = "独立选择构图，整套保持连贯。回复不署名。"
        shared["typography"] = selection["style"]["typography"]
        if selection["profile"] in ("unified", "r2-warm"):
            shared["brand"] = {k: selection["style"][k] for k in
                               ("grid", "palette", "fonts", "pt", "spacing", "logo")}
    else:
        shared["design"] = selection["style"]
    notes = composition_notes() if not blind and selection["profile"] in ("unified", "r2-warm") else {}
    briefs = {}
    for lead in DESIGNERS:
        pages = [approved_page(r["page"], spec["slides"][r["page"]-1])
                 for r in selection["pages"] if blind or r["lead"] == lead]
        if pages:
            for page in pages:
                page.update(notes.get(page["layout"], {}))
            body = json.dumps({**shared, "slides": pages}, ensure_ascii=False, indent=2)
            briefs[lead] = (QUESTION + "\n\n" + body + "\n").encode("utf-8")
    if not briefs:
        raise ValueError("所有页均由主持人负责，无需分发")
    lock = {"mode": mode, "spec": fingerprint(spec), "profile": selection["profile"]}
    return selection, briefs, lock


def prepare(spec, folder, blind=False, template=False):
    selection, briefs, lock = build_briefs(spec, blind, template)
    result = write_briefs("Design " + lock["mode"], briefs, folder, design=lock)
    result["host_pages"] = [] if blind else [r["page"] for r in selection["pages"] if r["lead"] == "host"]
    return result


def audit(spec, folder, template=False):
    manifest = load(folder / "manifest.json")
    lock = manifest.get("design", {})
    if lock.get("mode") not in ("blind", "split"):
        raise ValueError("设计轮次不匹配")
    _, expected, frozen = build_briefs(spec, lock["mode"] == "blind", template)
    if lock != frozen:
        raise ValueError("底稿或模板已改变，请重新核对")
    hashes = {role: digest(b) for role, b in expected.items()}
    if hashes != manifest["briefs"] or manifest["round"] != "Design " + lock["mode"]:
        raise ValueError("任务缺失，或分工、题面与原底稿不一致")
    return check(folder)


def tally(spec, votes):
    pages = plan(spec)["pages"]
    votes = votes.strip().upper()
    if len(votes) != len(pages) or set(votes) - set("ABC-"):
        raise ValueError("按页输入等长的 A/B/C 序列，未选页用 - 占位")
    return {"pages": [{"page": p["page"], "layout": p["layout"], "pick": v}
                      for p, v in zip(pages, votes)],
            "counts": {v: votes.count(v) for v in "ABC"},
            "unselected": [i for i, v in enumerate(votes, 1) if v == "-"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for name in ("plan", "init", "check", "tally"):
        p = subs.add_parser(name)
        p.add_argument("spec", type=Path)
        if name in ("init", "check"):
            p.add_argument("folder", type=Path)
        if name == "init":
            p.add_argument("--blind", action="store_true")
        if name == "tally":
            p.add_argument("votes")
        else:
            p.add_argument("--template", action="store_true")
    args = parser.parse_args()
    try:
        spec = load(args.spec)
        if args.action == "plan":
            result = plan(spec, args.template)
        elif args.action == "init":
            result = prepare(spec, args.folder, args.blind, args.template)
        elif args.action == "check":
            result = audit(spec, args.folder, args.template)
        else:
            result = tally(spec, args.votes)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("complete", True) else 1


if __name__ == "__main__":
    sys.exit(main())
