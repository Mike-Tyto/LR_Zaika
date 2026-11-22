from __future__ import annotations

import pandas as pd


def apply_filters(df: pd.DataFrame, s: dict) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()

    if s.get("years"):
        out = out[out["year"].isin(s["years"])]
    if s.get("attack_types"):
        out = out[out["attack_type"].isin(s["attack_types"])]
    if s.get("severities"):
        out = out[out["severity"].isin(s["severities"])]
    if s.get("attack_vectors"):
        out = out[out["attack_vector"].isin(s["attack_vectors"])]
    if s.get("sectors"):
        out = out[out["target_sector"].isin(s["sectors"])]
    if s.get("countries"):
        out = out[out["attacker_country"].isin(s["countries"])]

    lo = float(s.get("cvss_min", 0.0))
    hi = float(s.get("cvss_max", 10.0))
    out = out[(out["cvss_score"] >= lo) & (out["cvss_score"] <= hi)]

    if s.get("only_exploit_available"):
        out = out[out["exploit_available"].str.lower() == "yes"]
    if s.get("only_exploited_status"):
        out = out[out["status"].str.lower() == "exploited"]

    return out.reset_index(drop=True)


def humanize_filters(s: dict) -> str:
    parts: list[str] = []
    if s.get("years"):
        parts.append(f"годы: {sorted(s['years'])}")
    if s.get("attack_types"):
        parts.append(f"атаки: {', '.join(s['attack_types'])}")
    if s.get("severities"):
        parts.append(f"severity: {', '.join(s['severities'])}")
    if s.get("attack_vectors"):
        parts.append(f"вектор: {', '.join(s['attack_vectors'])}")
    parts.append(f"CVSS {s.get('cvss_min', 0):.1f}–{s.get('cvss_max', 10):.1f}")
    if s.get("sectors"):
        parts.append(f"сектор: {', '.join(s['sectors'])}")
    if s.get("countries"):
        parts.append(f"страны: {', '.join(s['countries'])}")
    if s.get("only_exploit_available"):
        parts.append("только exploit=Yes")
    if s.get("only_exploited_status"):
        parts.append("только Exploited")
    return " | ".join(parts) if parts else "фильтры не заданы"