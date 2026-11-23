"""Independent monotonic schedules and a serial appearance queue."""
from dataclasses import dataclass
import math
from .animations import entrance_span


@dataclass
class Appearance:
    index: int
    duration: float
    preview: bool = False
    age: float = 0.0
    test: bool = False
    temporary_title: str | None = None


class TestSequence:
    def __init__(self, styles, temporary_title=None, hold=3.0, gap=1.0):
        self.appearances = [Appearance(i, hold + 2 * entrance_span(i, styles[i]),
                                      preview=True, test=True,
                                      temporary_title=temporary_title if i == 1 else None)
                            for i in range(2)]
        self.stage = 0
        self.gap = gap
        self.gap_age = 0.0

    @property
    def active(self):
        return self.appearances[self.stage // 2] if self.stage in (0, 2) else None

    @property
    def finished(self):
        return self.stage >= 3

    def advance(self, dt):
        while dt > 0 and not self.finished:
            active = self.active
            remaining = active.duration - active.age if active else self.gap - self.gap_age
            step = min(dt, max(0.0, remaining))
            if active:
                active.age += step
            else:
                self.gap_age += step
            dt -= step
            if step >= remaining - 1e-9:
                self.stage += 1
            else:
                break


class Timeline:
    def __init__(self, intervals=(900.0, 2700.0), durations=(15.0, 20.0), gap=1.0, fade=0.6):
        self.intervals = list(intervals)
        self.durations = list(durations)
        self.gap = gap
        self.fade = fade
        self.state = 'stopped'
        self.elapsed = 0.0
        self.deadlines = list(intervals)
        self.queue = []
        self.active = None
        self.gap_left = 0.0
        self.last = None
        self.movie_title = ''
        self.up_next_enabled = True
        self.test_sequence = None
        # One-shot announcement at house-clock elapsed seconds (first-film end offset).
        self.announce_at_elapsed = None
        self.announce_fired = False

    @property
    def display_active(self):
        return self.test_sequence.active if self.test_sequence else self.active

    def start_test(self, styles):
        if self.test_sequence or self.queue or (self.active and not self.active.preview):
            return False
        self.active = None
        temporary = 'Example movie title.' if not self.movie_title.strip() else None
        self.test_sequence = TestSequence(styles, temporary)
        return True

    def set_up_next_enabled(self, enabled):
        self.up_next_enabled = enabled
        if not enabled:
            self.queue[:] = [index for index in self.queue if index != 1]
            if self.active and self.active.index == 1 and not self.active.preview:
                self.active = None
                self.gap_left = self.gap

    def configure_announce_before_end(self, runtime_minutes, before_end_minutes):
        """Schedule a single announcement relative to first-film runtime after Start."""
        from .lineup import announce_at_elapsed_minutes

        at = announce_at_elapsed_minutes(runtime_minutes, before_end_minutes)
        self.announce_at_elapsed = float(at * 60) if at is not None else None
        self.announce_fired = False

    def start(self):
        if self.state == 'stopped':
            self.elapsed = 0.0
            self.deadlines = list(self.intervals)
            self.announce_fired = False
            self.hide_all()
            self.state = 'running'

    def pause_resume(self):
        if self.state in ('running', 'paused'):
            self.state = 'paused' if self.state == 'running' else 'running'

    def reset(self):
        self.state = 'stopped'
        self.elapsed = 0.0
        self.deadlines = list(self.intervals)
        self.announce_fired = False
        self.hide_all()

    def set_interval(self, index, seconds):
        self.intervals[index] = seconds
        self.deadlines[index] = self.elapsed + seconds

    def hide_all(self):
        self.test_sequence = None
        self.active = None
        self.queue.clear()
        self.gap_left = 0.0

    def preview(self, index):
        # A preview never displaces a scheduled appearance or enters its queue.
        if self.test_sequence or self.queue or (self.active and not self.active.preview):
            return False
        if index == 1 and not self.movie_title.strip():
            return False
        self.active = Appearance(index, self.durations[index], preview=True)
        return True

    def advance(self, now):
        dt = 0.0 if self.last is None else max(0.0, now - self.last)
        self.last = now
        if self.state == 'running':
            self.elapsed += dt
        testing = self.test_sequence is not None
        if testing:
            self.test_sequence.advance(dt)
            if self.test_sequence.finished:
                self.test_sequence = None
                self.gap_left = self.gap
        can_animate = self.state != 'paused' or (self.active and self.active.preview)
        if can_animate and not testing:
            if self.active:
                self.active.age += dt
                if self.active.age >= self.active.duration:
                    self.active = None
                    self.gap_left = self.gap
            else:
                self.gap_left = max(0.0, self.gap_left - dt)
        due = []
        if self.state == 'running':
            one_shot_announce = self.announce_at_elapsed is not None
            for index in range(2):
                if index == 1 and one_shot_announce:
                    continue  # first-film end offset owns announcement scheduling
                if self.elapsed >= self.deadlines[index]:
                    due.append((self.deadlines[index], index))
                    # Keep the original cadence; collapse missed cycles after sleep.
                    missed = math.floor((self.elapsed - self.deadlines[index]) / self.intervals[index]) + 1
                    self.deadlines[index] += missed * self.intervals[index]
            if (
                one_shot_announce
                and not self.announce_fired
                and self.elapsed >= self.announce_at_elapsed
                and self.up_next_enabled
                and self.movie_title.strip()
            ):
                self.announce_fired = True
                due.append((self.announce_at_elapsed, 1))
            for _, index in sorted(due):
                if index == 1 and (not self.up_next_enabled or not self.movie_title.strip()):
                    continue
                if index not in self.queue:
                    self.queue.append(index)
            if self.queue and self.active and self.active.preview:
                self.active = None
                self.gap_left = 0.0
            if not self.test_sequence and not testing and not self.active and self.gap_left <= 0:
                while self.queue:
                    index = self.queue.pop(0)
                    if index == 1 and (not self.up_next_enabled or not self.movie_title.strip()):
                        continue
                    self.active = Appearance(index, self.durations[index])
                    break

    def remaining(self, index):
        return max(0.0, self.deadlines[index] - self.elapsed)

    def opacity_factor(self):
        if not self.active:
            return 0.0
        fade = min(self.fade, self.active.duration / 2)
        if fade <= 0:
            return 1.0
        amount = max(0.0, min(1.0, self.active.age / fade,
                              (self.active.duration - self.active.age) / fade))
        return amount * amount * (3 - 2 * amount)
