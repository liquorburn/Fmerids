# Fmerids - Documentazione del Progetto

## 1. Sommario

**Fmerids** è un'applicazione web per il calcolo e la ricerca delle ore planetarie. L'applicazione fornisce dati accurati basati su data e coordinate geografiche, calcolando le ore planetarie, il segno zodiacale del Sole e la fase lunare.

L'architettura è basata su un backend Python/Flask che utilizza il motore di templating Jinja2 per renderizzare l'interfaccia utente lato server.

## 2. Architettura e Tecnologie

L'applicazione adotta un'architettura monolitica con rendering lato server (Server-Side Rendering).

### Backend
- **Tecnologie:** Python 3, Flask, Jinja2.
- **Server WSGI di Produzione:** Gunicorn.
- **Librerie Chiave:**
    - `skyfield`: Utilizzata per i calcoli astronomici di precisione (posizioni planetarie, eclittiche, fasi lunari, visibilità, alba/tramonto). Sostituisce `pyephem` (deprecato).
    - `astral`: Mantenuta come dipendenza transitiva ma non più usata direttamente per alba/tramonto (Skyfield gestisce tutto).
    - `timezonefinder`: Utilizzata per determinare il fuso orario corretto dalle coordinate geografiche.
    - `pytz`: Per la gestione e la conversione dei fusi orari.
- **Logica di Business:**
    - La logica di calcolo risiede in `core/planetary_logic.py`. **Correzione chiave**: I calcoli ora vengono eseguiti nel fuso orario locale della posizione geografica fornita, risolvendo il problema dei calcoli basati su UTC. **Migrazione a Skyfield completata**: Rimosso `pyephem`, adottato `skyfield` con effemeridi JPL DE421 per tutti i calcoli (posizioni planetarie, segni zodiacali, fasi lunari, case lunari, tithi, visibilità, alba/tramonto).
    - La gestione dei luoghi (CRUD) è in `core/locations_logic.py`.
- **Routing e Rendering:**
    - Le rotte sono definite in `app.py` e gestiscono le richieste HTTP, servendo pagine HTML complete tramite `render_template()`.

### Frontend
- **Tecnologie:** HTML5, CSS3 (Bootstrap 5), JavaScript (ES6+).
- **Templating:**
    - L'intera UI è gestita tramite template Jinja2 (`backend/templates`), con `base.html` come scheletro principale.
- **Logica Client-Side:**
    - `main.js`: Gestisce le interazioni dinamiche, inclusa la funzionalità CRUD per i "Luoghi Salvati" e la logica per il cambio di tema.
    - `apiService.js`: Utilizzato esclusivamente per le chiamate API relative alla gestione dei luoghi.
- **Theming Dinamico (Nuova Funzionalità):**
    - È stato implementato un selettore di temi che consente all'utente di scegliere tra diverse palette di colori in stile "dark".
    - La scelta viene salvata nel `localStorage` del browser per persistere tra le sessioni.
    - I temi sono definiti in file CSS separati (`palette_*.css`) che contengono variabili CSS, caricate dinamicamente.

### Struttura delle Directory (Aggiornata)
```
/fmerids/
├── backend/
│   ├── app.py
│   ├── Dockerfile
│   ├── requirements.txt      # Aggiornato con timezonefinder e pytz
│   ├── core/
│   │   ├── planetary_logic.py
│   │   └── locations_logic.py
│   ├── api/
│   │   └── ...
│   ├── static/
│   │   ├── css/
│   │   │   ├── style.css
│   │   │   ├── palette_violet_eclipse.css   # Nuovo
│   │   │   ├── palette_crimson_noir.css     # Nuovo
│   │   │   └── palette_enchanted_forest.css # Nuovo
│   │   └── js/
│   │       ├── main.js
│   │       └── apiService.js
│   └── templates/
│       ├── base.html
│       └── ... (altri template)
└── GEMINI.md
```

## 3. Funzionalità Dettagliate

### Calcolo delle Ore Planetarie
- **Correttezza del Fuso Orario**: L'applicazione determina automaticamente il fuso orario locale basato sulle coordinate geografiche inserite, garantendo che l'ora di alba, tramonto e, di conseguenza, tutte le ore planetarie siano precise per quella località.

### Bug Fix (01/12/2026)
- **Fix Critico**: Risolto `NameError: name 'RULERS' is not defined` in `core/planetary_logic.py`. Le costanti astrologiche (`PLANETS`, `RULERS`, `ZODIAC_SIGNS`, `MOON_PHASES`, `PHASE_TRANSLATIONS`, `PLANET_TRANSLATIONS`, `LUNAR_HOUSES`) definite in `core/constants.py` non venivano importate. Aggiunto import relativo `from .constants import ...` all'inizio del modulo.

### Migrazione a Skyfield (01/12/2026)
- **Migrazione completa da PyEphem a Skyfield** in `core/planetary_logic.py`:
  - Rimosso `ephem` (PyEphem deprecato) e `astral` per calcoli astronomici diretti
  - Adottato `skyfield` con effemeridi JPL DE421 (`data/de421.bsp`) per tutti i calcoli
  - **Alba/Tramonto**: Ora calcolati con `skyfield.almanac.risings_and_settings()` + `find_discrete()` (più precisi, niente dipendenza da Astral/PyEphem)
  - **Posizioni planetarie/visibilità**: Calcolate con `observer.at(t).observe(planet).apparent().altaz()` (include rifrazione atmosferica standard)
  - **Segno zodiacale**: Longitudine eclittica del Sole via `frame_latlon(ecliptic_frame)`
  - **Fase lunare**: Elongazione eclittica Luna-Sole, illuminazione via formula `(1+cos(elong))/2`, età lunare, giorno lunare (tithi = elongazione/12°), casa lunare (28 mansioni)
  - **Performance**: Effemeridi caricate una volta a livello modulo (`_EPHEMERIS`, `_TS`, `_PLANET_MAP`), non a ogni chiamata
  - Rimosso `ephem` da `requirements.txt`

### Personalizzazione dell'Interfaccia
- **Selettore di Temi**: Nella barra di navigazione è presente un menu a discesa che permette di cambiare l'aspetto della UI. Le opzioni includono:
    - **Default Dark**: Il tema scuro standard di Bootstrap.
    - **Violet Eclipse**: Un tema scuro con accenti viola.
    - **Crimson Noir**: Un tema scuro con accenti rosso cremisi.
    - **Enchanted Forest**: Un tema scuro con accenti verde foresta.
- La scelta del tema viene salvata localmente nel browser.

*(Le altre funzionalità rimangono invariate)*

## 4. Deployment in Produzione
(La documentazione per il deployment con Docker e Gunicorn rimane invariata, ma è importante notare che le nuove dipendenze in `requirements.txt` verranno installate automaticamente durante la build dell'immagine Docker.)

**Nota:** Il comando `CMD` nel `Dockerfile` rimane valido. Le nuove dipendenze verranno installate dal `RUN pip install`.


## TODO / KNOWN BUGS
- ~~BUG Nei risultati di ricerca, la fase lunare indicata si riferisce al giorno e non all'ora. la funzione "get_moon_phase()" deve ricevere sempre come parametro data/ora.~~ **RISOLUTO**: `get_moon_phase()` ora accetta `calc_time_utc` e calcola fase, tithi, casa lunare e visibilità per l'orario specifico (midpoint di ogni ora planetaria).)

## 5. Test Suite (Aggiunto 02/12/2026)

### Suite di Test Completa
È stata implementata una suite di test esaustiva in `backend/tests/` che copre tutte le funzionalità critiche dell'applicazione.

#### Struttura dei Test
```
backend/tests/
├── __init__.py              # Package marker
├── conftest.py              # Fixtures condivise e dati di riferimento
├── test_planetary_logic.py  # Test unitari per la logica di calcolo (38 test)
└── test_api.py              # Test di integrazione per API Flask (16 test)
```

#### Configurazione
- **Framework**: pytest con configurazione in `pytest.ini`
- **Fixtures**: Riutilizzabili tramite `conftest.py` (località, date chiave, validatori)
- **Esecuzione**: `python -m pytest tests/ -v`

#### Copertura dei Test (54 test totali)

**test_planetary_logic.py (38 test):**
1. **TestCalculatePlanetaryHours** (4 test):
   - Calcolo base per Roma
   - Verifica regolo planetario per ogni giorno della settimana
   - Sequenza completa di Chaldean (24 ore) per ogni giorno
   - Calcoli per località multiple (Roma, NY, Tokyo, Sydney, Londra)

2. **TestEquinoxSolsticeDates** (3 test):
   - Equinozi e solstizi 2025
   - Gestione regioni polari
   - Coerenza durate giorno/notte

3. **TestMoonCalculations** (6 test):
   - Formula illuminazione nei punti chiave (0%, 50%, 100%, 50%, 0%)
   - Boundary delle fasi lunari (continuità 0-1, 9 fasi)
   - Calcolo giorno lunare (tithi) da elongazione
   - Sequenza pianeti giorno lunare (Sole→Marte→Giove→Saturno→Luna→Mercurio→Venere)
   - Completezza 28 case lunari con boundary tradizionali
   - Accuratezza lookup case lunari (boundary note note)

4. **TestZodiacSignCalculation** (2 test):
   - Segno zodiacale all'alba per equinozi/solstizi
   - Copertura tutti i 12 segni durante l'anno

5. **TestSearchPlanetaryHours** (7 test):
   - Filtro per pianeta, segno, fase lunare
   - Filtri combinati
   - Traduzione italiano/inglese (Mercurio/Mercury, ecc.)
   - Ordinamento cronologico risultati
   - Metadati località nei risultati

6. **TestEdgeCasesAndErrorHandling** (4 test):
   - Tipo data non valido
   - Coordinate non valide (lat > 90, lon > 180)
   - Altezza elevata (Everest 8848m)
   - Boundary Capodanno (31/12 → 1/1)

7. **TestInternalFunctions** (5 test):
   - Conversione datetime UTC/locale → Skyfield time
   - Creazione observer
   - Status posizione pianeta (visibilità)
   - Visibilità Luna

8. **TestConstantsIntegrity** (7 test):
   - Completezza lista PLANETS (7 pianeti ordine caldeo)
   - Completezza mapping RULERS (7 giorni)
   - Completezza ZODIAC_SIGNS (12 segni, boundary 30°)
   - Completezza LUNAR_HOUSES (28 case con tutti campi)
   - Completezza MOON_PHASES (8 fasi)
   - Completezza traduzioni pianeti (IT/EN) e fasi

**test_api.py (16 test):**
1. **TestIndexRoute** (2 test): GET /, metadata nel contesto
2. **TestCalculateRoute** (5 test): Input validi, campi mancanti, coordinate invalide, data invalida, regione polare
3. **TestSearchRoute** (7 test): Input validi, coordinate mancanti, criteri mancanti, nomi pianeti IT/EN, paginazione, filtri combinati
4. **TestJinjaFilters** (3 test): format_date, format_time, format_duration

#### Best Practices Applicate
- **Fixtures parametrizzate** per ridurre duplicazione
- **Helper assertions** riutilizzabili (`assert_valid_planetary_hours_result`)
- **Dati di riferimento** centralizzati in `conftest.py` (località, date astronomiche, boundary)
- **Test isolati** e indipendenti (nessun side effect)
- **Naming convention** descrittivo: `test_<funzionalità>_<scenario>`
- **Classi raggruppate** per funzionalità logica
- **Tolleranze appropriate** per calcoli astronomici (es. ±1 sec per durate, ±2 min per giorno sidereo)

#### Risultati Attuali
```
54 passed in ~92s
```
Tutti i test passano, confermando la correttezza formale dei calcoli astronomici e la robustezza dell'API.