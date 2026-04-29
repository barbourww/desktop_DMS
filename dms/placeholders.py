from __future__ import annotations
from typing import Dict, Callable
import sys

# Sense HAT is usually installed system-wide via apt (python3-sense-hat + python3-rtimulib).
# In a venv without system-site-packages, add the dist-packages path and retry import.
try:
    from sense_hat import SenseHat  # type: ignore
except Exception:  # pragma: no cover - hardware not available in CI
    try:
        sys.path.append("/usr/lib/python3/dist-packages")
        from sense_hat import SenseHat  # type: ignore
    except Exception:  # pragma: no cover
        SenseHat = None  # type: ignore


class PlaceholderProvider:
    def __init__(self):
        self._sense = SenseHat() if SenseHat else None

    def _safe_read(self, reader: Callable[[], float], fallback: str = "N/A") -> str:
        try:
            return f"{reader():.1f}"
        except Exception:
            return fallback

    def values(self) -> Dict[str, str]:
        if not self._sense:
            return {
                "temp_c": "N/A",
                "temp_f": "N/A",
                "humidity_pct": "N/A",
                "pressure_hpa": "N/A",
                "pitch_deg": "N/A",
                "roll_deg": "N/A",
                "yaw_deg": "N/A",
            }

        orientation = self._sense.get_orientation_degrees()
        temp_c = self._safe_read(lambda: self._sense.get_temperature())
        temp_f = self._safe_read(lambda: self._sense.get_temperature() * 9 / 5 + 32)
        humidity = self._safe_read(lambda: self._sense.get_humidity())
        pressure = self._safe_read(lambda: self._sense.get_pressure())

        return {
            "temp_c": temp_c,
            "temp_f": temp_f,
            "humidity_pct": humidity,
            "pressure_hpa": pressure,
            "pitch_deg": f"{orientation.get('pitch', 0):.1f}",
            "roll_deg": f"{orientation.get('roll', 0):.1f}",
            "yaw_deg": f"{orientation.get('yaw', 0):.1f}",
        }

    def apply(self, text: str) -> str:
        vals = self.values()
        result = text
        for key, value in vals.items():
            result = result.replace(f"{{{key}}}", value)
        return result


__all__ = ["PlaceholderProvider"]
