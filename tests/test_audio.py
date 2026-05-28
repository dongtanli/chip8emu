import struct
import sys
from unittest.mock import MagicMock

mock_pygame = MagicMock()
sys.modules["pygame"] = mock_pygame
sys.modules["pygame.mixer"] = mock_pygame.mixer

import chip8.audio  # noqa: E402
from chip8.audio import _sound, update  # noqa: E402


def _reset() -> None:
    _sound.reset_mock()
    chip8.audio._playing = False


def test_sound_pre_generated_at_import() -> None:
    assert _sound is not None
    mock_pygame.mixer.init.assert_called_once()
    mock_pygame.mixer.init.assert_called_with(frequency=44100, size=-16, channels=1, buffer=2)
    mock_pygame.mixer.Sound.assert_called_once()


def test_update_starts_beep() -> None:
    _reset()

    update(5)

    _sound.play.assert_called_once_with(-1)
    assert chip8.audio._playing is True


def test_update_no_redundant_play() -> None:
    _reset()

    update(5)
    update(5)

    assert _sound.play.call_count == 1


def test_update_stops_beep() -> None:
    _reset()
    chip8.audio._playing = True

    update(0)

    _sound.stop.assert_called_once()
    assert chip8.audio._playing is False


def test_update_no_redundant_stop() -> None:
    _reset()
    chip8.audio._playing = True

    update(0)
    update(0)

    assert _sound.stop.call_count == 1


def test_update_full_cycle() -> None:
    _reset()

    update(3)
    assert _sound.play.call_count == 1
    assert chip8.audio._playing is True

    update(0)
    assert _sound.stop.call_count == 1
    assert chip8.audio._playing is False

    update(2)
    assert _sound.play.call_count == 2
    assert chip8.audio._playing is True


def test_update_negative_timer_noop() -> None:
    _reset()

    update(-1)

    _sound.play.assert_not_called()
    assert chip8.audio._playing is False


def test_generate_beep_waveform() -> None:
    buffer_arg = mock_pygame.mixer.Sound.call_args.kwargs["buffer"]

    samples = struct.unpack("<4400h", buffer_arg)
    assert len(samples) == 4400

    for i in range(4400):
        if (i % 44) < 22:
            assert samples[i] == 32767, f"sample[{i}] expected 32767, got {samples[i]}"
        else:
            assert samples[i] == -32768, f"sample[{i}] expected -32768, got {samples[i]}"


def test_generate_beep_100_periods() -> None:
    buffer_arg = mock_pygame.mixer.Sound.call_args.kwargs["buffer"]

    samples = struct.unpack("<4400h", buffer_arg)

    transitions = 0
    for i in range(1, len(samples)):
        if samples[i] != samples[i - 1]:
            transitions += 1

    assert transitions == 199
