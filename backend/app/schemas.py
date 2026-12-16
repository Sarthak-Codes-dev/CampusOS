from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, Field, model_validator


class BaseAttendance(BaseModel):
    attended: int = Field(ge=0)
    total: int = Field(ge=0)
    target_percent: Decimal = Field(default=Decimal('75'), gt=0, le=100, decimal_places=4)

    @model_validator(mode='after')
    def check_counts(self):
        if self.attended > self.total:
            raise ValueError('attended cannot exceed total')
        return self


class ProjectionRequest(BaseAttendance):
    future_attended: int = Field(default=0, ge=0)
    future_missed: int = Field(default=0, ge=0)


class LeavePolicy(str, Enum):
    count_as_present = 'count_as_present'
    count_as_absent = 'count_as_absent'
    exclude = 'exclude'


class LectureStatus(str, Enum):
    present = 'present'
    absent = 'absent'
    duty_leave = 'duty_leave'
    cancelled = 'cancelled'
    scheduled = 'scheduled'


class Lecture(BaseModel):
    id: str = Field(min_length=1, max_length=128)
    status: LectureStatus


class LedgerRequest(BaseAttendance):
    # Baseline counts before the individually recorded lectures.
    # This prevents imported aggregates from being counted twice.
    lectures: list[Lecture] = Field(default_factory=list, max_length=10000)
    duty_leave_policy: LeavePolicy = LeavePolicy.count_as_present

    @model_validator(mode='after')
    def unique_lecture_ids(self):
        ids = [lecture.id for lecture in self.lectures]
        if len(ids) != len(set(ids)):
            raise ValueError('lecture ids must be unique')
        return self

class CourseGrade(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    credits: Decimal = Field(gt=0, max_digits=8, decimal_places=3)
    grade_point: Decimal = Field(ge=0, max_digits=8, decimal_places=4)


class GPARequest(BaseModel):
    courses: list[CourseGrade] = Field(min_length=1, max_length=100)
    scale: Decimal = Field(default=Decimal('10'), gt=0, le=100)

    @model_validator(mode='after')
    def check_scale(self):
        if any(c.grade_point > self.scale for c in self.courses):
            raise ValueError('grade_point cannot exceed selected scale')
        return self


class CGPATargetRequest(BaseModel):
    current_cgpa: Decimal = Field(ge=0)
    completed_credits: Decimal = Field(gt=0)
    future_credits: Decimal = Field(gt=0)
    target_cgpa: Decimal = Field(ge=0)
    scale: Decimal = Field(default=Decimal('10'), gt=0, le=100)

    @model_validator(mode='after')
    def check_grade_scale(self):
        if self.current_cgpa > self.scale or self.target_cgpa > self.scale:
            raise ValueError('CGPA and target cannot exceed scale')
        return self


class Assessment(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    obtained: Decimal = Field(ge=0)
    maximum: Decimal = Field(gt=0)
    weight_percent: Decimal = Field(ge=0, le=100)

    @model_validator(mode='after')
    def check_marks(self):
        if self.obtained > self.maximum:
            raise ValueError('obtained marks cannot exceed maximum')
        return self


class MarksRequest(BaseModel):
    assessments: list[Assessment] = Field(default_factory=list, max_length=100)

    @model_validator(mode='after')
    def check_weights(self):
        if sum((x.weight_percent for x in self.assessments), Decimal('0')) > 100:
            raise ValueError('sum of assessment weights cannot exceed 100')
        return self
