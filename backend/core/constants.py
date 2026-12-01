# --- Dati Astrologici Fondamentali ---

PLANETS = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]
RULERS = {"Sunday": "Sun", "Monday": "Moon", "Tuesday": "Mars", "Wednesday": "Mercury", "Thursday": "Jupiter", "Friday": "Venus", "Saturday": "Saturn"}

ZODIAC_SIGNS = [
    (0, "Ariete"), (30, "Toro"), (60, "Gemelli"), (90, "Cancro"),
    (120, "Leone"), (150, "Vergine"), (180, "Bilancia"), (210, "Scorpione"),
    (240, "Sagittario"), (270, "Capricorno"), (300, "Aquario"), (330, "Pesci")
]

MOON_PHASES = [
    "Luna Nuova", "Luna Crescente", "Primo Quarto", "Gibbosa Crescente",
    "Luna Piena", "Gibbosa Calante", "Ultimo Quarto", "Luna Calante"
]

PHASE_TRANSLATIONS = {
    "new moon": "Luna Nuova",
    "waxing crescent": "Luna Crescente",
    "first quarter": "Primo Quarto",
    "waxing gibbous": "Gibbosa Crescente",
    "full moon": "Luna Piena",
    "waning gibbous": "Gibbosa Calante",
    "last quarter": "Ultimo Quarto",
    "waning crescent": "Luna Calante",
    "luna nuova": "Luna Nuova",
    "luna crescente": "Luna Crescente",
    "primo quarto": "Primo Quarto",
    "gibbosa crescente": "Gibbosa Crescente",
    "luna piena": "Luna Piena",
    "gibbosa calante": "Gibbosa Calante",
    "ultimo quarto": "Ultimo Quarto",
    "luna calante": "Luna Calante",
}

PLANET_TRANSLATIONS = {
    "saturn": "Saturn", "saturno": "Saturn",
    "jupiter": "Jupiter", "giove": "Jupiter",
    "mars": "Mars", "marte": "Mars",
    "sun": "Sun", "sole": "Sun",
    "venus": "Venus", "venere": "Venus",
    "mercury": "Mercury", "mercurio": "Mercury",
    "moon": "Moon", "luna": "Moon"
}


LUNAR_HOUSES = {
    1: {"name": "Alnath", "governor": "Sole", "degrees": "Ariete (0º00’)", "desc": "Favorevole ai viaggi e agli affari commerciali fortunati. Apportatrice di discordia tra marito e moglie, ma anche tra amici ed alleati."},
    2: {"name": "Allothaim", "governor": "Luna", "degrees": "Ariete (12º51’)", "desc": "Favorisce la scoperta dei tesori, lo scavare canali e pozzi. Contrasta i viaggi per mare, la costruzione di nuovi edifici e la guarigione dalle malattie. Procura un eccessiva impulsività."},
    3: {"name": "Alchaomazon", "governor": "Marte", "degrees": "Ariete (25º43’)", "desc": "Favorevole ai viaggi in mare, alle ricerche scientifiche, alle operazioni d’alchimia e ad infondere l’amore tra marito e moglie."},
    4: {"name": "Aldebaran", "governor": "Mercurio", "degrees": "Toro (8º34’)", "desc": "Favorevole a chi desidera catturare o uccidere rettili o altri animali velenosi. Sfavorevole alle proprietà immobiliari, alle città e allo sfruttamento delle miniere. Pone discordia tra marito e moglie."},
    5: {"name": "Alchataya", "governor": "Giove", "degrees": "Toro (21º26’)", "desc": "Favorisce il ritorno dei viaggiatori e l’apprendimento degli studiosi, è favorevole anche ai beni immobili, procura la salute e la benevolenza tra i coniugi. Sfavorevole all’inizio di nuove imprese e alle opere di carità. Distrugge l’amicizia tra due persone."},
    6: {"name": "Alhanna", "governor": "Venere", "degrees": "Gemelli (4º17’)", "desc": "Infonde amicizia tra due alleati, migliora la caccia di animali da terra. Favorisce le guerre mandando in rovina paesi o città, danneggia i raccolti, ostacola le cure mediche, procura sfortuna negli affari finanziari."},
    7: {"name": "Aldimiach", "governor": "Saturno", "degrees": "Gemelli (17º09’)", "desc": "Favorevole al guadagno, ai commerci, ai raccolti, all’amicizia, all’amore e alle guarigioni. Sfavorevole alle questioni riguardanti la giustizia e le leggi."},
    8: {"name": "Alnaza", "governor": "Sole", "degrees": "Cancro (0º00’)", "desc": "Favorisce l’amore e l’amicizia. Rende sicuri i viaggi, fabbricazione di talismani per scacciare topi o cimici. Procura un aumento della sofferenza presso coloro che soffrono già."},
    9: {"name": "Archaam", "governor": "Luna", "degrees": "Cancro (12º51’)", "desc": "Crea ostacoli in coloro che vogliono realizzare azioni malvage. Contraria alle coltivazioni, ai raccolti e ai viaggi, semina la discordia fra gli uomini, inimicizia tra alleati."},
    10: {"name": "Algelioche", "governor": "Marte", "degrees": "Cancro (25º43’)", "desc": "Infonde l’amore tra uomo e donna, rende più solidi gli edifici e ne facilita la realizzazione. Promuove l’amicizia tra associati. Procura la rovina dei nemici, manda in prigione persone innocenti."},
    11: {"name": "Azobra", "governor": "Mercurio", "degrees": "Leone (8º34’)", "desc": "Protegge nei viaggi, libera i prigionieri, aumenta i traffici commerciali e annessi guadagni. Fortifica gli edifici."},
    12: {"name": "Alzarpha", "governor": "Giove", "degrees": "Leone (21º26’)", "desc": "Ottimo momento per l’agricoltura. Contrario ai viaggi per mare. Annuncia discordie, scioperi e ribellioni."},
    13: {"name": "Alhayre", "governor": "Venere", "degrees": "Vergine (4º17’)", "desc": "Propizia all’altruismo e alle opere di carità, favorisce l’agricoltura, i viaggi e i guadagni. Purtroppo i guadagni che se ne ricaveranno passeranno in mano altrui."},
    14: {"name": "Achuret", "governor": "Saturno", "degrees": "Vergine (17º09’)", "desc": "Stimola l’amore fra gli sposi, fa guarire dalle malattie, favorisce gli studi. Favorevole ai viaggi per mare ma contraria ai viaggi terrestri."},
    15: {"name": "Agrapha", "governor": "Sole", "degrees": "Bilancia (0º00’)", "desc": "Influisce positivamente sulla scoperta di tesori e sulle perforazioni dei pozzi. Procura i divorzi e la discordia, distrugge i beni immobili e i nemici, ostacola i viaggiatori."},
    16: {"name": "Azubene", "governor": "Luna", "degrees": "Bilancia (12º51’)", "desc": "Impedisce i viaggi e i matrimoni, reca danno all’agricoltura e ai commerci. Favorevole agli investimenti finaziari."},
    17: {"name": "Alchil", "governor": "Marte", "degrees": "Bilancia (25º43’)", "desc": "Propizia nel cambiare in buona la cattiva sorte, a render duraturo l’amore e sicuri i viaggi sia per mare che per terra."},
    18: {"name": "Alchas", "governor": "Mercurio", "degrees": "Scorpione (8º34’)", "desc": "Provoca le discordie, le ribellioni, le guerre; rende possibile il vendicarsi dei propri nemici. Favorevole ai beni immobili, guarigione da febbre e dolori intestinali."},
    19: {"name": "Allatha", "governor": "Giove", "degrees": "Scorpione (21º26’)", "desc": "Contribuisce a far decadere l’uomo dal posto occupato, è propizia ai viaggi e al commercio con l’estero. Procura nuovi nemici."},
    20: {"name": "Abnahaya", "governor": "Venere", "degrees": "Sagittario (4º17’)", "desc": "Eccellente per addomesticare le bestie feroci. Propizia alle abitazioni, alle costruzioni, ai cambiamenti non voluti di residenza. Sfavorevole alla felicità coniugale."},
    21: {"name": "Abeda", "governor": "Saturno", "degrees": "Sagittario (17º09’)", "desc": "Favorevole all’agricoltura, ai guadagni, ai viaggiatori. Procura discussioni e divorzi in ambito affettivo."},
    22: {"name": "Sadahacha", "governor": "Sole", "degrees": "Capricorno (0º00’)", "desc": "Ottima per la guarigione delle malattie. Sfavorevole ai caratteri deboli e timorosi, favorisce chi è rude o violento."},
    23: {"name": "Sabadola", "governor": "Luna", "degrees": "Capricorno (12º51’)", "desc": "Propizia ai medici, politici, soldati e avvocati. Contraria alle intese commerciali e nuoce ai matrimoni e ai figli."},
    24: {"name": "Sadabath", "governor": "Marte", "degrees": "Capricorno (25º43’)", "desc": "Propizia all’amore coniugale e alle vittorie militari. Contraria a chi occupa delle cariche pubbliche."},
    25: {"name": "Sadalabra", "governor": "Mercurio", "degrees": "Aquario (8º34’)", "desc": "Asseconda la vendetta, è malefica per i matrimoni ed i parti. Favorisce le guarigioni."},
    26: {"name": "Alpharg", "governor": "Giove", "degrees": "Aquario (21º26’)", "desc": "Contribuisce all’accoppiamento e al diletto umano. Favorevole ai matrimoni, ai trasporti, all’agricoltura ma è sfavorevole ai viaggi via mare."},
    27: {"name": "Alcharya", "governor": "Venere", "degrees": "Pesci (4º17’)", "desc": "Propizia all’agricoltura, commerci, guadagni, guarire le malattie. Contraria ai beni immobili, eredità, prestiti di denaro."},
    28: {"name": "Albotham", "governor": "Saturno", "degrees": "Pesci (17º09’)", "desc": "Favorevole all’agricoltura e al commercio, preserva i viaggiatori dai pericoli, contribuisce all’amore. Sfavorevole ai malati."},
}
