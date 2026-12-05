"""Shared test fixtures and configuration"""
import pytest
from datetime import date, datetime
import pytz
from core.planetary_logic import (
    calculate_planetary_hours,
    search_planetary_hours,
    _compute_moon_data,
    _datetime_to_skyfield_time,
    _get_earth_plus_observer,
    get_zodiac_sign,
    PLANETS,
    RULERS,
    LUNAR_HOUSES,
)
from core.constants import (
    LUNAR_DAY_PLANETS,
    LUNAR_HOUSE_BOUNDARIES,
    MOON_PHASE_BOUNDARIES,
)


# ============================================================================
# Constants and Reference Data
# ============================================================================

# Standard test location: Rome, Italy
ROME_LAT = 41.9028
ROME_LON = 12.4964
ROME_ALT = 20

# Other test locations
LOCATIONS = {
    "rome": (ROME_LAT, ROME_LON, ROME_ALT, "Europe/Rome"),
    "new_york": (40.7128, -74.0060, 10, "America/New_York"),
    "tokyo": (35.6762, 139.6503, 40, "Asia/Tokyo"),
    "sydney": (-33.8688, 151.2093, 0, "Australia/Sydney"),
    "london": (51.5074, -0.1278, 25, "Europe/London"),
    "equator": (0.0, 0.0, 0, "UTC"),
}

# Key astronomical dates for 2025
KEY_DATES_2025 = {
    "spring_equinox": date(2025, 3, 20),
    "summer_solstice": date(2025, 6, 21),
    "autumn_equinox": date(2025, 9, 22),
    "winter_solstice": date(2025, 12, 21),
}

# Expected zodiac signs at sunrise for key dates in Rome
EXPECTED_ZODIAC_AT_SUNRISE = {
    date(2025, 3, 20): "Pesci",      # Spring equinox - Sun enters Aries around Mar 20-21
    date(2025, 6, 21): "Cancro",     # Summer solstice - Sun enters Cancer around Jun 21
    date(2025, 9, 22): "Vergine",    # Autumn equinox - Sun enters Libra around Sep 22-23
    date(2025, 12, 21): "Sagittario", # Winter solstice - Sun enters Capricorn around Dec 21-22
}

# Moon phase boundary thresholds (elongation fraction)
MOON_PHASE_THRESHOLDS = {
    "new_moon": (0.0, 0.03),
    "waxing_crescent": (0.03, 0.22),
    "first_quarter": (0.22, 0.28),
    "waxing_gibbous": (0.28, 0.47),
    "full_moon": (0.47, 0.53),
    "waning_gibbous": (0.53, 0.72),
    "last_quarter": (0.72, 0.78),
    "waning_crescent": (0.78, 0.97),
    "new_moon_end": (0.97, 1.0),
}


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def rome_observer():
    """Create an observer for Rome"""
    return _get_earth_plus_observer(ROME_LAT, ROME_LON, ROME_ALT)


@pytest.fixture
def sample_date():
    """A sample date for testing"""
    return date(2025, 1, 15)


@pytest.fixture
def rome_calculation(sample_date):
    """Full planetary hours calculation for Rome on sample date"""
    return calculate_planetary_hours(sample_date, ROME_LAT, ROME_LON, ROME_ALT)


@pytest.fixture
def app():
    """Flask test client"""
    from app import create_app
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


# ============================================================================
# Helper Functions
# ============================================================================

def assert_valid_planetary_hours_result(result, test_date, latitude, longitude, elevation):
    """Assert that a calculate_planetary_hours result has all required fields and valid values"""
    assert "error" not in result, f"Unexpected error: {result.get('error')}"
    
    # Date and location
    assert result["date"] == test_date.isoformat()
    assert result["location"]["latitude"] == latitude
    assert result["location"]["longitude"] == longitude
    assert result["location"]["elevation"] == elevation
    assert "timezone" in result["location"]
    
    # Sun info
    assert "sunrise" in result["sun_info"]
    assert "sunset" in result["sun_info"]
    sunrise = datetime.fromisoformat(result["sun_info"]["sunrise"])
    sunset = datetime.fromisoformat(result["sun_info"]["sunset"])
    assert sunrise.date() == test_date
    assert sunset.date() == test_date
    assert sunset > sunrise
    
    # Durations
    assert "day_hour_seconds" in result["durations"]
    assert "night_hour_seconds" in result["durations"]
    assert result["durations"]["day_hour_seconds"] > 0
    assert result["durations"]["night_hour_seconds"] > 0
    
    # Zodiac sign
    assert result["zodiac_sign"] in [s[1] for s in [
        (0, "Ariete"), (30, "Toro"), (60, "Gemelli"), (90, "Cancro"),
        (120, "Leone"), (150, "Vergine"), (180, "Bilancia"), (210, "Scorpione"),
        (240, "Sagittario"), (270, "Capricorno"), (300, "Aquario"), (330, "Pesci")
    ]]
    
    # Moon phase
    moon = result["moon_phase"]
    assert "phase" in moon
    assert "illumination" in moon
    assert 0 <= moon["illumination"] <= 100
    assert "lunar_age" in moon
    assert "lunar_day" in moon
    assert 1 <= moon["lunar_day"] <= 30
    assert "lunar_day_planet" in moon
    assert moon["lunar_day_planet"] in LUNAR_DAY_PLANETS
    assert "lunar_house" in moon
    assert "name" in moon["lunar_house"]
    assert "is_visible" in moon
    assert "moon_longitude" in moon
    
    # Planetary hours
    assert "planetary_hours" in result
    hours = result["planetary_hours"]
    assert len(hours) == 24
    
    # Verify first 12 are Day, last 12 are Night
    for i, h in enumerate(hours):
        assert h["hour"] == i + 1
        if i < 12:
            assert h["type"] == "Day"
        else:
            assert h["type"] == "Night"
        assert h["planet"] in PLANETS
        assert "start_time" in h
        assert "planet_position_status" in h
        assert "is_moon_visible" in h
    
    return result


def get_chaldean_sequence(start_planet):
    """Get the expected Chaldean sequence starting from a given planet"""
    start_idx = PLANETS.index(start_planet)
    return [PLANETS[(start_idx + i) % 7] for i in range(24)]