"""Gentle reversible animation curves, independent of saved placement and opacity."""
from dataclasses import dataclass

STYLES = ('Fade', 'Slide + fade', 'None')


def entrance_span(index, style):
    return 0.0 if style == 'None' else (0.75 if index == 1 else 0.6)


def smooth(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


@dataclass(frozen=True)
class Frame:
    heading: float
    body: float
    heading_offset: tuple
    body_offset: tuple


def animation_frame(index, style, age, duration):
    if style == 'None':
        return Frame(1.0, 1.0, (0.0, 0.0), (0.0, 0.0))
    delay = min(0.15, duration * 0.15) if index == 1 else 0.0
    span = min(0.6, max(0.001, (duration - 2 * delay) / 2))
    heading = min(smooth(age / span), smooth((duration - age) / span))
    body = min(smooth((age - delay) / span), smooth((duration - age - delay) / span)) if index == 1 else heading
    def offset(alpha):
        if style != 'Slide + fade':
            return (0.0, 0.0)
        return (-14.0 * (1 - alpha), 0.0) if index == 1 else (0.0, 10.0 * (1 - alpha))
    return Frame(heading, body, offset(heading), offset(body))
