# drug/schemas.py
from enum import Enum
from datetime import date 
from pydantic import BaseModel, ConfigDict
from typing import List, Optional

class OrmBaseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
        
class DrugItem(OrmBaseModel):
    drug_cd: str

class DrugRequest(OrmBaseModel):
    drug_cd: str
