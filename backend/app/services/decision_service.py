from app.services.ranking_service import rank_rooms


def decide_rooms(matched_rooms, requirements, start_at=None, end_at=None):
    ranked = rank_rooms(matched_rooms, requirements, start_at, end_at)
    if not ranked:
        return None, []
    primary = ranked[0]
    alternatives = ranked[1:3]
    return primary, alternatives
