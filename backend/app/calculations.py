"""Exact, pure attendance math. Targets are percentages, e.g. 75 = 75%."""
from __future__ import annotations
from decimal import Decimal
from fractions import Fraction
from math import ceil, floor


def target_fraction(percent: Decimal) -> Fraction:
    if not Decimal('0') < percent <= Decimal('100'):
        raise ValueError('target_percent must be greater than 0 and at most 100')
    return Fraction(percent) / 100


def summarize(attended: int, total: int, target_percent: Decimal) -> dict:
    if attended < 0 or total < 0 or attended > total:
        raise ValueError('Require 0 <= attended <= total')
    target = target_fraction(target_percent)
    current = Fraction(attended, total) if total else None
    meets = current is not None and current >= target

    # Given A/T, attending n new classes yields (A+n)/(T+n) >= q.
    # Exact result: n >= (q*T - A)/(1-q), if 0<q<1.
    needed = None
    if total == 0:
        needed = 1
    elif meets:
        needed = 0
    elif target < 1:
        needed = max(0, ceil((target * total - attended) / (1 - target)))
    # For a 100% target, no finite number of extra attended classes can
    # repair an existing missed lecture. For empty totals, first attended
    # lecture establishes 100%, so 1 is sufficient.

    # Missing m upcoming conducted classes yields A/(T+m) >= q.
    safe_misses = max(0, floor(Fraction(attended, 1) / target - total)) if meets else 0

    # If no classes have been conducted, attendance is undefined, not 0%.
    return {
        'attended': attended,
        'total': total,
        'missed': total - attended,
        'target_percent': float(target_percent),
        'current_percent': round(100 * attended / total, 4) if total else None,
        'meets_target': meets if total else None,
        'classes_needed_to_target': needed,
        'safe_consecutive_misses': safe_misses,
        'remaining_to_100_percent_possible': attended == total,
    }


def project(attended: int, total: int, target_percent: Decimal, future_attended: int, future_missed: int) -> dict:
    if future_attended < 0 or future_missed < 0:
        raise ValueError('Future class counts must be nonnegative')
    result = summarize(attended + future_attended, total + future_attended + future_missed, target_percent)
    return {
        'future_attended': future_attended,
        'future_missed': future_missed,
        'projected': result,
    }
