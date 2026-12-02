from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException

from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.alert import Alert
from app.schemas.alert import AlertResponse
from app.schemas.alert import AlertUpdate
from app.services.mr_bot import TriageReport, build_triage
from app.security.security import get_current_user, require_role

router = APIRouter(
    prefix="/alerts",
    tags=["Alerts"],
    dependencies=[Depends(get_current_user)],
)


@router.get(
    "/",
    response_model=list[AlertResponse],
)
def get_alerts(
    db: Session = Depends(get_db),
):
    return (
        db.query(Alert)
        .order_by(Alert.created_at.desc())
        .all()
    )


@router.get(
    "/{alert_id}",
    response_model=AlertResponse,
)
def get_alert(
    alert_id: int,
    db: Session = Depends(get_db),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id)
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Alert not found.",
        )

    return alert


@router.put(
    "/{alert_id}",
    response_model=AlertResponse,
    dependencies=[Depends(require_role("Administrator", "SOC Analyst"))],
)
def update_alert(
    alert_id: int,
    request: AlertUpdate,
    db: Session = Depends(get_db),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id)
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Alert not found.",
        )

    data = request.model_dump(
        exclude_unset=True
    )

    for key, value in data.items():
        setattr(alert, key, value)

    db.commit()

    db.refresh(alert)

    return alert


@router.delete("/{alert_id}", dependencies=[Depends(require_role("Administrator"))])
def delete_alert(
    alert_id: int,
    db: Session = Depends(get_db),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id)
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Alert not found.",
        )

    db.delete(alert)

    db.commit()

    return {
        "message": "Alert deleted successfully."
    }

@router.get("/{alert_id}/triage", response_model=TriageReport)
def triage_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return build_triage(alert)
