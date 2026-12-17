from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Company

def get_company(db: Session):
    """Return the single empty workspace; never manufacture financial records."""
    company = db.scalar(select(Company).order_by(Company.id))
    if company:
        return company
    company = Company(name="Workspace", industry="", country="", primary_currency="INR", is_demo=False)
    db.add(company)
    db.commit()
    return company

