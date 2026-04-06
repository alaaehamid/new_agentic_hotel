from backend.services.booking_service import create_booking_service


class FakeSession:
    def __init__(self):
        self.add_called = False
        self.commit_called = False

    def add(self, obj):
        self.add_called = True

    def commit(self):
        self.commit_called = True

    def refresh(self, obj):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


def test_booking_success(monkeypatch):

    fake_availability = {
        "success": True,
        "hotel_name": "London Grand",
        "available_room_types": [
            {
                "room_type_id": 1,
                "room_type": "Standard",
                "price_per_night": 100
            }
        ]
    }

    monkeypatch.setattr(
        "backend.services.booking_service.check_hotel_availability",
        lambda **kwargs: fake_availability
    )

    monkeypatch.setattr(
        "backend.services.booking_service.SessionLocal",
        lambda: FakeSession()
    )

    result = create_booking_service(
        hotel_id=1,
        check_in="2026-04-20",
        check_out="2026-04-22",
        guests=2,
        user_name="John",
        user_email="john@test.com"
    )

    assert result["success"] is True
    assert result["total_price"] == 200
    assert result["status"] == "confirmed"


def test_booking_no_availability(monkeypatch):

    monkeypatch.setattr(
        "backend.services.booking_service.check_hotel_availability",
        lambda **kwargs: {
            "success": False,
            "message": "No availability"
        }
    )

    result = create_booking_service(
        hotel_id=1,
        check_in="2026-04-20",
        check_out="2026-04-22",
        guests=2,
        user_name="John",
        user_email="john@test.com"
    )

    assert result["success"] is False
    assert "No availability" in result["message"]


def test_booking_no_rooms(monkeypatch):

    monkeypatch.setattr(
        "backend.services.booking_service.check_hotel_availability",
        lambda **kwargs: {
            "success": True,
            "hotel_name": "London",
            "available_room_types": []
        }
    )

    result = create_booking_service(
        hotel_id=1,
        check_in="2026-04-20",
        check_out="2026-04-22",
        guests=2,
        user_name="John",
        user_email="john@test.com"
    )

    assert result["success"] is False
    assert "No rooms" in result["message"]


def test_booking_exception(monkeypatch):

    def raise_exception(**kwargs):
        raise Exception("DB Error")

    monkeypatch.setattr(
        "backend.services.booking_service.check_hotel_availability",
        raise_exception
    )

    monkeypatch.setattr(
        "backend.services.booking_service.SessionLocal",
        lambda: FakeSession()
    )

    result = create_booking_service(
        hotel_id=1,
        check_in="2026-04-20",
        check_out="2026-04-22",
        guests=2,
        user_name="John",
        user_email="john@test.com"
    )

    assert result["success"] is False