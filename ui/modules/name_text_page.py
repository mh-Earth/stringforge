"""Name & Text Generator page. Thin wrapper: the real interface is built generically from the
'name_text' generator's declared parameters (see ui/generic_generator_page.py)."""
from __future__ import annotations

from core.registry import GENERATORS
from ui.generic_generator_page import GenericGeneratorPage


class NameTextPage(GenericGeneratorPage):
    def __init__(self, db, parent=None):
        super().__init__(GENERATORS.require("name_text"), db, parent)
