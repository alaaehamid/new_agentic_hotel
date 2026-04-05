from unittest.mock import patch
from backend.tools.availability_tools import check_hotel_availability


@patch("backend.tools.availability_tools.check_hotel_availability_service")
def test_check_hotel_availability_found(mock_service):
    mock_service.return_value = {
        "success": True,
        "hotel_name": "Grand Palace",
        "location": "London",
        "rating": 4.5,
        "check_in": "2026-04-20",
        "check_out": "2026-04-22",
        "guests": 2,
        "available_room_types": [
            {
                "room_type": "Deluxe",
                "capacity": 2,
                "price_per_night": 220,
                "available_rooms": 3,
            }
        ],
    }

    result = check_hotel_availability.invoke({
        "hotel_id": 1,
        "check_in": "2026-04-20",
        "check_out": "2026-04-22",
        "guests": 2,
    })

    assert "Available Room Types" in result
    assert "Grand Palace" in result
    assert "Deluxe" in result


@patch("backend.tools.availability_tools.check_hotel_availability_service")
def test_check_hotel_availability_not_found_or_failed(mock_service):
    mock_service.return_value = {
        "success": False,
        "message": "Hotel not found"
    }

    result = check_hotel_availability.invoke({
        "hotel_id": 999,
        "check_in": "2026-04-20",
        "check_out": "2026-04-22",
        "guests": 2,
    })

    assert "Hotel not found" in result