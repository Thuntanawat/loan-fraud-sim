"""Fill in falsification details for rounds stored before they existed, using the simulator's own classifier."""
import json
import sys
from pathlib import Path

SIMULATION = Path(__file__).resolve().parents[2] / "simulation"


def config_of(stored, load_config):
    """The simulator config a run used: run.json carries it, agent runs name the world they played in."""
    if "config" in stored:
        return stored["config"]
    if "world" in stored:
        return load_config(profile=None if stored["world"] == "v1" else stored["world"])
    return None


def describe_db(db):
    if str(SIMULATION) not in sys.path:
        sys.path.append(str(SIMULATION))
    from loansim import load_config
    from loansim.falsification import describe_falsification

    done = {}
    for run in db.query("SELECT run_id, config_json FROM run LEFT JOIN truth_run_config USING (run_id)"):
        cfg = config_of(json.loads(run["config_json"] or "{}"), load_config)
        if cfg is None:
            done[run["run_id"]] = "skipped: simulator config unknown"
            continue
        done[run["run_id"]] = db.describe_missing(run["run_id"], lambda case: describe_falsification(
            case["application"], case["truth"], case["verifications"], cfg, case["documents_added"]))
    return done
