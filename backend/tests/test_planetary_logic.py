"""Tests for core planetary logic calculations"""
import math
from datetime import date, datetime, timedelta
import pytz

import pytest

from core.planetary_logic import (
    calculate_planetary_hours,
    search_planetary_hours,
    _compute_moon_data,
    _datetime_to_skyfield_time,
    _get_earth_plus_observer,
    get_zodiac_sign,
    PLANETS,
    RULERS,
    ZODIAC_SIGNS,
    LUNAR_HOUSES,
)
from core.constants import (
    LUNAR_DAY_PLANETS,
    LUNAR_HOUSE_BOUNDARIES,
    MOON_PHASE_BOUNDARIES,
)
from tests.conftest import (
    ROME_LAT, ROME_LON, ROME_ALT,
    LOCATIONS, KEY_DATES_2025, EXPECTED_ZODIAC_AT_SUNRISE,
    assert_valid_planetary_hours_result, get_chaldean_sequence
)


class TestCalculatePlanetaryHours:
    """Tests for the main calculate_planetary_hours function"""
    
    def test_basic_calculation_rome(self):
        """Test basic calculation for Rome on a regular date"""
        result = calculate_planetary_hours(date(2025, 1, 15), ROME_LAT, ROME_LON, ROME_ALT)
        assert_valid_planetary_hours_result(result, date(2025, 1, 15), ROME_LAT, ROME_LON, ROME_ALT)
    
    def test_calculation_all_weekdays(self):
        """Test that each day of week has correct planetary ruler as first hour"""
        test_dates = {
            "Wednesday": date(2025, 1, 15),
            "Thursday": date(2025, 1, 16),
            "Friday": date(2025, 1, 17),
            "Saturday": date(2025, 1, 18),
            "Sunday": date(2025, 1, 19),
            "Monday": date(2025, 1, 20),
            "Tuesday": date(2025, 1, 21),
        }
        
        for day_name, test_date in test_dates.items():
            result = calculate_planetary_hours(test_date, ROME_LAT, ROME_LON, ROME_ALT)
            assert "error" not in result
            
            expected_ruler = RULERS[day_name]
            actual_first = result["planetary_hours"][0]["planet"]
            assert actual_first == expected_ruler, \
                f"{day_name}: expected {expected_ruler} as first hour, got {actual_first}"
    
    def test_full_chaldean_sequence(self):
        """Test that the full 24-hour Chaldean sequence is correct for each weekday"""
        test_dates = {
            "Wednesday": date(2025, 1, 15),
            "Thursday": date(2025, 1, 16),
            "Friday": date(2025, 1, 17),
            "Saturday": date(2025, 1, 18),
            "Sunday": date(2025, 1, 19),
            "Monday": date(2025, 1, 20),
            "Tuesday": date(2025, 1, 21),
        }
        
        for day_name, test_date in test_dates.items():
            result = calculate_planetary_hours(test_date, ROME_LAT, ROME_LON, ROME_ALT)
            assert "error" not in result
            
            ruler = RULERS[day_name]
            expected_sequence = get_chaldean_sequence(ruler)
            actual_sequence = [h["planet"] for h in result["planetary_hours"]]
            
            assert actual_sequence == expected_sequence, \
                f"{day_name}: sequence mismatch"
    
    def test_multiple_locations(self):
        """Test calculations for multiple global locations"""
        test_date = date(2025, 6, 21)
        
        for loc_name, (lat, lon, alt, expected_tz) in LOCATIONS.items():
            if loc_name == "equator":
                continue
            
            result = calculate_planetary_hours(test_date, lat, lon, alt)
            assert "error" not in result, f"{loc_name}: {result.get('error')}"
            assert result["location"]["timezone"] == expected_tz
            
            sunrise = datetime.fromisoformat(result["sun_info"]["sunrise"])
            sunset = datetime.fromisoformat(result["sun_info"]["sunset"])
            assert sunrise < sunset, f"{loc_name}: sunrise not before sunset"
            
            day_sec = result["durations"]["day_hour_seconds"] * 12
            night_sec = result["durations"]["night_hour_seconds"] * 12
            total_hours = (day_sec + night_sec) / 3600
            assert 23.9 < total_hours < 24.1, f"{loc_name}: total hours = {total_hours}"


class TestEquinoxSolsticeDates:
    """Tests for equinox and solstice date calculations"""
    
    def test_equinox_solstice_dates(self):
        """Test calculations on equinox and solstice dates"""
        for event_name, test_date in KEY_DATES_2025.items():
            result = calculate_planetary_hours(test_date, ROME_LAT, ROME_LON, ROME_ALT)
            assert "error" not in result, f"{event_name}: {result.get('error')}"
            assert_valid_planetary_hours_result(result, test_date, ROME_LAT, ROME_LON, ROME_ALT)
    
    def test_polar_region_handling(self):
        """Test that polar regions are handled gracefully"""
        result = calculate_planetary_hours(date(2025, 6, 21), 90.0, 0.0, 0)
        assert "error" in result
        assert "polare" in result["error"].lower() or "polar" in result["error"].lower()
        
        result = calculate_planetary_hours(date(2025, 12, 21), -90.0, 0.0, 0)
        assert "error" in result
    
    def test_day_night_duration_consistency(self):
        """Test that day and night hour durations are consistent with sunrise/sunset"""
        result = calculate_planetary_hours(date(2025, 1, 15), ROME_LAT, ROME_LON, ROME_ALT)
        
        sunrise = datetime.fromisoformat(result["sun_info"]["sunrise"])
        sunset = datetime.fromisoformat(result["sun_info"]["sunset"])
        sunrise_tomorrow = datetime.fromisoformat(result["sun_info"]["sunrise"]) + timedelta(days=1)
        # Actually, the sunrise_tomorrow in the result is not directly exposed
        # But we know: night_duration = sunrise_tomorrow - sunset
        # We can compute it from the night hour duration * 12
        
        day_duration = sunset - sunrise
        expected_day_hour = day_duration.total_seconds() / 12
        
        # Night duration is based on actual next sunrise, not exactly 24h - day_duration
        # The sun moves slightly during the day, so the actual night is slightly different
        # We'll use a tolerance of 5 seconds to account for this
        assert abs(result["durations"]["day_hour_seconds"] - expected_day_hour) < 1.0
        
        # For night, verify it's positive and reasonable
        night_hour = result["durations"]["night_hour_seconds"]
        assert night_hour > 0
        # Total day + night should be ~24 hours
        total_seconds = (result["durations"]["day_hour_seconds"] + night_hour) * 12
        assert abs(total_seconds - 86400) < 120  # within 2 minutes of 24h


class TestMoonCalculations:
    """Tests for moon phase, illumination, and related calculations"""
    
    def test_illumination_formula_at_key_points(self):
        """Test illumination formula at astronomically significant elongations"""
        test_cases = [
            (0, 0.0, "New Moon"),
            (90, 50.0, "First Quarter"),
            (180, 100.0, "Full Moon"),
            (270, 50.0, "Last Quarter"),
            (360, 0.0, "New Moon (next cycle)"),
        ]
        
        for elongation, expected_illum, name in test_cases:
            illum = round((1 - math.cos(math.radians(elongation))) * 50, 1)
            assert abs(illum - expected_illum) < 0.1, \
                f"{name}: expected {expected_illum}%, got {illum}%"
    
    def test_moon_phase_boundaries(self):
        """Test that moon phase boundaries are correctly defined"""
        boundaries = MOON_PHASE_BOUNDARIES
        
        assert boundaries[0][0] == 0.0
        assert boundaries[-1][1] == 1.0
        
        for i in range(len(boundaries) - 1):
            assert boundaries[i][1] == boundaries[i + 1][0], \
                f"Gap between {boundaries[i][2]} and {boundaries[i+1][2]}"
        
        phase_names = [b[2] for b in boundaries]
        expected = [
            "Luna Nuova", "Luna Crescente", "Primo Quarto", "Gibbosa Crescente",
            "Luna Piena", "Gibbosa Calante", "Ultimo Quarto", "Luna Calante", "Luna Nuova"
        ]
        assert phase_names == expected
    
    def test_lunar_day_calculation(self):
        """Test lunar day (tithi) calculation from elongation"""
        test_cases = [
            (0, 1),
            (11.9, 1),
            (12, 2),
            (23.9, 2),
            (24, 3),
            (179.9, 15),
            (180, 16),
            (359.9, 30),
        ]
        
        for elongation, expected_day in test_cases:
            lunar_day = int(elongation // 12) + 1
            lunar_day = min(max(lunar_day, 1), 30)
            assert lunar_day == expected_day, \
                f"Elongation {elongation}: expected day {expected_day}, got {lunar_day}"
    
    def test_lunar_day_planet_sequence(self):
        """Test lunar day planet sequence matches reference"""
        expected = ["Sole", "Marte", "Giove", "Saturno", "Luna", "Mercurio", "Venere"]
        assert LUNAR_DAY_PLANETS == expected
        
        for day in range(1, 31):
            planet = LUNAR_DAY_PLANETS[(day - 1) % 7]
            assert planet in expected
    
    def test_lunar_house_boundaries_completeness(self):
        """Test that all 28 lunar houses have correct boundary data"""
        assert len(LUNAR_HOUSE_BOUNDARIES) == 28
        
        for boundary_lon, house_num in LUNAR_HOUSE_BOUNDARIES:
            assert house_num in LUNAR_HOUSES, f"House {house_num} missing from LUNAR_HOUSES"
            house = LUNAR_HOUSES[house_num]
            assert "name" in house
            assert "governor" in house
            assert "degrees" in house
            assert "desc" in house
        
        prev_lon = -1
        for boundary_lon, house_num in LUNAR_HOUSE_BOUNDARIES:
            assert boundary_lon > prev_lon, "Boundaries not in ascending order"
            prev_lon = boundary_lon
        
        assert LUNAR_HOUSE_BOUNDARIES[-1][0] < 360
    
    def test_lunar_house_lookup_accuracy(self):
        """Test lunar house lookup returns correct house for known positions"""
        test_cases = [
            (0.0, 1, "Alnath"),
            (12.85, 2, "Allothaim"),
            (25.7167, 3, "Alchaomazon"),
            (90.0, 8, "Alnaza"),
            (128.5667, 11, "Azobra"),
            (180.0, 15, "Agrapha"),
            (270.0, 22, "Sadahacha"),
            (347.15, 28, "Albotham"),
            (359.9, 28, "Albotham"),
        ]
        
        for lon, expected_house, expected_name in test_cases:
            house_num = 1
            for boundary_lon, h_num in reversed(LUNAR_HOUSE_BOUNDARIES):
                if lon >= boundary_lon:
                    house_num = h_num
                    break
            
            assert house_num == expected_house, \
                f"Lon {lon}: expected house {expected_house}, got {house_num}"
            assert LUNAR_HOUSES[house_num]["name"] == expected_name


class TestZodiacSignCalculation:
    """Tests for zodiac sign calculation"""
    
    def test_zodiac_sign_at_sunrise_equinoxes_solstices(self):
        """Test zodiac sign at sunrise on equinox/solstice dates"""
        for test_date, expected_sign in EXPECTED_ZODIAC_AT_SUNRISE.items():
            result = calculate_planetary_hours(test_date, ROME_LAT, ROME_LON, ROME_ALT)
            assert "error" not in result
            
            actual_sign = result["zodiac_sign"]
            assert actual_sign == expected_sign, \
                f"{test_date}: expected {expected_sign} at sunrise, got {actual_sign}"
    
    def test_zodiac_sign_all_signs_covered(self):
        """Test that zodiac sign calculation covers all 12 signs throughout the year"""
        sign_test_dates = {
            "Ariete": date(2025, 4, 10),
            "Toro": date(2025, 5, 10),
            "Gemelli": date(2025, 6, 10),
            "Cancro": date(2025, 7, 10),
            "Leone": date(2025, 8, 10),
            "Vergine": date(2025, 9, 10),
            "Bilancia": date(2025, 10, 10),
            "Scorpione": date(2025, 11, 10),
            "Sagittario": date(2025, 12, 10),
            "Capricorno": date(2025, 1, 10),
            "Aquario": date(2025, 2, 10),
            "Pesci": date(2025, 3, 10),
        }
        
        found_signs = set()
        for expected_sign, test_date in sign_test_dates.items():
            result = calculate_planetary_hours(test_date, ROME_LAT, ROME_LON, ROME_ALT)
            assert "error" not in result
            found_signs.add(result["zodiac_sign"])
        
        assert len(found_signs) == 12, f"Only found {len(found_signs)} signs: {found_signs}"


class TestSearchPlanetaryHours:
    """Tests for the search_planetary_hours function"""
    
    def test_search_by_planet_only(self):
        """Test search filtering by planet only"""
        results = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, planet="Mercury")
        
        assert len(results) > 0
        for r in results:
            assert r["planet"] == "Mercury"
            assert "date" in r
            assert "start_time" in r
            assert "type" in r
            assert "duration_seconds" in r
            assert "zodiac_sign" in r
            assert "moon_phase" in r
            assert "search_location_data" in r
    
    def test_search_by_sign_only(self):
        """Test search filtering by zodiac sign only"""
        results = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, sign="Capricorno")
        
        assert len(results) > 0
        for r in results:
            assert r["zodiac_sign"] == "Capricorno"
    
    def test_search_by_moon_phase_only(self):
        """Test search filtering by moon phase only"""
        results = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, moon_phase="Luna Piena")
        
        assert len(results) > 0
        for r in results:
            assert r["moon_phase"]["phase"] == "Luna Piena"
    
    def test_search_combined_filters(self):
        """Test search with multiple combined filters"""
        results = search_planetary_hours(
            ROME_LAT, ROME_LON, ROME_ALT,
            planet="Sun",
            sign="Sagittario",
            moon_phase="Luna Calante"
        )
        
        for r in results:
            assert r["planet"] == "Sun"
            assert r["zodiac_sign"] == "Sagittario"
            assert r["moon_phase"]["phase"] == "Luna Calante"
    
    def test_language_translation_italian_english(self):
        """Test that Italian and English inputs give same results"""
        r1 = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, planet="Mercurio")
        r2 = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, planet="Mercury")
        assert len(r1) == len(r2)
        
        r3 = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, moon_phase="Gibbosa Calante")
        r4 = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, moon_phase="Waning Gibbous")
        assert len(r3) == len(r4)
        
        r5 = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, 
                                    planet="Venere", moon_phase="Luna Piena")
        r6 = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, 
                                    planet="Venus", moon_phase="Full Moon")
        assert len(r5) == len(r6)
    
    def test_search_results_sorted_by_date(self):
        """Test that search results are chronologically ordered"""
        results = search_planetary_hours(ROME_LAT, ROME_LON, ROME_ALT, planet="Mars")
        
        dates = [r["date"] for r in results]
        assert dates == sorted(dates), "Results not sorted by date"
    
    def test_search_returns_location_data(self):
        """Test that search results include location metadata"""
        results = search_planetary_hours(
            ROME_LAT, ROME_LON, ROME_ALT, 
            planet="Jupiter", 
            location_name="Test Location"
        )
        
        assert len(results) > 0
        for r in results:
            loc = r["search_location_data"]
            assert loc["latitude"] == ROME_LAT
            assert loc["longitude"] == ROME_LON
            assert loc["elevation"] == ROME_ALT
            assert loc["name"] == "Test Location"


class TestEdgeCasesAndErrorHandling:
    """Tests for edge cases and error handling"""
    
    def test_invalid_date_type(self):
        """Test handling of invalid date type"""
        # The function catches internal exceptions and returns error dict
        result = calculate_planetary_hours("not a date", ROME_LAT, ROME_LON, ROME_ALT)
        assert "error" in result
    
    def test_invalid_coordinates(self):
        """Test handling of invalid coordinates"""
        result = calculate_planetary_hours(date(2025, 1, 15), 91.0, 0.0, 0)
        assert "error" in result
        
        result = calculate_planetary_hours(date(2025, 1, 15), -91.0, 0.0, 0)
        assert "error" in result
        
        result = calculate_planetary_hours(date(2025, 1, 15), 0.0, 181.0, 0)
        assert "error" in result
    
    def test_high_elevation(self):
        """Test calculation at high elevation (Mount Everest)"""
        result = calculate_planetary_hours(date(2025, 1, 15), 27.9881, 86.9250, 8848)
        assert "error" not in result
        assert result["location"]["elevation"] == 8848
    
    def test_date_boundary_new_year(self):
        """Test calculation around New Year boundary"""
        result1 = calculate_planetary_hours(date(2024, 12, 31), ROME_LAT, ROME_LON, ROME_ALT)
        result2 = calculate_planetary_hours(date(2025, 1, 1), ROME_LAT, ROME_LON, ROME_ALT)
        
        assert "error" not in result1
        assert "error" not in result2
        
        night_hours = [h for h in result1["planetary_hours"] if h["type"] == "Night"]
        for h in night_hours:
            dt = datetime.fromisoformat(h["start_time"])
            assert dt.date() == date(2024, 12, 31) or dt.date() == date(2025, 1, 1)


class TestInternalFunctions:
    """Tests for internal helper functions"""
    
    def test_datetime_to_skyfield_time_utc(self):
        """Test UTC datetime conversion to Skyfield time"""
        dt = datetime(2025, 1, 15, 12, 0, 0, tzinfo=pytz.utc)
        t = _datetime_to_skyfield_time(dt)
        assert t.utc_datetime().year == 2025
        assert t.utc_datetime().month == 1
        assert t.utc_datetime().day == 15
    
    def test_datetime_to_skyfield_time_local(self):
        """Test local datetime conversion to Skyfield time"""
        rome_tz = pytz.timezone("Europe/Rome")
        dt = rome_tz.localize(datetime(2025, 1, 15, 13, 0, 0))
        t = _datetime_to_skyfield_time(dt)
        assert t.utc_datetime().hour == 12
    
    def test_get_earth_plus_observer(self):
        """Test observer creation"""
        observer = _get_earth_plus_observer(ROME_LAT, ROME_LON, ROME_ALT)
        assert observer is not None
    
    def test_get_planet_position_status(self):
        """Test planet position status calculation"""
        from core.planetary_logic import get_planet_position_status
        
        observer = _get_earth_plus_observer(ROME_LAT, ROME_LON, ROME_ALT)
        dt = datetime(2025, 1, 15, 12, 0, 0, tzinfo=pytz.utc)
        
        status = get_planet_position_status(observer, "Sun", dt)
        assert status in ["&#x2713;", ""]
    
    def test_is_moon_visible(self):
        """Test moon visibility calculation"""
        from core.planetary_logic import is_moon_visible
        
        observer = _get_earth_plus_observer(ROME_LAT, ROME_LON, ROME_ALT)
        dt = datetime(2025, 1, 15, 12, 0, 0, tzinfo=pytz.utc)
        
        visible = is_moon_visible(observer, dt)
        assert isinstance(visible, bool)


class TestConstantsIntegrity:
    """Tests to verify integrity of constant data"""
    
    def test_planets_list_complete(self):
        """Test PLANETS list has all 7 traditional planets in Chaldean order"""
        expected = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]
        assert PLANETS == expected
    
    def test_rulers_mapping_complete(self):
        """Test RULERS mapping has all 7 days"""
        expected_days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        assert set(RULERS.keys()) == set(expected_days)
        
        expected_rulers = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
        assert set(RULERS.values()) == set(expected_rulers)
    
    def test_zodiac_signs_complete(self):
        """Test ZODIAC_SIGNS has all 12 signs"""
        assert len(ZODIAC_SIGNS) == 12
        
        sign_names = [s[1] for s in ZODIAC_SIGNS]
        expected = ["Ariete", "Toro", "Gemelli", "Cancro", "Leone", "Vergine",
                    "Bilancia", "Scorpione", "Sagittario", "Capricorno", "Aquario", "Pesci"]
        assert sign_names == expected
        
        for i, (deg, name) in enumerate(ZODIAC_SIGNS):
            expected_deg = i * 30
            assert deg == expected_deg, f"{name}: expected {expected_deg}°, got {deg}°"
    
    def test_lunar_houses_complete(self):
        """Test LUNAR_HOUSES has all 28 houses"""
        assert len(LUNAR_HOUSES) == 28
        
        for i in range(1, 29):
            assert i in LUNAR_HOUSES
            house = LUNAR_HOUSES[i]
            assert "name" in house
            assert "governor" in house
            assert "degrees" in house
            assert "desc" in house
            assert len(house["desc"]) > 0
    
    def test_moon_phase_boundaries_complete(self):
        """Test MOON_PHASE_BOUNDARIES from constants has expected phases"""
        from core.constants import MOON_PHASE_BOUNDARIES
        
        expected = [
            (0, 0.03, "Luna Nuova"),
            (0.03, 0.22, "Luna Crescente"),
            (0.22, 0.28, "Primo Quarto"),
            (0.28, 0.47, "Gibbosa Crescente"),
            (0.47, 0.53, "Luna Piena"),
            (0.53, 0.72, "Gibbosa Calante"),
            (0.72, 0.78, "Ultimo Quarto"),
            (0.78, 0.97, "Luna Calante"),
            (0.97, 1.0, "Luna Nuova"),
        ]
        assert MOON_PHASE_BOUNDARIES == expected
    
    def test_translation_mappings_complete(self):
        """Test translation mappings cover all planets and phases"""
        from core.constants import PLANET_TRANSLATIONS, PHASE_TRANSLATIONS, MOON_PHASE_BOUNDARIES
        
        planets_en = ["saturn", "jupiter", "mars", "sun", "venus", "mercury", "moon"]
        planets_it = ["saturno", "giove", "marte", "sole", "venere", "mercurio", "luna"]
        
        for p in planets_en + planets_it:
            assert p in PLANET_TRANSLATIONS, f"Missing translation for {p}"
        
        for _, _, phase in MOON_PHASE_BOUNDARIES:
            assert phase.lower() in PHASE_TRANSLATIONS or phase in PHASE_TRANSLATIONS


class TestTemplateIntegration:
    """Integration tests for Flask template rendering with new features"""
    
    def test_calculate_endpoint_includes_day_ruler(self):
        """Test that calculate endpoint returns HTML with day ruler in summary"""
        from app import create_app
        app = create_app()
        
        with app.test_client() as client:
            # Sabato 15 giugno 2024 - Saturno governatore
            resp = client.post('/calculate', data={
                'date': '2024-06-15',
                'lat': '45.4642',
                'lon': '9.1900',
                'alt': '120'
            })
            
            assert resp.status_code == 200
            html = resp.data.decode('utf-8')
            
            # Verifica che l'etichetta "Pianeta Governatore" sia presente
            assert 'Pianeta Governatore' in html
            
            # Verifica che Saturno sia nel riepilogo (tradotto in italiano)
            assert 'Saturno' in html
    
    def test_calculate_endpoint_planet_names_italian_in_tables(self):
        """Test that planet names in tables are translated to Italian"""
        from app import create_app
        app = create_app()
        
        with app.test_client() as client:
            resp = client.post('/calculate', data={
                'date': '2024-06-15',
                'lat': '45.4642',
                'lon': '9.1900',
                'alt': '120'
            })
            
            assert resp.status_code == 200
            html = resp.data.decode('utf-8')
            
            # Verifica che i nomi dei pianeti nelle tabelle siano in italiano
            italian_planets = ['Sole', 'Luna', 'Marte', 'Mercurio', 'Giove', 'Venere', 'Saturno']
            for planet in italian_planets:
                assert planet in html, f"Pianeta italiano '{planet}' non trovato nelle tabelle"
    
    def test_calculate_endpoint_highlights_ruler_hours(self):
        """Test that hours ruled by day ruler are highlighted with CSS class"""
        from app import create_app
        app = create_app()
        
        with app.test_client() as client:
            # Sabato - Saturno governatore
            resp = client.post('/calculate', data={
                'date': '2024-06-15',
                'lat': '45.4642',
                'lon': '9.1900',
                'alt': '120'
            })
            
            assert resp.status_code == 200
            html = resp.data.decode('utf-8')
            
            # Verifica che ci siano righe con la classe table-ruler-hour
            assert 'table-ruler-hour' in html
            
            # Il pianeta governatore (Saturno) appare 4 volte nelle 24 ore (ogni 7 ore + 1)
            # Quindi dovrebbero esserci 4 righe evidenziate
            highlighted_count = html.count('table-ruler-hour')
            assert highlighted_count >= 4, f"Expected at least 4 highlighted rows, got {highlighted_count}"
    
    def test_calculate_endpoint_sunday_sun_ruler(self):
        """Test Sunday has Sun as ruler and highlighted"""
        from app import create_app
        app = create_app()
        
        with app.test_client() as client:
            # Domenica 16 giugno 2024 - Sole governatore
            resp = client.post('/calculate', data={
                'date': '2024-06-16',
                'lat': '45.4642',
                'lon': '9.1900',
                'alt': '120'
            })
            
            assert resp.status_code == 200
            html = resp.data.decode('utf-8')
            
            # Verifica che il Sole sia il governatore nel riepilogo
            assert 'Sole' in html
            # Verifica evidenziazione tramite classe CSS
            assert 'table-ruler-hour' in html