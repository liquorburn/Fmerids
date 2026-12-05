import os
from flask import Flask, render_template, request
from datetime import datetime

# Importa la logica di business e le costanti
from core.planetary_logic import calculate_planetary_hours, search_planetary_hours, PLANETS, ZODIAC_SIGNS, MOON_PHASE_BOUNDARIES
from core.constants import PLANET_TRANSLATIONS

def create_app():
    """
    Crea e configura l'istanza dell'applicazione Flask.
    """
    app = Flask(__name__, template_folder='templates', static_folder='static')
    
    # Configurazioni da variabili d'ambiente per la produzione
    app.config['DEBUG'] = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.config['ENV'] = os.environ.get('FLASK_ENV', 'production')
    
    # --- Filtri Jinja2 personalizzati ---
    def format_date_filter(iso_date):
        """Formatta una data ISO in un formato leggibile."""
        if not iso_date: return ''
        d = datetime.fromisoformat(iso_date).date()
        return d.strftime('%A, %d %B %Y')

    def format_time_filter(iso_string):
        """Formatta un orario ISO in HH:MM:SS."""
        if not iso_string: return ''
        return datetime.fromisoformat(iso_string).strftime('%H:%M:%S')

    def format_duration_filter(total_seconds):
        """Formatta una durata in secondi nel formato mm:ss."""
        if not isinstance(total_seconds, (int, float)): return 'N/A'
        minutes = int(total_seconds / 60)
        seconds = int(total_seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"

    def planet_translate_filter(planet_name, translations):
        """Traduce il nome del pianeta in italiano usando il dizionario PLANET_TRANSLATIONS."""
        if not planet_name or not translations:
            return planet_name
        # Il dizionario ha chiavi lowercase (inglese/italiano) -> nome canonico inglese
        # Creiamo un reverse mapping: nome canonico inglese -> nome italiano
        reverse_map = {
            "Saturn": "Saturno",
            "Jupiter": "Giove",
            "Mars": "Marte",
            "Sun": "Sole",
            "Venus": "Venere",
            "Mercury": "Mercurio",
            "Moon": "Luna",
        }
        return reverse_map.get(planet_name, planet_name)

    app.jinja_env.filters['format_date'] = format_date_filter
    app.jinja_env.filters['format_time'] = format_time_filter
    app.jinja_env.filters['format_duration'] = format_duration_filter
    app.jinja_env.filters['planet_translate'] = planet_translate_filter
    # --- Fine Filtri ---


    def get_render_context():
        """Helper per ottenere il contesto comune per il rendering dei template."""
        metadata = {
            "planets": PLANETS,
            "zodiac_signs": [sign[1] for sign in ZODIAC_SIGNS],
            "moon_phases": MOON_PHASE_BOUNDARIES,
            "planet_translations": PLANET_TRANSLATIONS
        }
        return {"metadata": metadata}

    @app.route('/')
    def index():
        """
        Serve la pagina principale dell'applicazione.
        """
        context = get_render_context()
        return render_template('index.html', **context)

    @app.route('/calculate', methods=['POST'])
    def calculate():
        """
        Gestisce il calcolo giornaliero e renderizza i risultati nella pagina principale.
        """
        context = get_render_context()
        try:
            date_str = request.form.get('date')
            lat = float(request.form.get('lat'))
            lon = float(request.form.get('lon'))
            alt = float(request.form.get('alt', 0))
            location_name = request.form.get('location_name', '') 
            
            context.update({
                "date": date_str,
                "lat": lat,
                "lon": lon,
                "alt": alt,
                "location_name": location_name 
            })

            calc_date = datetime.strptime(date_str, '%Y-%m-%d').date()

            results = calculate_planetary_hours(
                calculation_date=calc_date,
                latitude=lat,
                longitude=lon,
                elevation=alt
            )
            
            if "error" in results:
                context['error'] = results['error']
            else:
                results['location_name'] = location_name if location_name else f"Lat: {lat:.4f}, Lon: {lon:.4f}, Alt: {alt:.0f}m"
                context['results'] = results
        except (ValueError, TypeError) as e:
            context['error'] = f"Dati non validi: {e}"

        return render_template('index.html', **context)

    @app.route('/search', methods=['GET'])
    def search():
        """
        Gestisce la ricerca avanzata con paginazione e renderizza i risultati.
        """
        context = get_render_context()
        # Inizializza sempre search_results per garantire che il template si comporti correttamente
        context['search_results'] = {
            "results_for_page": [], "total_results": 0, "total_pages": 1,
            "current_page": 1, "items_per_page": 15
        }
        
        try:
            # Parametri di paginazione
            page = request.args.get('page', 1, type=int)
            items_per_page = request.args.get('items_per_page', 15, type=int)
            context['search_results']['items_per_page'] = items_per_page

            # Parametri di ricerca
            planet = request.args.get('planet')
            sign = request.args.get('sign')
            moon_phase = request.args.get('moon_phase')
            
            # Coordinate
            lat = request.args.get('lat', type=float)
            lon = request.args.get('lon', type=float)
            alt = request.args.get('alt', type=float) 
            location_name = request.args.get('location_name', '') 

            if lat is None or lon is None:
                context['error'] = "Latitudine e Longitudine sono obbligatorie per la ricerca."
                return render_template('index.html', **context)
            
            if alt is None:
                alt = 0

            # Se non è stato specificato nessun criterio, non eseguire la ricerca
            if not any([planet, sign, moon_phase]):
                 context['error'] = "Seleziona almeno un criterio di ricerca."
                 return render_template('index.html', **context)

            all_results = search_planetary_hours(
                lat=lat,
                lon=lon,
                alt=alt,
                planet=planet or None,
                sign=sign or None,
                moon_phase=moon_phase or None,
                location_name=location_name 
            )
            
            total_results = len(all_results)
            total_pages = (total_results + items_per_page - 1) // items_per_page or 1
            
            start = (page - 1) * items_per_page
            end = start + items_per_page
            results_for_page = all_results[start:end]

            context['search_results'].update({
                "results_for_page": results_for_page,
                "total_results": total_results,
                "total_pages": total_pages,
                "current_page": page,
            })

        except (ValueError, TypeError) as e:
            context['error'] = f"Dati di ricerca non validi: {e}"

        return render_template('index.html', **context)


    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)