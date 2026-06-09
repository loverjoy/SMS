from flask import Blueprint, render_template, request

from ghana_sms.auth_utils import roles_required
from ghana_sms.models import AuditLog
from ghana_sms.pagination import paginate_query

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/audit")
@roles_required("admin")
def audit_log():
    query = AuditLog.query.order_by(AuditLog.created_at.desc())
    action = request.args.get("action", "")
    entity_type = request.args.get("entity_type", "")
    if action:
        query = query.filter_by(action=action)
    if entity_type:
        query = query.filter_by(entity_type=entity_type)

    page = request.args.get("page", 1, type=int)
    pagination = paginate_query(query, page, per_page=30)
    return render_template(
        "admin/audit.html",
        logs=pagination["items"],
        pagination=pagination,
        action=action,
        entity_type=entity_type,
    )
