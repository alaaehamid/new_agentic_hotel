from unittest.mock import patch
from backend.tools.booking_tools import create_booking


@patch("backend.tools.booking_tools.create_booking_service")
def test_create_booking_returns_service_result(mock_service):
    mock_service.return_value = {
        "success": True,
        "booking_reference": "BK-123456",
        "message": "Booking created successfully"
    }

    result = create_booking.invoke({
        "hotel_id": 1,
        "check_in": "2026-04-20",
        "check_out": "2026-04-22",
        "guests": 2,
        "user_name": "Heba",
        "user_email": "heba@example.com"
    })

    assert result["success"] is True
    assert result["booking_reference"] == "BK-123456"