from sqlalchemy.orm import Session
from app.models import AuditLog

def log(db: Session, action: str, entity_type: str, entity_id, actor="system", previous=None, new=None, explanation=""):
    item = AuditLog(company_id=db.info["company_id"], action=action, entity_type=entity_type, entity_id=str(entity_id), actor=db.info.get("actor", actor),
                    previous_value=previous, new_value=new, explanation=explanation)
    db.add(item); db.flush(); return item

