"""OciResource モデル."""

from datetime import datetime

from pydantic import BaseModel, field_validator

KNOWN_LIFECYCLE_STATES = frozenset(
    {
        "PROVISIONING",
        "RUNNING",
        "STOPPING",
        "STOPPED",
        "TERMINATING",
        "TERMINATED",
        "AVAILABLE",
        "INACTIVE",
        "CREATING",
        "UPDATING",
        "DELETING",
        "DELETED",
        "FAILED",
    }
)


class OciResource(BaseModel):
    """OCI 上の個別リソース."""

    ocid: str
    display_name: str
    resource_type: str
    service: str
    lifecycle_state: str
    compartment_id: str
    region: str | None = None
    time_created: datetime | None = None
    tags: dict[str, str] = {}

    @field_validator("ocid")
    @classmethod
    def validate_ocid(cls, v: str) -> str:
        if not v.startswith("ocid1."):
            raise ValueError("OCID は 'ocid1.' で始まる必要があります")
        return v

    @field_validator("lifecycle_state")
    @classmethod
    def validate_lifecycle_state(cls, v: str) -> str:
        if v not in KNOWN_LIFECYCLE_STATES:
            raise ValueError(
                f"不明な lifecycle_state: {v}。"
                f"既知の状態: {', '.join(sorted(KNOWN_LIFECYCLE_STATES))}"
            )
        return v
