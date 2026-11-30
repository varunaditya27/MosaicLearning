"""Turn the hand-written curriculum (data/graph/seeds/grade*.py) into data/graph/seeds/ncert-science.json, the file
load.py builds Neo4j from. Prerequisites are written by concept name; here they become stable ids, and the run fails on
an unknown name, a duplicate concept, a prerequisite taught later, or a cycle.

    python data/ingestion/build_seed.py
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

SEEDS = Path(__file__).resolve().parents[1] / "graph" / "seeds"
GRADES = (6, 7, 8, 9, 10)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("'", "")).strip("-")


def chapters(grade: int) -> list:
    spec = importlib.util.spec_from_file_location(f"grade{grade}", SEEDS / f"grade{grade}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.CHAPTERS


def build() -> dict:
    ids: dict[str, str] = {}        # concept name -> id
    taught: dict[str, tuple] = {}   # concept id -> (grade, chapter number)
    out = []
    raw = [(g, ch) for g in GRADES for ch in chapters(g)]
    for grade, (number, title, topics) in raw:
        for _, concepts in topics:
            for name, _, _ in concepts:
                if name in ids:
                    raise ValueError(f"duplicate concept name: {name}")
                ids[name] = f"ncert-cls{grade}-science-{slug(name)}"
                taught[ids[name]] = (grade, number)
    for grade, (number, title, topics) in raw:
        chapter_id = f"ncert-cls{grade}-science-ch{number:02d}"
        seed_topics = []
        for topic, concepts in topics:
            seed_concepts = []
            for name, definition, prereqs in concepts:
                missing = [p for p in prereqs if p not in ids]
                if missing:
                    raise ValueError(f"{name}: unknown prerequisite {missing}")
                later = [p for p in prereqs if taught[ids[p]] > (grade, number)]
                if later:
                    raise ValueError(f"{name}: prerequisite taught later {later}")
                seed_concepts.append({"id": ids[name], "name": name, "definition": definition,
                                      "prerequisites": sorted(ids[p] for p in prereqs)})
            seed_topics.append({"id": f"{chapter_id}-{slug(topic)}", "name": topic, "concepts": seed_concepts})
        out.append({"id": chapter_id, "grade": grade, "number": number, "name": title,
                    "source": f"class{grade}-science/chapter-{number:02d}.pdf", "topics": seed_topics})
    check_acyclic({c["id"]: c["prerequisites"] for ch in out for t in ch["topics"] for c in t["concepts"]})
    return {"subject": {"id": "science", "name": "Science"}, "chapters": out}


def check_acyclic(edges: dict[str, list[str]]) -> None:
    state: dict[str, int] = {}  # 1 = on the current path, 2 = done

    def visit(node: str, path: list[str]) -> None:
        if state.get(node) == 1:
            raise ValueError("prerequisite cycle: " + " -> ".join(path + [node]))
        if state.get(node) == 2:
            return
        state[node] = 1
        for nxt in edges[node]:
            visit(nxt, path + [node])
        state[node] = 2

    for node in edges:
        visit(node, [])


if __name__ == "__main__":
    seed = build()
    (SEEDS / "ncert-science.json").write_text(json.dumps(seed, indent=1, ensure_ascii=False) + "\n")
    concepts = [c for ch in seed["chapters"] for t in ch["topics"] for c in t["concepts"]]
    print(f"{len(seed['chapters'])} chapters, {sum(len(ch['topics']) for ch in seed['chapters'])} topics, "
          f"{len(concepts)} concepts, {sum(len(c['prerequisites']) for c in concepts)} prerequisite links")
