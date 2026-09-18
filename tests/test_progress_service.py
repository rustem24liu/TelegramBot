from bot.services.progress_service import calculate_level, format_progress_bar, LEVEL_THRESHOLDS, LEVEL_NAMES


def test_zero_xp_is_level_zero():
    level, name, xp_in_level, xp_for_next = calculate_level(0)
    assert level == 0
    assert name == LEVEL_NAMES[0]
    assert xp_in_level == 0
    assert xp_for_next == LEVEL_THRESHOLDS[1]


def test_xp_just_below_threshold_stays_in_lower_level():
    level, _, _, _ = calculate_level(LEVEL_THRESHOLDS[1] - 1)
    assert level == 0


def test_xp_at_threshold_advances_level():
    level, _, xp_in_level, _ = calculate_level(LEVEL_THRESHOLDS[1])
    assert level == 1
    assert xp_in_level == 0


def test_xp_beyond_max_threshold_clamps_to_last_level():
    level, name, xp_in_level, xp_for_next = calculate_level(LEVEL_THRESHOLDS[-1] + 5000)
    assert level == len(LEVEL_NAMES) - 1
    assert name == LEVEL_NAMES[-1]
    # progress bar must never overflow past 100% even beyond the last threshold
    assert xp_in_level < xp_for_next


def test_format_progress_bar_zero_total_does_not_divide_by_zero():
    assert format_progress_bar(0, 0) == "[" + "░" * 10 + "]"


def test_format_progress_bar_half_filled():
    bar = format_progress_bar(25, 50, length=10)
    assert bar.count("█") == 5
    assert bar.count("░") == 5
