from pydantic import BaseModel
from datetime import datetime
class EventIn(BaseModel):
    event_type:str; task_id:int; actor:str; recipient:str; department:str; message:str
    old_value:object|None=None; new_value:object|None=None; timestamp:datetime
