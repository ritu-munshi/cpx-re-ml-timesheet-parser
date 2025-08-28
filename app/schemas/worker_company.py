from pydantic import BaseModel

class WorkerSchema(BaseModel):
    first_name: str
    last_name: str
    termination_date: str | None

class CompanySchema(BaseModel):
    client_name: str
    project_count: int
