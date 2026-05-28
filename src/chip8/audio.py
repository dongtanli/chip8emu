import struct

import pygame

from chip8.contracts import AUDIO_BUFFER_FRAMES, AUDIO_SAMPLE_RATE

_SAMPLE_RATE = AUDIO_SAMPLE_RATE
_FREQ = 1000
_NUM_SAMPLES = 4400
_PERIOD_SAMPLES = 44
_HALF_PERIOD = 22

pygame.mixer.init(frequency=_SAMPLE_RATE, size=-16, channels=1, buffer=AUDIO_BUFFER_FRAMES)


def _generate_beep() -> pygame.mixer.Sound:
    samples: list[int] = []
    for i in range(_NUM_SAMPLES):
        if (i % _PERIOD_SAMPLES) < _HALF_PERIOD:
            samples.append(32767)
        else:
            samples.append(-32768)
    packed = struct.pack(f"<{_NUM_SAMPLES}h", *samples)
    return pygame.mixer.Sound(buffer=packed)


_sound = _generate_beep()
_playing = False


def update(sound_timer: int) -> None:
    global _playing
    if sound_timer > 0 and not _playing:
        _sound.play(-1)
        _playing = True
    elif sound_timer == 0 and _playing:
        _sound.stop()
        _playing = False
