"""
Minimal shim for running Pydantic v1 on Python 3.13.

Python 3.13 changed ForwardRef._evaluate to require the keyword-only argument
``recursive_guard``. Pydantic v1 calls it positionally, which raises:
TypeError: ForwardRef._evaluate() missing 1 required keyword-only argument: 'recursive_guard'

We patch pydantic.typing.evaluate_forwardref to call the new signature.
"""

import typing
import pydantic.typing as pt


def _evaluate_forwardref(type_, globalns, localns):
    # mimic pydantic.typing.update_field_forward_refs behavior but pass the keyword
    return typing.ForwardRef._evaluate(type_, globalns, localns, recursive_guard=set())


# apply patch once
pt.evaluate_forwardref = _evaluate_forwardref

