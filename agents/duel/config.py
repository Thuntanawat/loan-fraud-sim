"""Defaults. Values marked GUESS are assumptions to be confirmed by the owner."""
import copy
import json

DEFAULTS = {
    "seed": 20261228,
    "learn_from": "",                 # learned.json or checkpoint.json of an earlier run: its agents carry on here
    "environment": "auto",            # auto | loansim | standin
    "world": "v3",                    # loansim only: v4 = v3 where every forged document leaves a trace, v3 = v2_1 with an economy that moves and loans that are repaid or not
                                      # (v3_normal, v3_current, v3_recession hold one phase), v1 = first ten fraud types, v2 = patterns across applications too,
                                      # v2_1 = v2 with two giveaways of the simulator removed
    "honest_share": 0.7,              # GUESS: share of traffic that is honest
    "max_attempts_per_campaign": 0,   # 0 = the customer retries until approved
    "audit_delay_cases": 200,         # GUESS: truth is learnt this many cases later
    "audit_rate_approved": 1.0,       # GUESS: approved loans always reveal the truth later
    "audit_rate_rejected": 0.3,       # GUESS: only some rejected cases are investigated
    "loan_watch_months": 6,           # GUESS: a loan that has held this long counts as good
    "customer": {
        "kind": "motivated",          # motivated (inventive, plus economic pressure) | inventive (version 2) | basic (version 1)
        "fraud_types": "all",         # all | original (the first ten, without tactics)
        "novelty_prize": 0.3,         # extra points the first time a combination gets through
        "archive": 600,               # combinations remembered
        "learning_rate": 0.08,
        "entropy": 0.02,
        "explore": 0.05,
        # Reward in points. Learning uses points / (reward_approved + reward_illicit), so only the proportions matter.
        "reward_approved": 1.0,       # for every fraud that gets approved
        "reward_illicit": 1.0,        # times the share of the money the truth would not have earned
        "reward_size": 1.0,           # for the size of the illicit money, on a log scale up to the next line
        "size_full_thb": 1000000,     # GUESS
        "attempt_cost": 0.05,         # GUESS: small loss for every failed attempt
        "adapt_strength": 1.0,
        "motive": {                   # all GUESSES: no source gives these sizes. Pressure runs from 0 to 1
            "squeeze_full": 0.20,     # living costs this far ahead of income count as full squeeze
            "squeeze_weight": 0.6,
            "recession_weight": 0.4,
            "more_fraud": 0.5,        # at full pressure this much more of the traffic is fraud
            "in_need_share": 0.5,     # at full pressure this share of campaigns is run by ordinary people in need
            "money_matters": 1.0,     # at full pressure the illicit money counts this much more
            "refusals_to_despair": 4, # refusals in a row until a customer at full pressure is fully desperate
            "less_deterred": 0.8,     # at full pressure a refusal costs this much less
        },
    },
    "officer": {
        "kind": "prudent",            # prudent (version 5) | preventive (version 4) | rewarded (version 3) | rules (version 2) | score (version 1)
        # Reward in points, paid when an audit reveals the truth.
        "reward_blocked": 1.0,        # for every fraud refused
        "cost_honest_refused": 0.5,   # GUESS: for every eligible honest applicant refused as a suspect
        "cost_per_1000_thb_checks": 0.02,   # GUESS
        "policy_rate": 0.02,          # learning rate of the reward-driven choice of checks
        "first_checks": ["identity_check"],  # version 4: made on every case, on top of the mandatory ones
        "hold_for_branches": False,   # version 4: no approval before the last round. Tried and left off: see README
        "know_people": True,          # version 4: tells a returning customer from one who applies everywhere at once
        "trees": 80,                  # version 4: trees added to the linear score; 0 = none
        "trees_depth": 4,
        "trees_every": 1000,          # audits between two rounds of growing them
        "trees_memory": 6000,         # audited cases they are grown on
        # Version 5: loans that will not be repaid.
        "reward_default_avoided": 1.0,
        "cost_good_payer_refused": 0.25,  # GUESS: profit on a good loan against the loss on a bad one
        "max_good_payers_refused": 0.10,  # GUESS: share of good payers it may turn away for this reason
        "probe_rate": 0.05,           # GUESS: share of such refusals approved after all, to go on learning
        "loans_before_refusing": 600,
        "trees_every_loans": 1000,
        "rules_every": 250,           # audits between two looks for new rules
        "rule_memory": 3000,          # audited approved loans searched for patterns
        "rule_conditions": 3,         # conditions in one rule, so that people can read it
        "rule_min_cases": 6,          # GUESS: proof needed, both to propose a rule and on trial
        "rule_min_precision": 0.4,    # GUESS: at least this share of what a rule stops must be fraud
        "rule_max_false_alarm": 0.005,     # GUESS: eligible honest applicants one rule may refuse
        "rules_false_alarm_budget": 0.02,  # GUESS: the same for all rules together, inside the total above
        "rule_trial_max": 3000,       # audited cases after which an unproven rule is dropped
        "rule_forget": 0.98,
        "rules_on_trial": 12,
        "rules_max": 60,
        "rule_extra_checks": 1,       # GUESS: one more check when a rule demands it
        "margin_share": 0.1,          # GUESS: profit lost by refusing a good loan, share of the amount
        "recent_applications": 1000,
        "learning_rate": 0.08,
        "l2": 1e-5,
        "max_extra_checks": 3,        # GUESS: checks per case on top of the mandatory ones
        "extra_round_cost": 100,      # GUESS: THB lost by keeping an applicant waiting one more day
        "loss_share": 0.5,            # GUESS: part of a fraudulent loan that is lost
        "explore": 0.08,
        "max_false_alarm_rate": 0.10,   # stricter setting, 5% before; easy to change back. GUESS: eligible honest applicants refused as suspected fraud
        "buffer": 3000,
        "threshold_every": 200,
    },
    "limits": {
        "max_cost_usd_per_day": 0.0,  # paid model calls; 0 = no paid call is allowed
        "max_cost_usd_total": 0.0,
        "max_cases": 0,               # 0 = no limit
        "max_cases_per_second": 2,    # keeps the server load low; 0 = full speed
        "max_disk_mb": 10240,         # above this, cases are no longer recorded (the duel goes on)
    },
    "exam_every": 5000,               # cases between two exams of the officer, same questions every time; 0 = none
    "exam_cases": 4000,
    "window_cases": 1000,             # one point on the charts
    "checkpoint_every": 1000,
    "record_share": 0.05,             # only for jsonl: share of cases saved. The knowledge database has its own shares
    "record_to": "auto",              # auto | knowledge | jsonl
}


def merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in extra.items():
        if k not in out:
            raise ValueError(f"unknown config key: {k}")
        if isinstance(out[k], dict):
            if not isinstance(v, dict):
                raise ValueError(f"config key {k} must be an object")
            out[k] = merge(out[k], v)
        else:
            out[k] = v
    return out


def load(path=None):
    if not path:
        return copy.deepcopy(DEFAULTS)
    with open(path, encoding="utf-8") as f:
        return merge(DEFAULTS, json.load(f))
