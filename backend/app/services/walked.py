"""What a hike adds up to: its trail, and the way back too when it returned the same way.

Back on the same trail, every descent becomes a climb, so the climb back is the trail's descent.
A trail without elevation data counts as 0, as it does in the totals. The duration is never
doubled: it is what the hiker entered, the time it took one way.
"""

from typing import Any

from sqlalchemy import case, func

from app.models import Hike, Trail


def walked_distance_m(hike: Hike) -> int:
    return hike.trail.distance_m * (2 if hike.returned_same_way else 1)


def walked_elevation_gain_m(hike: Hike) -> int | None:
    gain = hike.trail.elevation_gain_m
    if gain is None or not hike.returned_same_way:
        return gain
    return gain + (hike.trail.elevation_loss_m or 0)


# The same, in SQL, for queries that join hikes with their trails.
WALKED_DISTANCE_M: Any = case(
    (Hike.returned_same_way, Trail.distance_m * 2), else_=Trail.distance_m
)
WALKED_ELEVATION_GAIN_M: Any = case(
    (
        Hike.returned_same_way,
        Trail.elevation_gain_m + func.coalesce(Trail.elevation_loss_m, 0),
    ),
    else_=Trail.elevation_gain_m,
)
