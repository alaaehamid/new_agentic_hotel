from unittest.mock import patch
from backend.tools.search_tools import search_hotels


class HotelObj:
    def __init__(self, id, name, location, rating, amenities):
        self.id = id
        self.name = name
        self.location = location
        self.rating = rating
        self.amenities = amenities


@patch("backend.tools.search_tools.get_hotels_by_location")
def test_search_hotels_returns_formatted_results(mock_get_hotels):
    mock_get_hotels.return_value = [
        HotelObj(1, "Grand Palace", "London", 4.5, "WiFi, Spa")
    ]

    result = search_hotels.invoke({"location": "London"})

    assert "Found 1 hotel(s) in London" in result
    assert "Grand Palace" in result
    assert "WiFi, Spa" in result


@patch("backend.tools.search_tools.get_hotels_by_location")
def test_search_hotels_no_results(mock_get_hotels):
    mock_get_hotels.return_value = []

    result = search_hotels.invoke({"location": "Nowhere"})

    assert "No hotels found in Nowhere" in result