"""Load the trace, code and branch locations from the same demo catalog."""

import json
from pathlib import Path

from demo_functions import FUNCTIONS
from demo_sites import BRANCH_SITES


def load_catalog(path):
    path = Path(path).resolve()
    catalog = json.loads(path.read_text(encoding="utf-8"))
    examples = {}
    for key, entry in catalog["examples"].items():
        example = entry["id"]
        variants = []
        for phase in ("before", "after"):
            version = entry[phase]
            variants.append((
                path.parent / version["trace"],
                version["conditionals"],
                version["jumps"],
                version["expected_misses"],
            ))
            if "source" in version:
                source = version["source"]
                FUNCTIONS[example, phase] = tuple(
                    (path.parent / source[language]).read_text(encoding="utf-8").rstrip()
                    for language in ("c", "assembly")
                )
                sites = {}
                for pc, site in version["sites"].items():
                    sites[int(pc, 16)] = (
                        site["id"], site["c_line"], site["assembly_line"], site["meaning"]
                    )
                BRANCH_SITES[example, phase] = sites
        examples[key] = (example, entry["name"], *variants)
    return examples, catalog.get("sensor_comparison")
