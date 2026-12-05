"""Names and defaults for every user-adjustable application setting (stored via
DatabaseManager.get_setting/set_setting). Centralized so Settings, the generation
pages, and startup wiring all agree on the same keys and defaults.
"""
from __future__ import annotations

# -- Phone Number Format Generator ------------------------------------------------
PHONE_MAX_OUTPUT_KEY = "phone_max_output"
PHONE_DEFAULT_MAX_OUTPUT = 100_000           # see core/phone_generator.py
PHONE_ABSOLUTE_MAX_OUTPUT = 1_000_000

# -- Large-result safety guard -----------------------------------------------------
# Above this many estimated results (or when the size can't be estimated up front),
# a generation run is streamed straight to a file instead of being held in memory,
# with only a small head/tail sample kept on screen. See ui/guarded_generation.py.
LARGE_RESULT_THRESHOLD_KEY = "large_result_threshold"
DEFAULT_LARGE_RESULT_THRESHOLD = 50_000
MIN_LARGE_RESULT_THRESHOLD = 1_000
MAX_LARGE_RESULT_THRESHOLD = 5_000_000

# How many results to keep at the start and at the end of a streamed-to-file run for
# the on-screen preview.
PREVIEW_SAMPLE_SIZE_KEY = "preview_sample_size"
DEFAULT_PREVIEW_SAMPLE_SIZE = 100
MIN_PREVIEW_SAMPLE_SIZE = 10
MAX_PREVIEW_SAMPLE_SIZE = 5_000


def get_large_result_threshold(db) -> int:
    return int(db.get_setting(LARGE_RESULT_THRESHOLD_KEY, DEFAULT_LARGE_RESULT_THRESHOLD))


def get_preview_sample_size(db) -> int:
    return int(db.get_setting(PREVIEW_SAMPLE_SIZE_KEY, DEFAULT_PREVIEW_SAMPLE_SIZE))
