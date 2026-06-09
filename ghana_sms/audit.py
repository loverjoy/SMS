"""Audit logging for sensitive operations."""

import json
from typing import Any, Optional

from flask import request
from flask_login import current_user

from ghana_sms.extensions import db
from ghana_sms.models import AuditLog


def log_audit(
    action: str,
    entity_type: str,
    entity_id: Optional[int] = None,
    details: Optional[dict[str, Any]] = None,
    user_id: Optional[int] = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id or (current_user.id if current_user.is_authenticated else None),
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=json.dumps(details or {}, default=str),
        ip_address=request.remote_addr if request else None,
        user_agent=(request.user_agent.string[:255] if request and request.user_agent else None),
    )
    db.session.add(entry)
    db.session.commit()
    return entry
