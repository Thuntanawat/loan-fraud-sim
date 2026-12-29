import os

import yaml

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.yaml")


def _unwrap(node):
    if isinstance(node, dict):
        if "value" in node and "basis" in node:
            return node["value"]
        return {k: _unwrap(v) for k, v in node.items()}
    return node


def _merge(base, override):
    """รวมค่าทับ: dict รวมทีละ key ส่วนค่าอื่นและ list แทนที่ทั้งก้อน"""
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def load_config(path=None, profile=None):
    """อ่าน config.yaml แล้วแกะ {value, basis, ...} ให้เหลือค่า; profile เช่น "v2" คือชุดค่าที่ทับค่าหลัก"""
    with open(path or DEFAULT_PATH, encoding="utf-8") as f:
        raw = _unwrap(yaml.safe_load(f))
    profiles = raw.pop("profiles", {})
    if profile is None:
        return raw
    if profile not in profiles:
        raise ValueError(f"ไม่มี profile {profile} ใน config (มี: {', '.join(profiles)})")
    chain = []
    while profile:   # profile ที่ต่อยอดจากอีกชุดระบุด้วย extends
        chain.append(profiles[profile])
        profile = profiles[profile].get("extends")
    for values in reversed(chain):
        _merge(raw, {k: v for k, v in values.items() if k != "extends"})
    return raw
