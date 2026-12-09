"""Common outcomes for independent rule evaluation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Outcome:
    status: str
    detail: str


def check(passed, detail):
    return Outcome("PASS" if passed else "FAIL", detail)


def na(reason):
    return Outcome("NA", reason)
