"""Canonical academic records and sync previews (never contain credentials)."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, Field, model_validator

class ConnectionMode(str, Enum):
    demo = 'demo'
    oauth = 'oauth'  # future, only after provider grants API access
    manual = 'manual'

class University(BaseModel):
    id: str
    name: str
    connection_mode: ConnectionMode
    availability: str
    explanation: str

class SubjectRecord(BaseModel):
    external_id: str = Field(min_length=1)
    code: str = Field(min_length=1)
    name: str = Field(min_length=1)
    credits: Decimal | None = Field(default=None, ge=0)

class AttendanceRecord(BaseModel):
    subject_external_id: str
    attended: int = Field(ge=0)
    total: int = Field(ge=0)
    target_percent: Decimal = Field(default=Decimal('75'), gt=0, le=100)
    @model_validator(mode='after')
    def valid(self):
        if self.attended > self.total:
            raise ValueError('attended cannot exceed total')
        return self

class MarksRecord(BaseModel):
    subject_external_id: str
    assessment_id: str
    name: str
    obtained: Decimal = Field(ge=0)
    maximum: Decimal = Field(gt=0)
    @model_validator(mode='after')
    def valid(self):
        if self.obtained > self.maximum:
            raise ValueError('obtained marks cannot exceed maximum')
        return self

class TimetableRecord(BaseModel):
    subject_external_id: str
    weekday: int = Field(ge=0, le=6) # Monday=0
    starts_at: str = Field(pattern=r'^([01]\d|2[0-3]):[0-5]\d$')
    ends_at: str = Field(pattern=r'^([01]\d|2[0-3]):[0-5]\d$')
    room: str | None = None
    @model_validator(mode='after')
    def chronological(self):
        if self.ends_at <= self.starts_at:
            raise ValueError('end time must be after start time')
        return self

class AcademicSnapshot(BaseModel):
    university_id: str
    source: str
    fetched_at: datetime
    subjects: list[SubjectRecord] = Field(default_factory=list)
    attendance: list[AttendanceRecord] = Field(default_factory=list)
    marks: list[MarksRecord] = Field(default_factory=list)
    timetable: list[TimetableRecord] = Field(default_factory=list)

    @model_validator(mode='after')
    def consistency(self):
        ids = [s.external_id for s in self.subjects]
        if len(ids) != len(set(ids)):
            raise ValueError('duplicate subject external IDs')
        allowed = set(ids)
        for record in [*self.attendance, *self.marks, *self.timetable]:
            if record.subject_external_id not in allowed:
                raise ValueError('record references unknown subject')
        atts = [a.subject_external_id for a in self.attendance]
        if len(atts) != len(set(atts)):
            raise ValueError('multiple aggregate attendance records for one subject')
        mark_keys = [(m.subject_external_id, m.assessment_id) for m in self.marks]
        if len(mark_keys) != len(set(mark_keys)):
            raise ValueError('duplicate assessment identifiers per subject')
        return self
