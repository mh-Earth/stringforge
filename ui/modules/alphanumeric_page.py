"""Alphanumeric Generator page. Thin wrapper: the real interface is built generically from the
'alphanumeric' generator's declared parameters (see ui/generic_generator_page.py)."""
from __future__ import annotations

from core.registry import GENERATORS
from ui.generic_generator_page import GenericGeneratorPage


class AlphanumericPage(GenericGeneratorPage):
    def __init__(self, db, parent=None):
        super().__init__(GENERATORS.require("alphanumeric"), db, parent)
