"""Central version constants. Bump these in one place."""

APP_NAME = "STRINGFORGE"
APP_TAGLINE = "ENGINEER YOUR STRINGS."
APP_VERSION = "1.0.0"

# Schema versions of persisted/shared formats (see docs/DEVELOPER_GUIDE.md, "Compatibility").
PATTERN_SCHEMA_VERSION = 1       # pattern JSON files / packs
TEMPLATE_FILE_SCHEMA_VERSION = 1  # exported preset ("template") files
PLUGIN_API_VERSION = 1           # contract between app and plugins


def parse_version(text: str) -> tuple:
    """Parse '1.2.3' (ignoring any suffix such as '-beta') into a comparable tuple."""
    parts = []
    for chunk in str(text).strip().split("."):
        digits = ""
        for ch in chunk:
            if ch.isdigit():
                digits += ch
            else:
                break
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)
