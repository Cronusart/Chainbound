#!/usr/bin/env python3
"""Short 2v2 passive ablation on top of the snapshot species sim.

The species sim already models the seven pooled passives (patience, kindling,
ledger, status resistance, streamlined flow, parallel, uplink) and matches
the engine on those bodies. This script does not edit that file.

It does not model fee collector, low-AP surge, reactive ping, meme momentum,
conductive counter, spite, defensive reflex, or firewall passive, because the
species sim does not either. Those are scored with closed-form checks in the
check script, not with a fake fight.

Usage:
  python3 passives_v3_sim.py [SNAPSHOT] [trials]
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

SNAP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    "/tmp/cb_analysis/chainbound_combat_snapshot_20261028_1818_89b9"
)
TRIALS = int(sys.argv[2]) if len(sys.argv) > 2 else 8
OUT = Path("/opt/cursor/artifacts/passives_v3_sim_out.json")
SIM_PATH = SNAP / "Docs/Combat/Design/species_balance_v1_sim.py"


def load_sim():
    spec = importlib.util.spec_from_file_location("species_balance_v1_sim", SIM_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def mean(rates: dict) -> float:
    return sum(rates.values()) / len(rates) if rates else 0.0


def main() -> int:
    sim = load_sim()
    world, _priced, _ref, loadouts, table, _meta = sim.prepare(SNAP)
    ids = sorted(table)
    base = sim.round_robin(world, table, TRIALS, seed=20261029, copies=2, policy="threat")

    def strip(passive_id):
        def mutate(spec, kit, passive):
            kept = [p for p in passive if p != passive_id]
            return spec, kit, kept, {}
        return mutate

    strips = {}
    owners = {
        "uplink": "validape",
        "kindling": "cinislug",
        "streamlined_flow": "humpacked",
        "parallel_passive": "crackett",
        "immutable_ledger": "blockwyrm",
        "patience_passive": "hopoch",
        "status_resistance": "hopoch",
    }
    for pid, sid in owners.items():
        rates = sim.resim_species(world, table, ids, sid, TRIALS, 20261029, 2, "threat", strip(pid))
        strips[pid] = {
            "species": sid,
            "with_passive": round(base["rates"][sid], 4),
            "without": round(mean(rates), 4),
            "delta_points": round((base["rates"][sid] - mean(rates)) * 100, 2),
            "loadout": loadouts[sid],
        }

    cap_rates = sim.resim_species(
        world, table, ids, "hopoch", TRIALS, 20261029, 2, "threat",
        lambda spec, kit, passive: (spec, kit, passive, {"patience_cap": 2}),
    )
    cap = {
        "with_cap_6": round(base["rates"]["hopoch"], 4),
        "with_cap_2": round(mean(cap_rates), 4),
        "delta_points": round((mean(cap_rates) - base["rates"]["hopoch"]) * 100, 2),
    }

    # One-sided note: round_robin rates are the species' mean over the other 17.
    ranking = sorted(strips.items(), key=lambda kv: -kv[1]["delta_points"])
    payload = {
        "trials": TRIALS,
        "pairs": len(base["cells"]),
        "note": (
            "Delta is this species' 2v2 win rate with the passive minus the same "
            "fights with that passive removed from this species only. Opponents keep theirs. "
            "Positive means the passive was adding win rate. Trials per pair are small on purpose."
        ),
        "field": {sid: round(base["rates"][sid], 4) for sid in ids},
        "strips": strips,
        "rank_by_delta": [pid for pid, _ in ranking],
        "patience_cap2": cap,
        "diverges": [
            "species_balance_v1_sim.py hardcodes its pricer at /tmp/species_balance/round22/. This run symlinks that path at the snapshot's projected_meta_2v2_sim.py and round 22's power_core.py.",
            "The species sim does not run fee collector, low-AP surge, reactive ping, precision focus, meme momentum, conductive counter, spite, defensive reflex, or firewall passive. Those passives are not in a learned loadout, so the robin does not need them.",
            "add_stage refuses a positive stage while CipherLocked. Utility ChangeStage does that in the engine. The passive stageChanges path (desperation_surge, gecko_guard) does not. Neither id is in a learned loadout.",
        ],
    }
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"TRIALS {TRIALS} PAIRS {len(base['cells'])}")
    for pid, row in ranking:
        print(f"STRIP {pid} {row['species']} with={row['with_passive']:.3f} without={row['without']:.3f} delta={row['delta_points']:+.2f}")
    print(f"CAP2 hopoch {cap['with_cap_6']:.3f} -> {cap['with_cap_2']:.3f} delta={cap['delta_points']:+.2f}")
    print(f"OUT {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
