from pydantic import BaseModel


class SyncResult(BaseModel):
    created: int
    updated: int
    skipped: int
