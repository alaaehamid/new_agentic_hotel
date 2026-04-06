import pytest

from backend.tools.availability_tools import check_hotel_availability


def test_availability_handles_invalid_hotel():

    with pytest.raises(Exception):
        check_hotel_availability.invoke({
            "hotel_id": None,
            "check_in": "2026-04-20",
            "check_out": "2026-04-22",
            "guests": 2
        })


def test_availability_handles_invalid_dates():

    with pytest.raises(Exception):
        check_hotel_availability.invoke({
            "hotel_id": 1,
            "check_in": None,
            "check_out": None,
            "guests": 2
        })