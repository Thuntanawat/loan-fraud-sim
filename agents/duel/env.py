"""The four calls the agents need from a simulated lender.

    honest(rng)                        -> [Case]
    fraud(plan, strategy_id, rng)      -> [Case]   (two cases for double_pledge)
    check(case, check_type, round, rng)-> verification record
    assess(application, verifications) -> metrics, policy_failures, signals, adverse, missing_documents
    supply(case, doc_types, rng)       -> documents the applicant hands in later

plus three that use the truth and serve scoring only, never the officer:
eligible(case), entitled_amount(case), dump()/restore(state).

Optional: economy() -> {"phase", "income_index", "cost_index", "recession"}, public knowledge that sets the
customer's motive. Without it times are normal.

A Case keeps the officer's view (`app`) apart from the hidden `truth`.
Officers are only ever given `case.app` and verification records.
Every call takes its own seeded `rng`, so a restarted run replays exactly.
"""
from dataclasses import dataclass

FRAUD_TYPES = [
    "income_inflation", "occupation_fabrication", "document_forgery",
    "collateral_overvaluation", "condition_misrepresentation", "double_pledge",
    "ownership_fraud", "identity_misuse", "nominee_borrower", "debt_concealment",
]
COLLATERAL = ["motorcycle", "car", "pickup", "truck_10w", "farm_vehicle", "land", "housing"]
VEHICLES = COLLATERAL[:5]
CHECKS = ["credit_bureau", "internal_duplicate_search", "registry_lookup", "identity_check",
          "employer_callback", "income_crosscheck", "second_appraisal", "field_visit"]


# Lenders also state `fraud_types` (names a plan may use) and `tactics` (name -> options, the first one
# meaning "nothing special"); a plan carries its choices in plan["tactics"].
@dataclass
class Case:
    app: dict
    truth: dict


def make_env(name, seed, world="v2_1"):
    if name in ("auto", "loansim"):
        try:
            from .loansim_env import LoansimEnv
            return LoansimEnv(seed, world)
        except ImportError:
            if name == "loansim":
                raise
    from .standin import StandinEnv
    return StandinEnv(seed)
