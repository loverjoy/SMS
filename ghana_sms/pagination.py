"""Simple pagination utilities."""

DEFAULT_PAGE_SIZE = 25


def paginate_query(query, page: int, per_page: int = DEFAULT_PAGE_SIZE):
    page = max(1, page)
    per_page = max(1, min(per_page, 100))
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    total_pages = max(1, (total + per_page - 1) // per_page)
    return {
        "items": items,
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
        "prev_page": page - 1,
        "next_page": page + 1,
    }
