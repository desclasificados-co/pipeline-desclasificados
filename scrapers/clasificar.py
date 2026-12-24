#!/usr/bin/env python3
"""Une los inventarios y recibos de todas las fuentes en un catálogo clasificado por metadatos y por año.

    python3 scrapers/clasificar.py            # escribe data/inventory/catalogo.csv y resumen_clasificacion.md
    python3 scrapers/clasificar.py --check    # revisa el catálogo ya escrito (y las reglas) sin modificar nada

Lee data/inventory/<fuente>_raw.csv y <fuente>_manifest*.csv. No usa internet y da siempre el mismo resultado.
Efecto en disco: si un PDF ya bajado no está en la carpeta de su año (<pdfs>/<año|sin-fecha>/<fuente>/), lo mueve ahí.
Temas, agencia y tipo salen de reglas de palabras clave sobre título y colección: son una primera pasada, no una
lectura del documento.
"""
import argparse
import csv
import os
import re
import sys
import unicodedata
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = os.path.join(REPO, 'data', 'inventory')
FUENTES = ['nsarchive', 'cia', 'cev']
# Las mismas de scrapers/pw/comun.js.
COLUMNAS = ['doc_id', 'fuente', 'coleccion', 'fecha_doc', 'agencia', 'titulo_original', 'url_pdf_oficial',
            'url_ficha', 'clasificacion_original', 'paginas', 'tipo_doc']
EXTRA = ['anio', 'anio_inferido', 'decada', 'agencia_norm', 'tipo_doc_norm', 'temas', 'descargado', 'ruta_pdf',
         'sha256', 'bytes', 'relevancia']   # relevancia solo la trae la CIA (alta = título sobre Colombia)
ANIO_MIN, ANIO_MAX = 1940, 2026


def norm(s):
    """Minúsculas sin tildes; separa CamelCase y cambia _ - / por espacios (nombres de archivo y carpetas).
    También separa las siglas pegadas a la palabra siguiente: FARCkillings, AUCas, HVTops, FARCInfiltrators."""
    s = re.sub(r'(?<=FARC)(?=[a-z])|(?<=ELN)(?=[a-z])|(?<=AUC)(?=[a-z])|(?<=HVT)(?=[a-z])', ' ', s)
    s = re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Z]{2})(?=[A-Z][a-z]{2})', ' ', s)
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[\s_\-/]+', ' ', s.lower())


# ---------- temas: taxonomía cerrada; cada regla se prueba sobre título y colección normalizados ----------
SOLO_CIA = ('Boletines periódicos y prensa (multitema)', 'EE. UU.: gobierno, Congreso y asuntos internos de la CIA')
# Temas que afirman algo sobre Colombia. En la CIA con relevancia media (el título no nombra a Colombia) salían por
# palabras sueltas: "SOVIET AID", "PEACE CORPS", "REAGAN". Ahí no se asignan.
SOLO_COLOMBIA = ('Relaciones Colombia–EE. UU. y diplomacia', 'Proceso de paz')
TEMAS = [
    ('Narcotráfico y política antidrogas',
     r'narc|counternarc|antinarc|drug|cocain|coca\b|coke\b|mari[jh]uana|heroin|opium|poppy|cartel|escobar|pepes|ochoa|gacha|orejuela|'
     r'fumiga|eradicat|erradic|gl[iy][fp]hosat|paraquat|herbicid|dea\b|antidrug|counterdrug|traffick|trafican|'
     r'extradit|snowcap|polar cap|andean initiative|certification|nas monthly|interdict|shootdown|forcedown|'
     r'aerial spray|norte del valle|civil aviation|cn brigade|emerald|esmerald|carranza|blacklist|naming names|el viejo'),
    ('Guerrillas e insurgencia',
     r'guerrill|insurgen|counterinsurgen|contrainsurgencia|farc\b|eln\b|m ?19\b|epl\b|subvers|bandit|bandol|rebel|'
     r'tirofijo|marulanda|ricardo franco|tacueyo|el nogal|machuca|comandos populares|alvaro gomez'),
    ('Paramilitarismo',
     r'paramilit|paras\b|auc\b|accu\b|autodefens|self defense|convivir|castano|mancuso|death squad|escuadron|'
     r'mas uncataloged|triple a\b|pepes|don berna|centauros|private justice|alejo del rio|gabarra|el aro|el naya|'
     r'el salado|mapiripan|el viejo'),
    ('Derechos humanos y violencia contra civiles',
     r'human rights|derechos humanos|ddhh|massacre|masacre|disappear|desapar|tortur|falsos positivos|'
     r'false positive|body count|extrajudicial|killing|asesinat|murder|abuses|abusos|atrocit|war crimes|displac|'
     r'desplaza|up documentos|up foia|union patriotica|patriotic union|limpieza social|social cleansing|impuni|'
     r'trujillo declassified|mapiripan|el salado|el aro|el naya|gabarra|santo domingo bombardeo|jaime garzon|'
     r'victim|sociedad civil|leftist intellectuals|centro estudios acciones sociales|truth commission|'
     r'comision de la verdad|monitoreo uso asistencia|resumenes violencia|violence|violencia|'
     r'crimes against humanity|international criminal court'),
    ('Fuerzas militares, policía y seguridad',
     r'army|ejercito|military|militar\b|armed forces|fuerzas armadas|brigad|battalion|batallon|police|policia|dijin|'
     r'cnp\b|navy|air force|helicopter|southcom|comando sur|southern command|escuela de las americas|'
     r'school of the americas|special forces|military assistance|security assistance|counterinsurgen|'
     r'contrainsurgencia|ops monthly|public safety|ops and related|fudra|futco|montoya|alejo del rio|'
     r'defense minist|mindef|internal security|oficina seguridad regional|dod foia|snowflake|rumsfeld|attache|'
     r'academic re|acd rcds|objetivos alto valor|arms\b|weapons|security (situation|conditions)'),
    ('Política interna y elecciones',
     r'election|electoral|eleccion|presidential|presidency|presidencia|presidente|political|politic[oa]\b|democratic government|coups?\b|golpe|'
     r'cabinet|minister|national front|frente nacional|gaitan|bogotazo|rojas pinilla|lleras|turbay|betancur|'
     r'barco\b|gaviria|samper|pastrana|uribe|lopez\b|liberal|conservative|conservador|party\b|partido|narcopol|'
     r'narco politicos|constitu|reform|labor\b|sindica|workers|student|estudiant|strike|huelga|unrest|corrupt|'
     r'judicia|prosecutor|fiscal(?! years?\b| \d)|politics|anapo|new (government|administration|president)|inaugurat|disorders'),
    ('Relaciones Colombia–EE. UU. y diplomacia',
     r'politicas contactos alto perfil|plan colombia|new authorities|codel|staffdel|visit\b|visita|trip\b|'
     r'u\.? ?s\.? ?policy|us interests|usg\b|bilateral|ambassador|embajador|embajada programas|demarche|'
     r'secretary of state|nodis|dissent|carter|reagan|bush|clinton|obama|kissinger|powell|pickering|beers|'
     r'meeting with president|aid\b|assistance|usaid|alliance for progress|banco mundial|world ?bank'),
    ('Guerra Fría, comunismo, Cuba y URSS',
     r'soviet|ussr|urss|communis|comunis|cuba|castro\b|moscow|kgb|czech|east german|china|chinese|vietnam|korea|'
     r'cold war|guerra fria|leonov|pineiro|peace campaign|youth festival|youth congress|propaganda|spy vs|stalin|'
     r'marxis|leftist|socialist|free world'),
    ('Proceso de paz',
     r'(?<!democracy and )peace\b(?! (?:corps|council|congress|campaign))|paz\b|procesos paz|negotiat|negocia|dialog|cease ?fire|tregua|truce|'
     r'amnest|demobiliz|'
     r'desmoviliz|despeje|caguan'),
    ('Economía, petróleo y comercio',
     r'econom|petrol|oil\b|energy|coffee|cafe\b|trade\b|export|import\b|debt|financ|bank|banco|imf\b|invest|'
     r'statistic|industr|agricultur|agrarian|mining|platinum|oxy\b|occidental|pipeline|oecd|ldcs?\b|'
     r'telecommunic|commerc|market|tax\b'),
    ('Palacio de Justicia', r'palac(e|io) (of|de) justic|black november|plazas vega|godfather'),
    ('Inteligencia y operaciones encubiertas',
     r'inteligencia|covert|espionage|spy\b|spies|chief of station|bogota station|agent\b|counterintelligence|'
     r'wiretap|tapping|das\b|surveillance|defector|defection|clandestin|gicitron|remote viewing|sun streak|'
     r'stargate|objetivos alto valor|hvt'),
    ('Empresas y conflicto (Chiquita, DynCorp, Oxy)',
     r'chiquita|banadex|banana|dyn ?corp|oxy\b|occidental|sec testimony|sec production|doj nsd|airscan|'
     r'security payments?|sensitive payments|petroleo seguridad'),
    ('Terrorismo y secuestro',
     r'terror|kidnap|secuestr|hostage|rehen|bomb(?!ard)|hijack|occupation of embassy|attack|atentado'),
    ('Conflicto armado por regiones de Colombia',
     r'uraba|magdalena medio|llanos orientales|sur de colombia|bogota cundinamarca|cauca valle|barrancabermeja|'
     r'norte del valle|arauca|putumayo|antioquia|catatumbo|caqueta|guaviare|choco\b|monteria|comuna 13'),
    ('Región y fronteras (Venezuela, Perú, Ecuador, Centroamérica)',
     r'venezuel|peru\b|peruvian|ecuador|panama|bra[zs]il|argentin|chile|bolivia|mexic|central america|'
     r'latin america|south america|el salvador|guatemala|nicaragua|sandinis|contras?\b|dominican|caribbean|'
     r'andean|oas\b|border|boundary|frontier|territorial|maritime|law of the sea|costa rica|honduras|'
     r'paraguay|uruguay|grenada|hemisphere'),
    (SOLO_CIA[0],
     r'intelligence bulletin|weekly summary|weekly review|intelligence daily|daily brief|intelligence checklist|'
     r'daily digest|daily summary|intelligence digest|weekly contributions|jprs|fbis|foreign broadcast|'
     r'coverage schedule|terrorism review|latin america review|latin american trends|issues review|'
     r'statistical review|economic (intelligence|& energy) weekly|situation report|monthly report|weekly report|'
     r'staff notes|factbook|executive intelligence brief|biweekly review|bi weekly|world situation|chronology|'
     r'insurgency problems|counterinsurgency list|political instability|chiefs of state|press\b|newspaper|'
     r'article|new york times|washington post'),
    (SOLO_CIA[1],
     r'congress|senat|committee|hearing|legislat|public law|act of\b|letter to|director of central|dci\b|ddci|'
     r'dulles|casey|helms|webster|colby|remarks (of|by)|foia|final response|initial request|case log|jfk|oswald|'
     r'official diary|transmittal|dissemination|requirements|nis\b|manpower|budget|cia\b|hpsci|ssci|appropriations|'
     r'information review|intelligence (community|activities|oversight|panel)'),
]
TEMAS = [(nombre, re.compile(r'\b(?:' + rx + ')')) for nombre, rx in TEMAS]
# Cabeceras de boletines que no dicen de qué trata el número: se quitan antes de buscar los demás temas.
SERIAL = re.compile(r"\b(the )?president'?s? (daily brief|intelligence checklist)|central intelligence (agency|bulletin)|"
                    r'director of central intelligence|national security archive')


def temas_de(titulo, coleccion, fuente='', relevancia=''):
    """Hasta 3 temas: pesa más el título (2) que la colección (1); a igual peso, el orden de la taxonomía.
    Los dos temas de SOLO_CIA describen material de la sala de lectura de la CIA y solo se usan ahí;
    la colección de la CIA ("General CIA Records") no dice nada del tema y no se mira."""
    t = norm(titulo)
    t_sin, c = SERIAL.sub(' ', t), '' if fuente == 'cia' else SERIAL.sub(' ', norm(coleccion))
    puntos = []
    for i, (nombre, rx) in enumerate(TEMAS):
        if nombre in SOLO_CIA and fuente != 'cia' or nombre in SOLO_COLOMBIA and fuente == 'cia' and relevancia != 'alta':
            continue
        p = 2 * bool(rx.search(t if nombre in SOLO_CIA else t_sin)) + bool(rx.search(c))
        if p:
            puntos.append((-p, i, nombre))
    return [n for _, _, n in sorted(puntos)[:3]]


# ---------- agencia y tipo ----------
AGENCIAS = [   # lista cerrada; la regex se prueba sobre la agencia cruda o, si viene vacía, sobre el título
    # El corpus es sobre Colombia: una embajada sin ciudad es la de Bogotá; "otra" solo si se nombra la otra ciudad.
    ('Otra embajada de EE. UU.', r'embassy (?:in )?(?:lima|peru|caracas|venezuela|quito|ecuador|panama|mexico|la paz|'
                                 r'bolivia|brasilia|brazil|managua|guatemala|san salvador|tegucigalpa|madrid|london)'),
    ('Embajada en Bogotá', r'embassy|amembassy'),
    ('CIA', r'cia\b|central intelligence|chief of station'),
    ('DIA', r'dia\b|defense intelligence agency'),
    ('DEA', r'dea\b|drug enforcement'),
    ('FBI', r'fbi\b|federal bureau'),
    ('Casa Blanca/NSC', r'white house|nsc\b|national security council|memorandum (to|for) the president|nsdd|pdd\b'),
    ('Departamento de Justicia', r'department of justice|doj\b|justice department'),
    ('Departamento de Estado', r'department of state|state department|dos\b|secretary of state'),
    ('Departamento de Defensa', r'department of defense|dod\b|u\.?s\.? army|southern command|southcom|'
                                r'transportation command|joint staff|rumsfeld'),
    ('Otra agencia de EE. UU.', r'sec\b|usaid|securities and exchange'),
    ('No gubernamental', r'chiquita|banadex|dyn ?corp|pax christi|world ?bank|cinep'),
]
AGENCIAS = [(n, re.compile(r'\b(?:' + rx + ')')) for n, rx in AGENCIAS]


def agencia_norm(d):
    if d['fuente'] == 'cia':
        return 'CIA'    # la sala de lectura no da agencia de origen; CIA es quien custodia y publica
    cruda, titulo = norm(d['agencia']), norm(d['titulo_original'])
    if 'sin ciudad' in cruda:   # "U.S. Embassy (sin ciudad)": la ciudad se busca en el título
        return AGENCIAS[0][0] if AGENCIAS[0][1].search(titulo) else AGENCIAS[1][0]
    if cruda:
        n = next((n for n, rx in AGENCIAS if rx.search(cruda)), 'Otra agencia de EE. UU.')
        # El inventario del NSA pone "U.S. Army" o "Southern Command" cuando el título solo habla del ejército
        # colombiano o de una visita: si el título nombra al autor (embajada, CIA, DIA), manda el título.
        if n == 'Departamento de Defensa':
            n = next((m for m, rx in AGENCIAS[:4] if rx.search(titulo)), n)
        return n
    return next((n for n, rx in AGENCIAS if rx.search(titulo)), 'Sin identificar')


TIPOS = [   # lista cerrada; sobre tipo_doc crudo o, si viene vacío, sobre el título
    ('guía o índice del archivo', r'guia\b|glosario|glossary|index\b|inventario|fiche\b|acronyms'),
    ('boletín periódico', r'bulletin|weekly summary|weekly review|intelligence daily|daily brief|checklist|digest|'
                          r'daily summary|weekly contributions|terrorism review|latin america review|trends|'
                          r'statistical|situation report|monthly report|weekly report|factbook|resumen|brief\b'),
    ('prensa o fuente abierta', r'open source|recorte de prensa|jprs|fbis|foreign broadcast|newspaper|article|trans\b'),
    ('estimación o informe de inteligencia', r'estimacion|informe de inteligencia|memorando de inteligencia|'
                                             r'intelligence (information )?report|nie\b|snie|intelligence estimate|iim\b'),
    ('documento judicial', r'documento judicial|testimony|deposition|indictment|proffer|subpoena|declaration'),
    ('memorando', r'memorando|memorandum|memo\b|mfr\b|snowflake|talking points|notas'),
    ('cable', r'cable|telegram|airpouch|airgram'),
    ('carta', r'carta|letter'),
    ('correo', r'correo|e ?mail'),
    ('informe', r'informe|reports?\b|study|survey|review\b'),
]
TIPOS = [(n, re.compile(r'\b(?:' + rx + ')')) for n, rx in TIPOS]


def tipo_norm(d):
    crudo = norm(d['tipo_doc'])
    hit = next((n for n, rx in TIPOS if rx.search(crudo or norm(d['titulo_original']))), None)
    return hit or ('otro' if crudo else 'sin identificar')


# ---------- año ----------
MES = r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?'
ANIO = r'(?:19[4-9]\d|20[0-2]\d)'
RX_8 = re.compile(r'(?<![A-Za-z0-9])(' + ANIO + r')(0\d|1[0-2])([0-2]\d|3[01])(?![0-9])')   # 19990305 en un nombre de archivo
RX_MES_ANIO = re.compile(r'(?:' + MES + r'\s*-?\s*)?' + MES + r'\s+(' + ANIO + r')\.pdf', re.I)   # "Aug. 1972.pdf"
RX_FECHAS = [re.compile(r'\b\d{1,2}\s+' + MES + r',?\s+(' + ANIO + r')\b', re.I),      # 26 OCTOBER 1965
             re.compile(r'\b' + MES + r'\s+\d{1,2},\s*(' + ANIO + r')\b', re.I),        # MAY 23, 1975
             re.compile(r'\b(' + ANIO + r')/\d{1,2}/\d{1,2}\b')]                        # 1952/03/29
CIA_FECHA_MALA = re.compile(r'cia-\d{10}')
NO_ES_FECHA_DOC = re.compile(r'partial response|released|glossary|fiche', re.I)   # fecha de entrega FOIA, no del documento


def anio_del_titulo(titulo):
    """Año solo si el título (o nombre de archivo) trae una fecha completa y ningún otro año distinto. Si no, ''."""
    if NO_ES_FECHA_DOC.search(titulo):
        return ''
    en_fechas = {m.group(1) for m in RX_8.finditer(titulo)}
    m = RX_MES_ANIO.fullmatch(titulo.strip())
    if m:
        en_fechas.add(m.group(1))
    for rx in RX_FECHAS:
        en_fechas.update(rx.findall(titulo))
    sueltos = set(re.findall(r'(?<!\d)(?:1[89]|20)\d\d(?!\d)', RX_8.sub(' ', titulo)))
    return en_fechas.pop() if len(en_fechas) == 1 and sueltos <= en_fechas else ''


# ---------- lectura ----------
def leer(ruta):
    with open(ruta, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(l for l in f if '\0' not in l))   # un apagón puede dejar una línea con nulos


def recibos(fuente):
    """doc_id -> última fila 'ok' de los manifest (son solo-añadir: puede haber un fallo y luego un ok)."""
    ok = {}
    for nombre in sorted(os.listdir(INV)):
        if re.fullmatch(fuente + r'_manifest(_p\d+de\d+)?\.csv', nombre):
            ok.update({f['doc_id']: f for f in leer(os.path.join(INV, nombre)) if f['estado'] == 'ok'})
    return ok


def construir(pdfs):
    filas = []
    for fuente in FUENTES:
        raw = os.path.join(INV, fuente + '_raw.csv')
        if not os.path.exists(raw):
            continue
        ok = recibos(fuente)
        for d in leer(raw):
            f = {k: (d.get(k) or '').strip() for k in COLUMNAS + ['relevancia']}
            f['fuente'] = f['fuente'] or fuente
            # Las fichas viejas de la "FOIA Collection" de la CIA (id de 10 cifras) traen mes y día corridos
            # (31 ago 1998 sale como 1998-07-01; 2 dic 1997 como 1997-11-02): se verificó contra los PDF que solo
            # el año es bueno, así que se deja solo el año.
            if CIA_FECHA_MALA.fullmatch(f['doc_id']) and f['coleccion'] == 'FOIA Collection' and '00' < f['fecha_doc'][8:] <= '06':
                f['fecha_doc'] = f['fecha_doc'][:4]
            f['anio'] = f['fecha_doc'][:4]
            f['anio_inferido'] = ''
            if not f['anio']:
                f['anio'] = anio_del_titulo(f['titulo_original'])
                f['anio_inferido'] = 'si' if f['anio'] else ''
            f['decada'] = f['anio'][:3] + '0s' if f['anio'] else ''
            f['agencia_norm'] = agencia_norm(f)
            f['tipo_doc_norm'] = tipo_norm(f)
            f['temas'] = ';'.join(temas_de(f['titulo_original'], f['coleccion'], f['fuente'], f['relevancia']))
            # El PDF va en <año|sin-fecha>/<fuente>/<doc_id>.pdf (misma regla que descargar.js). Si quedó en otra
            # carpeta (bajado sin fecha y ahora con año), se mueve.
            archivo = re.sub(r'[^\w.-]+', '_', f['doc_id'], flags=re.A) + '.pdf'
            rel = '/'.join([f['anio'] or 'sin-fecha', f['fuente'], archivo])
            m = ok.get(f['doc_id'])
            otras = ['/'.join([c, f['fuente'], archivo]) for c in (f['fecha_doc'][:4], 'sin-fecha') if c]
            for vieja in otras + ([m['ruta']] if m else []):
                if vieja != rel and not os.path.exists(os.path.join(pdfs, rel)) and os.path.exists(os.path.join(pdfs, vieja)):
                    os.makedirs(os.path.dirname(os.path.join(pdfs, rel)), exist_ok=True)
                    os.replace(os.path.join(pdfs, vieja), os.path.join(pdfs, rel))
            esta = os.path.exists(os.path.join(pdfs, rel))
            f['descargado'] = 'si' if esta else 'no'
            f['ruta_pdf'] = rel if esta else ''
            f['sha256'] = m['sha256'] if esta and m else ''
            f['bytes'] = m['bytes'] if esta and m else ''
            filas.append(f)
    return filas


# ---------- resumen ----------
def tabla(titulo, cab, filas):
    out = ['## ' + titulo, '', '| ' + ' | '.join(cab) + ' |', '|' + '---|' * len(cab)]
    return '\n'.join(out + ['| ' + ' | '.join(str(x) for x in f) + ' |' for f in filas]) + '\n'


def resumen(filas):
    n = len(filas)
    cuenta = lambda clave: Counter(clave(f) for f in filas)
    por_n = lambda c: sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))
    temas = Counter(t for f in filas for t in (f['temas'].split(';') if f['temas'] else ['(sin tema)']))
    decadas = sorted({f['decada'] or 'sin fecha' for f in filas})
    dt = Counter((f['decada'] or 'sin fecha', t) for f in filas for t in (f['temas'].split(';') if f['temas'] else ['(sin tema)']))
    baj = Counter(f['fuente'] for f in filas if f['descargado'] == 'si')
    sin_tema = Counter(f['fuente'] for f in filas if not f['temas'])
    sin_anio = Counter(f['fuente'] for f in filas if not f['anio'])
    inferido = Counter(f['fuente'] for f in filas if f['anio_inferido'])
    shas = Counter(f['sha256'] for f in filas if f['sha256'])
    cev = [f for f in filas if f['fuente'] == 'cev']
    partes = [
        '# Resumen de clasificación del catálogo', '',
        'Generado por `scrapers/clasificar.py` a partir de `catalogo.csv`; no editar a mano.', '',
        f'- Documentos: **{n}**; descargados: **{sum(baj.values())}**; sin año: **{sum(sin_anio.values())}**; '
        f'con año inferido del título: **{sum(inferido.values())}**; sin tema: **{sum(sin_tema.values())}**.',
        f'- PDF idénticos (mismo sha256 en más de un doc_id): {sum(v - 1 for v in shas.values() if v > 1)} copias de más.',
        f'- CEV: {len(cev) - len({(f["coleccion"], f["titulo_original"], f["fecha_doc"]) for f in cev})} '
        'filas repiten colección, título y fecha de otra (el archivo publica casi todo dos veces, con distinto id).',
        f'- CIA: {sum(f["relevancia"] == "media" for f in filas)} fichas son de relevancia media (Colombia aparece en '
        'el texto, no en el título): muchas no tratan de Colombia.',
        '- Un documento puede tener hasta 3 temas, así que las tablas por tema suman más que el total.',
        '- Temas, agencia y tipo salen de palabras clave sobre título y colección: primera pasada, sin leer el documento.', '',
        tabla('Por fuente', ['fuente', 'documentos', 'descargados', 'sin año', 'año inferido', 'sin tema', '% sin tema'],
              [(k, v, baj[k], sin_anio[k], inferido[k], sin_tema[k], f'{100 * sin_tema[k] / v:.1f}')
               for k, v in sorted(cuenta(lambda f: f['fuente']).items())]),
        tabla('Por década', ['década', 'documentos'], sorted(cuenta(lambda f: f['decada'] or 'sin fecha').items())),
        tabla('Por agencia', ['agencia_norm', 'documentos'], por_n(cuenta(lambda f: f['agencia_norm']))),
        tabla('Por tipo de documento', ['tipo_doc_norm', 'documentos'], por_n(cuenta(lambda f: f['tipo_doc_norm']))),
        tabla('Por tema', ['tema', 'documentos'], por_n(temas)),
        tabla('Década × tema', ['tema'] + decadas, [[t] + [dt[(d, t)] for d in decadas] for t, _ in por_n(temas)]),
        tabla('Por año', ['año', 'documentos'], sorted(cuenta(lambda f: f['anio'] or 'sin fecha').items())),
    ]
    return '\n'.join(partes)


# ---------- chequeo ----------
def check(pdfs):
    # Reglas de año: solo fechas completas y sin ambigüedad.
    for titulo, esperado in [('50B-19990305-DOS-MonteriaTripRpt5-version2.PDF', '1999'), ('Aug. 1972.pdf', '1972'),
                             ('THE PRESIDENT\'S DAILY BRIEF 26 OCTOBER 1965', '1965'),
                             ('CURRENT INTELLIGENCE BULLETIN- 1952/03/29', '1952'),
                             ('CONFERENCE CAIRO 26 DECEMBER 1957- 1 JANUARY 1958', ''), ('Colombia 85.pdf', ''),
                             ('THE MUTUAL SECURITY ACT OF 1956', ''), ('doc 157.pdf', ''),
                             ('9th partial response - records as released (8-29-2013).pdf', ''),
                             ('200103120-CIA-ParamilitaryRelocation.pdf', ''), ('Circa 1992 Pax Christi', '')]:
        assert anio_del_titulo(titulo) == esperado, (titulo, anio_del_titulo(titulo))
    assert temas_de('Colombia: Paramilitaries Assuming a Higher Profile', '') == ['Paramilitarismo']
    assert temas_de('doc 10.pdf', 'Entrega_Final / Colombia Set') == []
    assert 'Guerrillas e insurgencia' in temas_de('20040826-FARCkillings.PDF', '')
    assert 'Terrorismo y secuestro' not in temas_de('19860116-DOS-23909.pdf', 'CEV-Colombia / Santo_Domingo_Bombardeo_Contexto')
    assert temas_de('CUBA: PATTERNS AND PROSPECTS OF SOVIET AID', '', 'cia', 'media') == ['Guerra Fría, comunismo, Cuba y URSS']
    assert temas_de('COLOMBIA: PROSPECTS FOR PEACE', '', 'cia', 'alta') == ['Proceso de paz']
    assert 'Proceso de paz' not in temas_de('Cashiered Colonel Talks Freely About the Army He Left Behind', '')
    ag = lambda a, t: agencia_norm({'fuente': 'nsarchive', 'agencia': a, 'titulo_original': t})
    assert ag('U.S. Embassy (sin ciudad)', 'U.S. Embassy cable, “Ambassador’s Meeting with MOD”') == 'Embajada en Bogotá'
    assert ag('U.S. Embassy (sin ciudad)', 'Document 4: U.S. Embassy Lima, Your Proposed Visit to Peru') == 'Otra embajada de EE. UU.'
    assert ag('U.S. Army', 'Colombian Army Fourth Brigade and the Medellin Cartel U.S. Central Intelligence Agency, Information Report') == 'CIA'
    assert ag('U.S. Army', 'Army Country Profile: ColombiaU.S. Army Intelligence Agency') == 'Departamento de Defensa'

    filas = leer(os.path.join(INV, 'catalogo.csv'))
    assert list(filas[0]) == COLUMNAS + EXTRA, 'columnas del catálogo'
    ids = Counter(f['doc_id'] for f in filas)
    assert not [k for k, v in ids.items() if v > 1], 'doc_id duplicados: %s' % [k for k, v in ids.items() if v > 1][:5]
    assert not [f for f in filas if not f['doc_id'] or re.search(r'\s', f['doc_id'])], 'doc_id vacío o con espacios'
    malos = [f['doc_id'] for f in filas if f['anio'] and not (f['anio'].isdigit() and ANIO_MIN <= int(f['anio']) <= ANIO_MAX)]
    assert not malos, f'años fuera de {ANIO_MIN}-{ANIO_MAX}: {malos[:5]}'
    assert not [f for f in filas if f['anio'] and f['decada'] != f['anio'][:3] + '0s'], 'década no cuadra con el año'
    nombres = {n for n, _ in TEMAS}
    assert not [f for f in filas if f['temas'] and not (set(f['temas'].split(';')) <= nombres and f['temas'].count(';') < 3)], 'temas fuera de la taxonomía'
    falta = [f['ruta_pdf'] for f in filas if f['descargado'] == 'si' and not os.path.isfile(os.path.join(pdfs, f['ruta_pdf']))]
    assert not falta, f'{len(falta)} filas descargado=si sin archivo, p. ej. {falta[:3]}'
    assert not [f for f in filas if f['descargado'] == 'si' and not f['ruta_pdf'].startswith((f['anio'] or 'sin-fecha') + '/')], 'PDF fuera de la carpeta de su año'
    # Cada PDF anotado es un PDF de verdad y no hay PDF en disco sin fila.
    for f in filas:
        if f['descargado'] == 'si':
            ruta = os.path.join(pdfs, f['ruta_pdf'])
            with open(ruta, 'rb') as fh:
                assert fh.read(5) == b'%PDF-' and os.path.getsize(ruta) > 1024, f'no es un PDF válido: {f["ruta_pdf"]}'
    en_disco = {os.path.relpath(os.path.join(d, n), pdfs) for d, _, ns in os.walk(pdfs) for n in ns}
    huerfanos = en_disco - {f['ruta_pdf'] for f in filas}
    assert not huerfanos, f'{len(huerfanos)} archivos en disco sin fila, p. ej. {sorted(huerfanos)[:3]}'
    print(f'ok: {len(filas)} filas, {sum(f["descargado"] == "si" for f in filas)} descargadas')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--pdfs', default=os.path.join(os.path.dirname(REPO), 'pdfs'), help='carpeta raíz de los PDF (fuera del repo)')
    ap.add_argument('--check', action='store_true', help='solo revisar el catálogo existente')
    a = ap.parse_args()
    if a.check:
        check(a.pdfs)
        sys.exit(0)
    filas = construir(a.pdfs)
    with open(os.path.join(INV, 'catalogo.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, COLUMNAS + EXTRA, lineterminator='\n')
        w.writeheader()
        w.writerows(filas)
    with open(os.path.join(INV, 'resumen_clasificacion.md'), 'w', encoding='utf-8') as f:
        f.write(resumen(filas))
    print(f'{len(filas)} filas -> data/inventory/catalogo.csv y resumen_clasificacion.md')
