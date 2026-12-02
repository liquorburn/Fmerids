import os
import math
import pytz
from datetime import datetime, timedelta, date
from timezonefinder import TimezoneFinder
from skyfield.api import load, Topos
from skyfield.almanac import find_discrete, risings_and_settings
from skyfield.framelib import ecliptic_frame

# Importa le costanti astrologiche
from .constants import (
    PLANETS, RULERS, ZODIAC_SIGNS, MOON_PHASES,
    PHASE_TRANSLATIONS, PLANET_TRANSLATIONS, LUNAR_HOUSES
)

# Singleton per TimezoneFinder per evitare re-inizializzazioni costose (~0.7s ciascuna)
_tf = TimezoneFinder()

# --- Caricamento effemeridi Skyfield (una sola volta a livello modulo) ---
_EPHEMERIS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'data', 'de421.bsp')
try:
    _EPHEMERIS = load(_EPHEMERIS_PATH)
except Exception:
    # Fallback: scarica se non presente (richiede connessione internet)
    _EPHEMERIS = load('de421.bsp')

_SUN = _EPHEMERIS['sun']
_MOON = _EPHEMERIS['moon']
_EARTH = _EPHEMERIS['earth']
_TS = load.timescale()

# Mapping nomi pianeti Skyfield (usano barycenter per pianeti esterni)
_PLANET_MAP = {
    'Saturn': _EPHEMERIS['saturn barycenter'],
    'Jupiter': _EPHEMERIS['jupiter barycenter'],
    'Mars': _EPHEMERIS['mars barycenter'],
    'Sun': _SUN,
    'Venus': _EPHEMERIS['venus barycenter'],
    'Mercury': _EPHEMERIS['mercury barycenter'],
    'Moon': _MOON,
}

# Costanti per fasi lunari (elongazione in frazione 0-1)
_MOON_PHASE_BOUNDARIES = [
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

# Sequenza pianeti per giorno lunare (tithi) - nomi italiani
_LUNAR_DAY_PLANETS = ["Sole", "Marte", "Giove", "Saturno", "Luna", "Mercurio", "Venere"]

# Boundary longitudini per le 28 case lunari (mansion) - basate su case lunari.txt
# Ogni tupla: (longitudine_inizio_gradi, numero_casa)
# Le longitudini sono in gradi decimali eclittici (0-360)
_LUNAR_HOUSE_BOUNDARIES = [
    (0.0, 1),       # Alnath - Ariete 0°00'
    (12.85, 2),     # Allothaim - Ariete 12°51' = 12 + 51/60 = 12.85
    (25.7167, 3),   # Alchaomazon - Ariete 25°43' = 25 + 43/60 ≈ 25.7167
    (38.5667, 4),   # Aldebaran - Toro 8°34' = 30 + 8.5667 = 38.5667
    (51.4333, 5),   # Alchataya - Toro 21°26' = 30 + 21.4333 = 51.4333
    (64.2833, 6),   # Alhanna - Gemelli 4°17' = 60 + 4.2833 = 64.2833
    (77.15, 7),     # Aldimiach - Gemelli 17°09' = 60 + 17.15 = 77.15
    (90.0, 8),      # Alnaza - Cancro 0°00'
    (102.85, 9),    # Archaam - Cancro 12°51' = 90 + 12.85 = 102.85
    (115.7167, 10), # Algelioche - Cancro 25°43' = 90 + 25.7167 = 115.7167
    (128.5667, 11), # Azobra - Leone 8°34' = 120 + 8.5667 = 128.5667
    (141.4333, 12), # Alzarpha - Leone 21°26' = 120 + 21.4333 = 141.4333
    (154.2833, 13), # Alhayre - Vergine 4°17' = 150 + 4.2833 = 154.2833
    (167.15, 14),   # Achuret - Vergine 17°09' = 150 + 17.15 = 167.15
    (180.0, 15),    # Agrapha - Bilancia 0°00'
    (192.85, 16),   # Azubene - Bilancia 12°51' = 180 + 12.85 = 192.85
    (205.7167, 17), # Alchil - Bilancia 25°43' = 180 + 25.7167 = 205.7167
    (218.5667, 18), # Alchas - Scorpione 8°34' = 210 + 8.5667 = 218.5667
    (231.4333, 19), # Allatha - Scorpione 21°26' = 210 + 21.4333 = 231.4333
    (244.2833, 20), # Abnahaya - Sagittario 4°17' = 240 + 4.2833 = 244.2833
    (257.15, 21),   # Abeda - Sagittario 17°09' = 240 + 17.15 = 257.15
    (270.0, 22),    # Sadahacha - Capricorno 0°00'
    (282.85, 23),   # Sabadola - Capricorno 12°51' = 270 + 12.85 = 282.85
    (295.7167, 24), # Sadabath - Capricorno 25°43' = 270 + 25.7167 = 295.7167
    (308.5667, 25), # Sadalabra - Aquario 8°34' = 300 + 8.5667 = 308.5667
    (321.4333, 26), # Alpharg - Aquario 21°26' = 300 + 21.4333 = 321.4333
    (334.2833, 27), # Alcharya - Pesci 4°17' = 330 + 4.2833 = 334.2833
    (347.15, 28),   # Albotham - Pesci 17°09' = 330 + 17.15 = 347.15
]


def _normalize_time(dt, tz):
    """Normalizza un datetime rispetto a un fuso orario pytz per gestire cambi ora legale (DST)."""
    if hasattr(tz, 'normalize'):
        try:
            return tz.normalize(dt)
        except Exception:
            pass
    return dt


def _datetime_to_skyfield_time(dt: datetime):
    """Converte datetime (aware o naive) in skyfield Time."""
    if dt.tzinfo is None:
        # Assume UTC se naive
        dt = dt.replace(tzinfo=pytz.utc)
    utc_dt = dt.astimezone(pytz.utc)
    return _TS.utc(utc_dt.year, utc_dt.month, utc_dt.day, utc_dt.hour, utc_dt.minute, utc_dt.second + utc_dt.microsecond / 1e6)


def _get_observer(latitude: float, longitude: float, elevation: float):
    """Crea un osservatore topocentrico Skyfield (Topos)."""
    return Topos(
        latitude_degrees=latitude,
        longitude_degrees=longitude,
        elevation_m=elevation
    )


def _get_earth_plus_observer(latitude: float, longitude: float, elevation: float):
    """Crea Earth + Topos per calcoli di posizione."""
    return _EARTH + Topos(
        latitude_degrees=latitude,
        longitude_degrees=longitude,
        elevation_m=elevation
    )

def get_planet_position_status(observer, planet_name: str, calculation_time: datetime) -> str:
    """Calcola se un pianeta è sopra o sotto l'orizzonte usando Skyfield."""
    try:
        t = _datetime_to_skyfield_time(calculation_time)
        planet = _PLANET_MAP.get(planet_name)
        if planet is None:
            return "N/D"
        
        astrometric = observer.at(t).observe(planet).apparent()
        alt, az, dist = astrometric.altaz()
        return "&#x2713;" if alt.degrees > 0 else ""
    except Exception:
        return "N/D"


def is_moon_visible(observer, calculation_time: datetime) -> bool:
    """Calcola se la Luna è sopra l'orizzonte usando Skyfield."""
    try:
        t = _datetime_to_skyfield_time(calculation_time)
        astrometric = observer.at(t).observe(_MOON).apparent()
        alt, az, dist = astrometric.altaz()
        return bool(alt.degrees > 0)  # Convert numpy bool to Python bool
    except Exception:
        return False


def get_zodiac_sign(calculation_time: datetime) -> str:
    """Calcola il segno zodiacale basandosi sulla posizione del Sole usando Skyfield."""
    try:
        t = _datetime_to_skyfield_time(calculation_time)
        astrometric = _EARTH.at(t).observe(_SUN).apparent()
        # Coordinate eclittiche
        lat, lon, dist = astrometric.frame_latlon(ecliptic_frame)
        lon_degrees = (lon.degrees % 360.0) % 360.0
        
        for lon_deg, sign in reversed(ZODIAC_SIGNS):
            if lon_degrees >= lon_deg:
                return sign
    except Exception as e:
        print(f"ERROR in get_zodiac_sign: {e}")
        return "Unknown"
    return "Unknown"

def _compute_moon_data(t, observer=None):
    """Calcola tutti i dati lunari per un dato tempo Skyfield."""
    # Posizione Luna
    moon_astrometric = _EARTH.at(t).observe(_MOON).apparent()
    ecl_lat, ecl_lon, moon_dist = moon_astrometric.frame_latlon(ecliptic_frame)
    moon_lon_deg = (ecl_lon.degrees % 360.0) % 360.0
    
    # Posizione Sole
    sun_astrometric = _EARTH.at(t).observe(_SUN).apparent()
    _, sun_ecl_lon, _ = sun_astrometric.frame_latlon(ecliptic_frame)
    sun_lon_deg = (sun_ecl_lon.degrees % 360.0) % 360.0
    
    # Elongazione Luna-Sole
    elongation = (moon_lon_deg - sun_lon_deg) % 360.0
    lunation = elongation / 360.0
    
    # Fase lunare per nome
    phase_name = "Sconosciuta"
    for low, high, name in _MOON_PHASE_BOUNDARIES:
        if low <= lunation < high:
            phase_name = name
            break
    
    # Illuminazione (formula corretta: k = (1 - cos(elongation)) / 2)
    # A elongazione 0° (Novilunio): cos(0)=1 -> (1-1)/2 = 0%
    # A elongazione 180° (Plenilunio): cos(180)=-1 -> (1-(-1))/2 = 100%
    illumination = round((1 - math.cos(math.radians(elongation))) * 50, 1)
    
    # Età lunare: tempo dall'ultimo novilunio
    synodic_month = 29.53058867  # giorni
    age_days = lunation * synodic_month
    
    days = int(age_days)
    hours_raw = (age_days - days) * 24
    hours = int(hours_raw)
    minutes = int((hours_raw - hours) * 60)
    lunar_age_str = f"{days}g {hours}h {minutes}m"
    
    # Giorno lunare (tithi) - basato su elongazione / 12°
    lunar_day = int(elongation // 12) + 1
    lunar_day = min(max(lunar_day, 1), 30)
    lunar_day_planet = _LUNAR_DAY_PLANETS[(lunar_day - 1) % 7]
    
    # Casa lunare (1-28) basata su longitudine eclittica Luna usando i confini tradizionali
    house_num = 1
    for boundary_lon, h_num in reversed(_LUNAR_HOUSE_BOUNDARIES):
        if moon_lon_deg >= boundary_lon:
            house_num = h_num
            break
    lunar_house = LUNAR_HOUSES.get(house_num, {"name": "N/D", "desc": "", "governor": "N/D", "degrees": "N/D"})
    
    # Longitudine Luna nel segno per UI
    sign_index = int(moon_lon_deg / 30.0) % 12
    sign_name = ZODIAC_SIGNS[sign_index][1]
    deg_in_sign = moon_lon_deg % 30.0
    minutes_in_sign = (deg_in_sign - int(deg_in_sign)) * 60.0
    moon_lon_str = f"{sign_name} {int(deg_in_sign)}°{int(minutes_in_sign):02d}'"
    
    # Visibilità Luna
    is_visible = False
    if observer:
        alt, az, dist = observer.at(t).observe(_MOON).apparent().altaz()
        is_visible = alt.degrees > 0
    
    return {
        "phase": phase_name,
        "illumination": illumination,
        "lunar_age": lunar_age_str,
        "lunar_day": lunar_day,
        "lunar_day_planet": lunar_day_planet,
        "lunar_house": lunar_house,
        "is_visible": is_visible,
        "moon_longitude": moon_lon_str,
        "elongation": elongation,
        "moon_lon_deg": moon_lon_deg,
    }


def get_moon_phase(calculation_time: datetime, observer=None) -> dict:
    """Calcola la fase lunare, l'età della luna, il giorno lunare e casa lunare per un orario specifico."""
    try:
        t = _datetime_to_skyfield_time(calculation_time)
        return _compute_moon_data(t, observer)
    except Exception as e:
        print(f"ERROR in get_moon_phase: {e}")
        return {
            "phase": "Sconosciuta", 
            "illumination": 0,
            "lunar_age": "N/D",
            "lunar_day": "N/D", 
            "lunar_day_planet": "N/D", 
            "lunar_house": {"name": "N/D", "desc": "", "governor": "N/D", "degrees": "N/D"},
            "is_visible": False,
            "moon_longitude": "N/D",
            "error": str(e)
        }

def _calculate_sun_times_skyfield(calculation_date: date, latitude: float, longitude: float, elevation: float, local_tz):
    """Calcola alba, tramonto e alba del giorno dopo usando Skyfield."""
    topos = _get_observer(latitude, longitude, elevation)
    
    # Intervallo: mezzanotte locale del giorno a mezzanotte del giorno dopo
    midnight_local = datetime.combine(calculation_date, datetime.min.time())
    if hasattr(local_tz, 'localize'):
        midnight_aware = local_tz.localize(midnight_local)
    else:
        midnight_aware = midnight_local.replace(tzinfo=local_tz)
    
    t0 = _datetime_to_skyfield_time(midnight_aware)
    t1 = _datetime_to_skyfield_time(midnight_aware + timedelta(days=2))
    
    # Funzione per albe/tramonti - risings_and_settings richiede un Topos
    f = risings_and_settings(_EPHEMERIS, _SUN, topos)
    times, events = find_discrete(t0, t1, f)
    
    sunrise = None
    sunset = None
    sunrise_tomorrow = None
    
    for t_event, event in zip(times, events):
        dt_utc = t_event.utc_datetime().replace(tzinfo=pytz.utc)
        dt_local = dt_utc.astimezone(local_tz)
        
        if event == 1:  # Rising (alba)
            if dt_local.date() == calculation_date and sunrise is None:
                sunrise = dt_local
            elif dt_local.date() == calculation_date + timedelta(days=1) and sunrise_tomorrow is None:
                sunrise_tomorrow = dt_local
        elif event == 0:  # Setting (tramonto)
            if dt_local.date() == calculation_date and sunset is None:
                sunset = dt_local
    
    return sunrise, sunset, sunrise_tomorrow


def calculate_planetary_hours(calculation_date: date, latitude: float, longitude: float, elevation: float) -> dict:
    """
    Calcola le ore planetarie per una data e una posizione geografica specifiche.
    Usa Skyfield per tutti i calcoli astronomici.
    """
    try:
        # 1. Trova il fuso orario corretto per le coordinate date
        timezone_str = _tf.timezone_at(lng=longitude, lat=latitude)
        if not timezone_str:
            timezone_str = "UTC"
        local_tz = pytz.timezone(timezone_str)

        # 2. Osservatore Skyfield (Earth + Topos per calcoli di posizione)
        observer = _get_earth_plus_observer(latitude, longitude, elevation)

        # 3. Calcolo alba e tramonto con Skyfield nel fuso orario locale
        sunrise, sunset, sunrise_tomorrow = _calculate_sun_times_skyfield(
            calculation_date, latitude, longitude, elevation, local_tz
        )
        
        if sunrise is None or sunset is None or sunrise_tomorrow is None:
            raise ValueError("Impossibile calcolare alba/tramonto per questa località e data (regione polare?)")

        # 4. Calcolo durata ore diurne e notturne
        day_duration = sunset - sunrise
        night_duration = sunrise_tomorrow - sunset
        
        day_hour_duration = day_duration / 12
        night_hour_duration = night_duration / 12

        # 5. Determinare il pianeta reggente del giorno
        day_of_week = calculation_date.strftime("%A")
        first_hour_planet = RULERS[day_of_week]
        
        # Trova l'indice di partenza nell'ordine Caldeo
        start_index = PLANETS.index(first_hour_planet)
        
        planetary_hours = []
        
        # 6. Calcolo ore diurne
        current_time = sunrise
        for i in range(12):
            planet_name = PLANETS[(start_index + i) % 7]
            hour_start = _normalize_time(current_time, local_tz)
            hour_midpoint = _normalize_time(current_time + (day_hour_duration / 2), local_tz)
            
            # Skyfield usa UTC
            position_status = get_planet_position_status(observer, planet_name, hour_midpoint)
            moon_visible = is_moon_visible(observer, hour_midpoint)
            
            planetary_hours.append({
                "hour": i + 1,
                "type": "Day",
                "start_time": hour_start.isoformat(),
                "planet": planet_name,
                "planet_position_status": position_status,
                "is_moon_visible": moon_visible
            })
            current_time += day_hour_duration

        # 7. Calcolo ore notturne
        current_time = sunset
        for i in range(12):
            planet_name = PLANETS[(start_index + 12 + i) % 7]
            hour_start = _normalize_time(current_time, local_tz)
            hour_midpoint = _normalize_time(current_time + (night_hour_duration / 2), local_tz)
            
            position_status = get_planet_position_status(observer, planet_name, hour_midpoint)
            moon_visible = is_moon_visible(observer, hour_midpoint)

            planetary_hours.append({
                "hour": i + 13,
                "type": "Night",
                "start_time": hour_start.isoformat(),
                "planet": planet_name,
                "planet_position_status": position_status,
                "is_moon_visible": moon_visible
            })
            current_time += night_hour_duration
            
        # 8. Calcolo dati aggiuntivi
        # Segno zodiacale all'alba
        zodiac_sign = get_zodiac_sign(sunrise)
        # Fase lunare al midpoint della prima ora diurna (rappresentativa del giorno)
        first_hour_midpoint = sunrise + (day_hour_duration / 2)
        moon_phase_info = get_moon_phase(first_hour_midpoint, observer)

        return {
            "date": calculation_date.isoformat(),
            "location": {"latitude": latitude, "longitude": longitude, "elevation": elevation, "timezone": timezone_str},
            "sun_info": {
                "sunrise": sunrise.isoformat(),
                "sunset": sunset.isoformat()
            },
            "durations": {
                "day_hour_seconds": day_hour_duration.total_seconds(),
                "night_hour_seconds": night_hour_duration.total_seconds()
            },
            "zodiac_sign": zodiac_sign,
            "moon_phase": moon_phase_info,
            "planetary_hours": planetary_hours
        }

    except Exception as e:
        import traceback
        print(f"Error in calculate_planetary_hours: {e}")
        traceback.print_exc()
        return {"error": "An error occurred during calculation. This might be due to the location being in a polar region where the sun does not set or rise."}


def search_planetary_hours(lat, lon, alt, planet=None, sign=None, moon_phase=None, location_name=""):
    """
    Cerca le ore planetarie che corrispondono ai criteri specificati nei prossimi 30 giorni.
    Supporta filtri sia in italiano che in inglese.
    """
    today = date.today()
    one_month_from_now = today + timedelta(days=30)
    current_date = today
    
    # Normalizza i criteri di ricerca per supportare sia italiano che inglese
    norm_moon_phase = None
    if moon_phase:
        norm_moon_phase = PHASE_TRANSLATIONS.get(moon_phase.strip().lower(), moon_phase.strip())
        
    norm_planet = None
    if planet:
        norm_planet = PLANET_TRANSLATIONS.get(planet.strip().lower(), planet.strip())

    norm_sign = sign.strip() if sign else None

    found_hours = []

    while current_date < one_month_from_now:
        daily_data = calculate_planetary_hours(current_date, lat, lon, alt)
        
        if "error" in daily_data:
            # Salta i giorni con errori (es. regioni polari)
            current_date += timedelta(days=1)
            continue

        # Controlla le condizioni a livello giornaliero (segno, fase lunare)
        sign_match = (not norm_sign) or (daily_data.get('zodiac_sign') == norm_sign)
        moon_match = (not norm_moon_phase) or (daily_data.get('moon_phase', {}).get('phase') == norm_moon_phase)

        if sign_match and moon_match:
            # Se le condizioni giornaliere sono soddisfatte, controlla le ore
            for hour in daily_data['planetary_hours']:
                planet_match = (not norm_planet) or (hour.get('planet') == norm_planet)
                
                if planet_match:
                    # Determina la durata corretta per l'ora trovata
                    duration_seconds = 0
                    if hour['type'] == 'Day':
                        duration_seconds = daily_data['durations']['day_hour_seconds']
                    else: # Night
                        duration_seconds = daily_data['durations']['night_hour_seconds']

                    # Se anche la condizione oraria è soddisfatta, aggiungi ai risultati
                    found_hours.append({
                        "date": daily_data['date'],
                        "start_time": hour['start_time'],
                        "planet": hour['planet'],
                        "type": hour['type'],
                        "duration_seconds": duration_seconds,
                        "zodiac_sign": daily_data.get('zodiac_sign'),
                        "moon_phase": daily_data.get('moon_phase'),
                        "planet_position_status": hour.get('planet_position_status', 'N/D'),
                        "is_moon_visible": hour.get('is_moon_visible', False),
                        "search_location_data": { # Add location data here
                            "latitude": lat,
                            "longitude": lon,
                            "elevation": alt,
                            "name": location_name
                        }
                    })
        
        current_date += timedelta(days=1)
        
    return found_hours

