"""Tests for Flask API endpoints"""
import json
from datetime import date
import pytest


class TestIndexRoute:
    """Tests for the main index route"""
    
    def test_index_get(self, app):
        """Test GET / returns 200 and renders template"""
        response = app.get('/')
        assert response.status_code == 200
        assert b'Fmerids' in response.data or b'planet' in response.data.lower()
    
    def test_index_context_contains_metadata(self, app):
        """Test that index template receives required metadata"""
        response = app.get('/')
        assert response.status_code == 200
        assert b'Saturn' in response.data
        assert b'Jupiter' in response.data
        assert b'Ariete' in response.data
        assert b'Luna Nuova' in response.data


class TestCalculateRoute:
    """Tests for the /calculate POST endpoint"""
    
    def test_calculate_valid_input(self, app):
        """Test calculation with valid input"""
        data = {
            'date': '2025-01-15',
            'lat': '41.9028',
            'lon': '12.4964',
            'alt': '20',
            'location_name': 'Roma'
        }
        response = app.post('/calculate', data=data)
        assert response.status_code == 200
        assert b'results' in response.data or b'planetary_hours' in response.data
    
    def test_calculate_missing_required_fields(self, app):
        """Test calculation with missing required fields"""
        data = {
            'date': '2025-01-15',
        }
        response = app.post('/calculate', data=data)
        assert response.status_code == 200
        assert b'error' in response.data.lower() or b'errore' in response.data.lower()
    
    def test_calculate_invalid_coordinates(self, app):
        """Test calculation with invalid coordinates"""
        data = {
            'date': '2025-01-15',
            'lat': '91',
            'lon': '12.4964',
            'alt': '20'
        }
        response = app.post('/calculate', data=data)
        assert response.status_code == 200
        assert b'error' in response.data.lower()
    
    def test_calculate_invalid_date(self, app):
        """Test calculation with invalid date"""
        data = {
            'date': 'not-a-date',
            'lat': '41.9028',
            'lon': '12.4964',
            'alt': '20'
        }
        response = app.post('/calculate', data=data)
        assert response.status_code == 200
        assert b'error' in response.data.lower()
    
    def test_calculate_polar_region(self, app):
        """Test calculation for polar region (should show error)"""
        data = {
            'date': '2025-06-21',
            'lat': '90',
            'lon': '0',
            'alt': '0'
        }
        response = app.post('/calculate', data=data)
        assert response.status_code == 200
        assert b'error' in response.data.lower() or b'polare' in response.data.lower()


class TestSearchRoute:
    """Tests for the /search GET endpoint"""
    
    def test_search_valid_input(self, app):
        """Test search with valid input"""
        response = app.get('/search?planet=Mercury&lat=41.9028&lon=12.4964&alt=20')
        assert response.status_code == 200
        assert b'search_results' in response.data or b'results' in response.data
    
    def test_search_missing_coordinates(self, app):
        """Test search without required coordinates"""
        response = app.get('/search?planet=Mercury')
        assert response.status_code == 200
        assert b'error' in response.data.lower()
    
    def test_search_no_criteria(self, app):
        """Test search without any filter criteria"""
        response = app.get('/search?lat=41.9028&lon=12.4964&alt=20')
        assert response.status_code == 200
        assert b'error' in response.data.lower()
    
    def test_search_italian_planet_names(self, app):
        """Test search with Italian planet names"""
        response = app.get('/search?planet=Mercurio&lat=41.9028&lon=12.4964&alt=20')
        assert response.status_code == 200
    
    def test_search_english_planet_names(self, app):
        """Test search with English planet names"""
        response = app.get('/search?planet=Mercury&lat=41.9028&lon=12.4964&alt=20')
        assert response.status_code == 200
    
    def test_search_pagination(self, app):
        """Test search pagination parameters"""
        response = app.get('/search?planet=Sun&lat=41.9028&lon=12.4964&alt=20&page=1&items_per_page=5')
        assert response.status_code == 200
    
    def test_search_combined_filters(self, app):
        """Test search with multiple filters"""
        response = app.get(
            '/search?planet=Sun&sign=Capricorno&moon_phase=Gibbosa%20Calante'
            '&lat=41.9028&lon=12.4964&alt=20'
        )
        assert response.status_code == 200


class TestJinjaFilters:
    """Tests for custom Jinja2 filters"""
    
    def test_format_date_filter(self, app):
        """Test date formatting filter"""
        with app.application.app_context():
            from app import create_app
            app_instance = create_app()
            with app_instance.test_request_context():
                template = app_instance.jinja_env.from_string("{{ '2025-01-15' | format_date }}")
                result = template.render()
                assert '15' in result
                assert 'gennaio' in result.lower() or 'January' in result
    
    def test_format_time_filter(self, app):
        """Test time formatting filter"""
        with app.application.app_context():
            from app import create_app
            app_instance = create_app()
            with app_instance.test_request_context():
                template = app_instance.jinja_env.from_string("{{ '2025-01-15T12:30:45' | format_time }}")
                result = template.render()
                assert '12:30:45' in result
    
    def test_format_duration_filter(self, app):
        """Test duration formatting filter"""
        with app.application.app_context():
            from app import create_app
            app_instance = create_app()
            with app_instance.test_request_context():
                template = app_instance.jinja_env.from_string("{{ 3665 | format_duration }}")
                result = template.render()
                assert '61:05' in result
                
                template = app_instance.jinja_env.from_string("{{ 7200 | format_duration }}")
                result = template.render()
                assert '120:00' in result