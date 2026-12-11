"""Limited, conservative reminders; not a validated triage protocol."""
from math import isfinite

POLICY_VERSION = "illustrative-0.1"
DISCLAIMER = (
    "Research prototype, not a diagnosis or validated triage tool. "
    "Contact a veterinarian for individual assessment; absence of alerts does not mean waiting is safe. "
    "If seriously ill, seek immediate veterinary care."
)
RULES = {
    "collapse": "Reported collapse",
    "breathing_difficulty": "Reported difficulty breathing",
    "seizure": "Reported seizure",
    "severe_lethargy": "Reported severe lethargy",
    "severe_pain": "Reported severe pain",
    "staggering": "Reported staggering or difficulty walking",
    "unable_to_stand": "Reported inability to stand",
}
DURATIONS = {"no_food_hours": "No food reported for at least 24 hours",
             "no_water_hours": "No water reported for at least 24 hours"}


def number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        valid = isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(f"{name} must be a finite number")
    return value


def required_text(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be nonempty text")
    return value


def build_handoff(case):
    if not isinstance(case, dict) or case.get("species") != "dog":
        raise ValueError("Only structured dog cases are supported")
    observations = case.get("observations", {})
    if not isinstance(observations, dict):
        raise ValueError("observations must be an object")
    unknown_keys = observations.keys() - RULES.keys() - DURATIONS.keys()
    if unknown_keys:
        raise ValueError("Unknown observation keys; structured review required")
    alerts, unknown = [], []
    for key, message in RULES.items():
        value = observations.get(key)
        if value is None:
            unknown.append(key)
        elif type(value) is not bool:
            raise ValueError(f"{key} must be true, false or null")
        elif value:
            alerts.append({"rule": key, "message": message, "source": "S01"})
    for key, message in DURATIONS.items():
        value = observations.get(key)
        if value is None:
            unknown.append(key)
        else:
            number(value, key)
            if value < 0:
                raise ValueError(f"{key} must not be negative")
            if value >= 24:
                alerts.append({"rule": key, "message": message, "source": "S01"})
    labs = case.get("labs", [])
    if not isinstance(labs, list):
        raise ValueError("labs must be an array")
    results = []
    for row in labs:
        if not isinstance(row, dict):
            raise ValueError("Each lab must be an object")
        fields = {k: required_text(row, k) for k in ("analyte", "unit", "observed_at", "source")}
        v = number(row.get("value"), "value")
        low, high = row.get("low"), row.get("high")
        if low is not None:
            number(low, "low")
        if high is not None:
            number(high, "high")
        if low is not None and high is not None and low > high:
            raise ValueError("Reference range inverted")
        flag = "range_unknown"
        if low is not None and high is not None:
            flag = "below" if v < low else "above" if v > high else "within_reported_interval"
        results.append({**fields, "value": v, "low": low, "high": high, "flag": flag,
                        "verification": "user_supplied_unverified"})
    return {
        "policy_version": POLICY_VERSION, "disclaimer": DISCLAIMER,
        "next_step": ("Seek immediate veterinary assessment." if alerts else
                      "Contact a veterinarian for individual assessment; this tool cannot assess urgency completely."),
        "alerts": alerts, "unknown_observations": unknown,
        "reported_observations": dict(observations), "laboratory_observations": results,
        "limitations": ["Observations are not clinically verified.",
                        "Reference-range flags are not diagnoses.",
                        "Rules are incomplete and have not undergone clinical validation."],
    }
