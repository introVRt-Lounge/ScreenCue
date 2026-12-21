"""URL ripple intensity while the Plex credits logo is held."""
from __future__ import annotations

import math

DEFAULT_INTERVAL_S = 30.0
DEFAULT_PULSE_S = 1.4


def pulse_intensity(
    hold_age_seconds: float,
    *,
    interval_s: float = DEFAULT_INTERVAL_S,
    pulse_s: float = DEFAULT_PULSE_S,
) -> float:
    """Return 0..1 pulse strength for a credits-hold age.

    Pulses at hold start and every ``interval_s`` thereafter. Each pulse is a
    smooth rise/fall over ``pulse_s`` seconds (quiet during the film body).
    """
    if hold_age_seconds < 0 or interval_s <= 0 or pulse_s <= 0:
        return 0.0
    phase = hold_age_seconds % interval_s
    if phase > pulse_s:
        return 0.0
    # Smooth sine hump 0→1→0 across the pulse window.
    return math.sin(math.pi * (phase / pulse_s))
