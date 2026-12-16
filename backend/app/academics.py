"""Credit-weighted grades and assessment marks; no institution grading assumptions."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING


def weighted_gpa(courses, scale: Decimal) -> dict:
    credits = sum((c.credits for c in courses), Decimal('0'))
    if credits <= 0:
        raise ValueError('At least one positive-credit course is required')
    for c in courses:
        if c.grade_point > scale:
            raise ValueError('grade_point exceeds selected grading scale')
    points = sum((c.credits * c.grade_point for c in courses), Decimal('0'))
    exact = points / credits
    return {'gpa': float(exact.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)),
            'total_credits': float(credits), 'weighted_grade_points': float(points),
            'scale': float(scale)}


def target_future_gpa(current_gpa: Decimal, completed_credits: Decimal,
                      future_credits: Decimal, target_cgpa: Decimal, scale: Decimal) -> dict:
    # (current GPA*C + next GPA*F)/(C+F) >= target
    needed = (target_cgpa * (completed_credits + future_credits) - current_gpa * completed_credits) / future_credits
    return {
        'minimum_future_gpa': float(max(Decimal('0'), needed).quantize(Decimal('0.0001'), rounding=ROUND_CEILING)),
        'mathematically_feasible': needed <= scale,
        'exact_required_gpa': str(needed),
        'scale': float(scale),
    }


def marks_total(items) -> dict:
    # Each assessment's weight is percentage of final result; marks are normalized to 0..100.
    allocated_weight = sum((i.weight_percent for i in items), Decimal('0'))
    if allocated_weight > 100:
        raise ValueError('Total assessment weight cannot exceed 100%')
    earned = sum((i.obtained / i.maximum * i.weight_percent for i in items), Decimal('0'))
    return {
        'earned_percentage_points': float(earned.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)),
        'allocated_weight_percent': float(allocated_weight),
        'remaining_weight_percent': float(100 - allocated_weight),
        'score_on_completed_weight_percent': float((earned / allocated_weight * 100).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)) if allocated_weight else None,
    }
