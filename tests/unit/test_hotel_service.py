from datetime import date

from backend.services.hotel_service import (
    get_hotels_by_location,
    check_hotel_availability,
)


class FakeHotel:
    def __init__(self, id=1, name="Hotel A", location="London", rating=4.5, amenities="WiFi"):
        self.id = id
        self.name = name
        self.location = location
        self.rating = rating
        self.amenities = amenities


class FakeRoomType:
    def __init__(self, id, hotel_id, name, capacity, price_per_night, total_rooms):
        self.id = id
        self.hotel_id = hotel_id
        self.name = name
        self.capacity = capacity
        self.price_per_night = price_per_night
        self.total_rooms = total_rooms


class FakeQuery:
    def __init__(self, data=None, first_result=None, count_result=0):
        self.data = data or []
        self.first_result = first_result
        self.count_result = count_result

    def filter(self, *args, **kwargs):
        return self

    def all(self):
        return self.data

    def first(self):
        return self.first_result

    def count(self):
        return self.count_result


class FakeSessionLocation:
    def __init__(self, hotels):
        self.hotels = hotels

    def query(self, model):
        return FakeQuery(data=self.hotels)

    def close(self):
        pass


class FakeSessionAvailability:
    def __init__(self, hotel, room_types, booking_counts):
        self.hotel = hotel
        self.room_types = room_types
        self.booking_counts = booking_counts
        self.booking_query_index = 0

    def query(self, model):
        model_name = getattr(model, "__name__", str(model))

        if model_name == "Hotel":
            return FakeQuery(first_result=self.hotel)

        if model_name == "RoomType":
            return FakeQuery(data=self.room_types)

        if model_name == "Booking":
            count_value = self.booking_counts[self.booking_query_index]
            self.booking_query_index += 1
            return FakeQuery(count_result=count_value)

        raise ValueError(f"Unexpected model queried: {model_name}")

    def close(self):
        pass


def test_get_hotels_by_location_returns_hotels(monkeypatch):
    fake_hotels = [
        FakeHotel(id=1, name="London Grand", location="London"),
        FakeHotel(id=2, name="London Stay", location="London"),
    ]

    monkeypatch.setattr(
        "backend.services.hotel_service.SessionLocal",
        lambda: FakeSessionLocation(fake_hotels),
    )

    result = get_hotels_by_location("London")

    assert len(result) == 2
    assert result[0].name == "London Grand"


def test_check_hotel_availability_returns_not_found(monkeypatch):
    monkeypatch.setattr(
        "backend.services.hotel_service.SessionLocal",
        lambda: FakeSessionAvailability(hotel=None, room_types=[], booking_counts=[]),
    )

    result = check_hotel_availability(
        hotel_id=99,
        check_in=date(2026, 4, 20),
        check_out=date(2026, 4, 22),
        guests=2,
    )

    assert result["success"] is False
    assert "not found" in result["message"].lower()


def test_check_hotel_availability_rejects_invalid_dates(monkeypatch):
    fake_hotel = FakeHotel()

    monkeypatch.setattr(
        "backend.services.hotel_service.SessionLocal",
        lambda: FakeSessionAvailability(hotel=fake_hotel, room_types=[], booking_counts=[]),
    )

    result = check_hotel_availability(
        hotel_id=1,
        check_in=date(2026, 4, 22),
        check_out=date(2026, 4, 22),
        guests=2,
    )

    assert result["success"] is False
    assert "check-out must be after check-in" in result["message"].lower()


def test_check_hotel_availability_rejects_invalid_guests(monkeypatch):
    fake_hotel = FakeHotel()

    monkeypatch.setattr(
        "backend.services.hotel_service.SessionLocal",
        lambda: FakeSessionAvailability(hotel=fake_hotel, room_types=[], booking_counts=[]),
    )

    result = check_hotel_availability(
        hotel_id=1,
        check_in=date(2026, 4, 20),
        check_out=date(2026, 4, 22),
        guests=0,
    )

    assert result["success"] is False
    assert "at least 1" in result["message"].lower()


def test_check_hotel_availability_returns_available_room_types(monkeypatch):
    fake_hotel = FakeHotel(id=1, name="London Grand", location="London", rating=4.7, amenities="WiFi, Pool")
    room_types = [
        FakeRoomType(id=1, hotel_id=1, name="Standard", capacity=2, price_per_night=120, total_rooms=5),
        FakeRoomType(id=2, hotel_id=1, name="Suite", capacity=4, price_per_night=220, total_rooms=2),
    ]

    # Standard: 1 overlapping booking => 4 left
    # Suite: 0 overlapping bookings => 2 left
    monkeypatch.setattr(
        "backend.services.hotel_service.SessionLocal",
        lambda: FakeSessionAvailability(
            hotel=fake_hotel,
            room_types=room_types,
            booking_counts=[1, 0],
        ),
    )

    result = check_hotel_availability(
        hotel_id=1,
        check_in=date(2026, 4, 20),
        check_out=date(2026, 4, 22),
        guests=2,
    )

    assert result["success"] is True
    assert result["hotel_name"] == "London Grand"
    assert len(result["available_room_types"]) == 2
    assert result["available_room_types"][0]["available_rooms"] == 4
    assert result["available_room_types"][1]["available_rooms"] == 2


def test_check_hotel_availability_filters_out_rooms_with_no_inventory_or_low_capacity(monkeypatch):
    fake_hotel = FakeHotel(id=1, name="London Grand", location="London")
    room_types = [
        FakeRoomType(id=1, hotel_id=1, name="Standard", capacity=2, price_per_night=120, total_rooms=1),
        FakeRoomType(id=2, hotel_id=1, name="Family", capacity=4, price_per_night=200, total_rooms=2),
    ]

    # Standard fully booked => 0 left
    # Family has inventory and enough capacity
    monkeypatch.setattr(
        "backend.services.hotel_service.SessionLocal",
        lambda: FakeSessionAvailability(
            hotel=fake_hotel,
            room_types=room_types,
            booking_counts=[1, 1],
        ),
    )

    result = check_hotel_availability(
        hotel_id=1,
        check_in=date(2026, 4, 20),
        check_out=date(2026, 4, 22),
        guests=3,
    )

    assert result["success"] is True
    assert len(result["available_room_types"]) == 1
    assert result["available_room_types"][0]["room_type"] == "Family"