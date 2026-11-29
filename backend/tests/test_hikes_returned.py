"""Hikes that came back the same way: the trail counts twice, the time once."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Hike, Trail, TrailSource, TrailVisibility, User
from tests.conftest import AuthHeaders, CreateUser
from tests.test_hikes_factories import make_group, make_hike

START = "2026-05-02T07:00:00+02:00"


def make_route_trail(session: Session, owner: User, gain: int | None, loss: int | None) -> Trail:
    trail = Trail(
        name=f"Peak {gain}/{loss}",
        visibility=TrailVisibility.PRIVATE,
        owner_user_id=owner.id,
        source=TrailSource.MANUAL,
        distance_m=6_000,
        elevation_gain_m=gain,
        elevation_loss_m=loss,
    )
    session.add(trail)
    session.commit()
    return trail


def create(client: TestClient, headers: dict[str, str], **body: Any) -> Any:
    response = client.post(
        "/api/hikes", json={"start_at": START, "duration_s": 7200, **body}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_one_way_by_default(
    client: TestClient, session: Session, create_user: CreateUser, auth_headers: AuthHeaders
) -> None:
    user = create_user()
    trail = make_route_trail(session, user, gain=900, loss=100)

    hike = create(client, auth_headers(user), trail_id=str(trail.id))

    assert hike["returned_same_way"] is False
    assert hike["distance_m"] == 6_000
    assert hike["elevation_gain_m"] == 900
    assert hike["trail"]["distance_m"] == 6_000


def test_back_the_same_way_counts_the_trail_twice(
    client: TestClient, session: Session, create_user: CreateUser, auth_headers: AuthHeaders
) -> None:
    user = create_user()
    trail = make_route_trail(session, user, gain=900, loss=100)

    hike = create(client, auth_headers(user), trail_id=str(trail.id), returned_same_way=True)

    assert hike["returned_same_way"] is True
    assert hike["distance_m"] == 12_000
    # On the way back, the trail's descents are climbs.
    assert hike["elevation_gain_m"] == 1_000
    # The trail itself, and the time, stay as they are.
    assert hike["trail"]["distance_m"] == 6_000
    assert hike["duration_s"] == 7200


def test_without_a_descent_or_elevation(
    client: TestClient, session: Session, create_user: CreateUser, auth_headers: AuthHeaders
) -> None:
    user = create_user()
    no_loss = make_route_trail(session, user, gain=900, loss=None)
    no_elevation = make_route_trail(session, user, gain=None, loss=None)
    headers = auth_headers(user)

    assert (
        create(client, headers, trail_id=str(no_loss.id), returned_same_way=True)[
            "elevation_gain_m"
        ]
        == 900
    )
    assert (
        create(client, headers, trail_id=str(no_elevation.id), returned_same_way=True)[
            "elevation_gain_m"
        ]
        is None
    )


def test_it_can_be_changed_but_not_emptied(
    client: TestClient, session: Session, create_user: CreateUser, auth_headers: AuthHeaders
) -> None:
    user = create_user()
    trail = make_route_trail(session, user, gain=900, loss=100)
    headers = auth_headers(user)
    hike = create(client, headers, trail_id=str(trail.id))

    changed = client.patch(
        f"/api/hikes/{hike['id']}", json={"returned_same_way": True}, headers=headers
    )
    assert changed.status_code == 200
    assert changed.json()["distance_m"] == 12_000
    other = client.patch(f"/api/hikes/{hike['id']}", json={"notes": "Windy"}, headers=headers)
    assert other.json()["returned_same_way"] is True

    emptied = client.patch(
        f"/api/hikes/{hike['id']}", json={"returned_same_way": None}, headers=headers
    )
    assert emptied.status_code == 422
    assert emptied.json() == {"detail": "returned_same_way_required"}


def test_statistics_count_the_way_back_but_not_its_time(
    client: TestClient, session: Session, create_user: CreateUser, auth_headers: AuthHeaders
) -> None:
    alice, bob = create_user("Alice"), create_user("Bob")
    group = make_group(session, alice, [bob])
    trail = make_route_trail(session, alice, gain=900, loss=100)
    there_and_back = make_hike(session, trail, alice, group, users=[alice, bob], duration_s=7200)
    there_and_back.returned_same_way = True
    make_hike(session, trail, alice, group, users=[alice], duration_s=9000)
    session.commit()

    mine = client.get("/api/stats/me", headers=auth_headers(alice)).json()
    assert mine["hike_count"] == 2
    assert mine["total_distance_m"] == 18_000
    assert mine["total_elevation_gain_m"] == 1_900
    assert mine["total_duration_s"] == 16_200

    attendees = client.get(f"/api/stats/groups/{group.id}", headers=auth_headers(alice)).json()
    by_name = {row["name"]: row["totals"] for row in attendees["attendees"]}
    assert by_name["Bob"]["total_distance_m"] == 12_000
    assert attendees["totals"]["total_distance_m"] == 18_000

    best = client.get("/api/stats/me/trails", headers=auth_headers(alice)).json()
    # Best times compare the time one way, as entered.
    assert best[0]["best_duration_s"] == 7200


def test_the_export_says_how_far(
    client: TestClient, session: Session, create_user: CreateUser, auth_headers: AuthHeaders
) -> None:
    user = create_user()
    trail = make_route_trail(session, user, gain=900, loss=100)
    create(client, auth_headers(user), trail_id=str(trail.id), returned_same_way=True)

    hike = client.get("/api/me/export", headers=auth_headers(user)).json()["hikes"][0]
    assert hike["returned_same_way"] is True
    assert hike["distance_m"] == 12_000


def test_existing_hikes_went_one_way(session: Session, create_user: CreateUser) -> None:
    user = create_user()
    trail = make_route_trail(session, user, gain=900, loss=100)
    hike = make_hike(session, trail, user, users=[user])
    session.refresh(hike)
    assert session.get(Hike, hike.id).returned_same_way is False  # type: ignore[union-attr]
