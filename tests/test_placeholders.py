from dms.placeholders import PlaceholderProvider


def test_placeholder_keys_present():
    provider = PlaceholderProvider()
    values = provider.values()
    keys = {"temp_c", "temp_f", "humidity_pct", "pressure_hpa", "pitch_deg", "roll_deg", "yaw_deg"}
    assert keys.issubset(values.keys())


def test_apply_replaces_tokens():
    provider = PlaceholderProvider()
    out = provider.apply("Temp {temp_c}F")
    assert "{temp_c}" not in out
