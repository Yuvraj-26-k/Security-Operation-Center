from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AlertBase(BaseModel):
    title: str

    severity: str

    status: str

    event_type: str

    mitre_tactic: str

    mitre_technique: str

    source_ip: str

    destination_ip: str

    hostname: str

    username: str

    risk_score: int

    assigned_to: str | None = None

    notes: str | None = None

    false_positive: bool = False

    event_id: int


class AlertCreate(AlertBase):
    pass


class AlertUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str | None = Field(default=None, min_length=1, max_length=30)
    assigned_to: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=1000)
    false_positive: bool | None = None

    @model_validator(mode="after")
    def reject_null_for_required_columns(self):
        for field in ("status", "false_positive"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class AlertResponse(AlertBase):
    id: int

    created_at: datetime

    updated_at: datetime

    class Config:
        from_attributes = True