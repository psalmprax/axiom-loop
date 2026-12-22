"""Representation discovery with independent verification.

Small, exact tools for one idea: a problem can become easier in another mathematical
description, provided the change of description is checked independently. Nothing here is
part of the pinned loop, and nothing here authorizes a promotion. See docs/representation.md
for what each module implements, what was measured and what is not claimed.
"""
from .verdict import Verdict

__all__ = ["Verdict"]
