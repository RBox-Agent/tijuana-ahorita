#!/usr/bin/env python3
"""Tijuana Ahorita builder: portada, one durable page per week, historial.
Weeks are never deleted: each week keeps its own URL under semana/ and new
weeks are added to WEEKS with their data module."""
import html, os, re, shutil, sys, unicodedata
from data import GROUPS, OUTINGS, TROMPO, SPORTS_LEADS, SPORTS_LOOKAHEAD, SLIDES, WEEK
E = html.escape
os.chdir(os.path.dirname(os.path.abspath(__file__)))

WEEKS = [{'slug': '2026-12-14', 'label': WEEK}]  # newest first

NAV = ('<nav class="topnav panel"><a href="{up}semana/actual.html">Vista semanal</a>'
       '<a href="{up}semana/">Historial</a>'
       '<a href="https://cdmx-ahorita.pages.dev/">CDMX</a>'
       '<a href="https://la-paz-ahorita.pages.dev/">La Paz</a>'
       '<a href="https://mazatlan-ahorita.pages.dev/">Mazatlán</a>'
       '<a href="https://san-felipe-ahorita.pages.dev/">San Felipe</a>'
       '<a href="https://rbox-agent.github.io/mexico-docket/">Desastre Diario</a></nav>')

CSP = ("<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'self'; img-src 'self' data:; "
       "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; form-action 'none'; base-uri 'none'\">")

def head(title, up):
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'{CSP}<meta name="description" content="{E(WEEK)}: eventos, conciertos y paseos en Tijuana y Rosarito, con horarios, precios anunciados y fuentes.">'
            f'<title>{E(title)}</title><link rel="stylesheet" href="{up}assets/style.css"></head><body><div class="scanlines"></div><div class="page-shell">'
            + NAV.replace('{up}', up))

def slug(s):
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def card(ev, n):
    tags = ''
    if ev.get('pick'): tags += ' <span class="tag pick">PLAN RECOMENDADO</span>'
    if ev.get('postponed'): tags += ' <span class="tag posp">POSPUESTO</span>'
    more = f' &middot; <a href="{E(ev["more"], quote=True)}" target="_blank" rel="noopener noreferrer">Ver también</a>' if ev.get('more') else ''
    note = f'<p class="note">{E(ev["note"])}</p>' if ev.get('note') else ''
    return (f'<article class="entry{" posp" if ev.get("postponed") else ""}"><p class="when">{n:02d} &middot; {E(ev["when"])}</p>'
            f'<h3>{E(ev["name"])}{tags}</h3><p class="where">{E(ev["where"])}</p><p class="cost">{E(ev["cost"])}</p>{note}'
            f'<p class="links"><a href="{E(ev["source"], quote=True)}" target="_blank" rel="noopener noreferrer">Fuente</a>{more}</p></article>')

FOOT = ('<footer class="panel small">Los horarios y precios son los anunciados por las sedes o boleteras y pueden cambiar: confirma antes de salir. '
        'Cada evento enlaza a su fuente; la información pertenece a quien la publicó. '
        'Parte de la familia: <a href="https://rbox-agent.github.io/mexico-docket/">Desastre Diario</a>. '
        'Licencia MIT &copy; RickintheBox.</footer></div>')

def week_page(up):
    slides = ''.join(
        f'<article class="slide"><p class="sday">{E(s["day"])}</p><h3>{E(s["name"])}</h3>'
        f'<p class="swhere">{E(s["where"])}</p><p class="scost">{E(s["cost"])}</p>'
        f'<a class="sgo" href="#{E(s["target"])}">Ver en la agenda &darr;</a></article>' for s in SLIDES)
    carousel = ('<section class="panel"><p class="eyebrow">LO MEJOR DE LA SEMANA</p>'
                '<div class="carwrap"><div class="car" id="car">' + slides + '</div>'
                '<button class="cbtn prev" id="cprev" aria-label="Anterior">&lsaquo;</button>'
                '<button class="cbtn next" id="cnext" aria-label="Siguiente">&rsaquo;</button></div>'
                '<div class="dots" id="cdots"></div></section>')
    sections = []
    n = 0
    for g in GROUPS:
        cards = []
        for ev in g['events']:
            n += 1
            cards.append(card(ev, n))
        sections.append(f'<section class="panel" id="dia-{slug(g["day"])}"><h2>{E(g["day"])}</h2><div class="grid">{"".join(cards)}</div></section>')
    ocards = ''.join(card(ev, i + 1) for i, ev in enumerate(OUTINGS))
    outings = ('<section class="panel" id="paseos"><p class="eyebrow">POR ZONA</p><h2>Paseos sin fecha fija</h2>'
               '<p class="small">Planes que no dependen de una función: Otay, Playas, Guaycura, Zona Río, Centro y una salida a Rosarito. '
               'No encontramos avisos públicos de eventos con fecha esta semana en esas zonas que pudiéramos confirmar; estos paseos son las alternativas.</p>'
               f'<div class="grid">{ocards}</div></section>')
    tcards = ''.join(card(ev, i + 1) for i, ev in enumerate(TROMPO))
    trompo = ('<section class="panel" id="trompo"><p class="eyebrow">ZONA DE BULEVAR INSURGENTES</p><h2>El Trompo y Parque Morelos</h2>'
              '<p class="small">Dos paradas para combinar de día. El viernes por la noche, Noches en El Trompo es una función para mayores de edad, '
              'aparte en la agenda del viernes. La posada de la Payasa Monita del domingo es en otro parque: el 18 de Marzo, en la colonia Morelos.</p>'
              f'<div class="grid">{tcards}</div></section>')
    scards = ''.join(card(ev, i + 1) for i, ev in enumerate(SPORTS_LEADS))
    ahead = card(SPORTS_LOOKAHEAD, len(SPORTS_LEADS) + 1).replace('class="entry"', 'class="entry ahead"')
    sports = ('<section class="panel" id="deportes"><p class="eyebrow">DEPORTES</p><h2>Lucha libre, box y fútbol</h2>'
              '<p class="small">No pudimos confirmar funciones de lucha libre, boxeo ni partidos locales con acceso al público del 14 al 20. '
              'Para la Galaxy Cup de fútbol 7 infantil y juvenil, del 18 al 20, consulta su ficha en «Por confirmar con la sede»: no hay horarios ni acceso para espectadores verificados.</p>'
              f'<div class="grid">{scards}{ahead}</div></section>')
    total = sum(len(g['events']) for g in GROUPS)
    npaseos = len(OUTINGS) + len(TROMPO)
    return (head('Tijuana Ahorita // ' + WEEK, up) +
            '<div class="tape"></div><header class="panel hero"><div>'
            '<p class="eyebrow">AGENDA SEMANAL // TIJUANA</p><h1>TIJUANA AHORITA</h1>'
            '<p class="tagline">Qué hacer esta semana en Tijuana: eventos, conciertos, deportes y paseos, con fuentes.</p></div>'
            f'<div class="status-card"><p>SEMANA: <span>{E(WEEK)}</span></p><p>EVENTOS CON FECHA: <span>{total}</span></p>'
            f'<p>PASEOS POR ZONA: <span>{npaseos}</span></p><p>DEPORTES Y LUCHA: <span>{len(SPORTS_LEADS) + 1} fichas</span></p></div></header>'
            + carousel +
            '<section class="panel jumps"><a href="#paseos">Paseos por zona &darr;</a><a href="#deportes">Deportes y lucha &darr;</a><a href="#agenda">Agenda día por día &darr;</a></section>'
            '<section class="panel"><p class="small">Para música en vivo: el jueves hay Jóvenes intérpretes gratis en el CECUT; el viernes, '
            'indie en La Maquila; el sábado, La Texana en el Centro y el Coro y Orquesta Allegro en Rosarito. '
            'Los recitales de alumnos en Rosarito van del miércoles al viernes. Camilo Séptimo quedó pospuesto.</p></section>'
            + outings + trompo + sports
            + '<h2 class="agenda-h" id="agenda">Agenda día por día</h2>' + ''.join(sections) + FOOT + CARJS + '</body></html>')

CARJS = '''<script>(function(){var car=document.getElementById("car"),dots=document.getElementById("cdots"),n=car.children.length,i;
for(i=0;i<n;i++){var d=document.createElement("button");d.className="dot";d.setAttribute("aria-label","Ir a la diapositiva "+(i+1));(function(k){d.addEventListener("click",function(){car.scrollTo({left:k*car.clientWidth,behavior:"smooth"})})})(i);dots.appendChild(d)}
function cur(){return Math.round(car.scrollLeft/car.clientWidth)}
function paint(){var c=cur();Array.prototype.forEach.call(dots.children,function(d,k){d.classList.toggle("on",k===c)})}
document.getElementById("cprev").addEventListener("click",function(){car.scrollBy({left:-car.clientWidth,behavior:"smooth"})});
document.getElementById("cnext").addEventListener("click",function(){car.scrollBy({left:car.clientWidth,behavior:"smooth"})});
car.addEventListener("scroll",function(){window.requestAnimationFrame(paint)});paint()})();</script>'''

total = sum(len(g['events']) for g in GROUPS)
npaseos = len(OUTINGS) + len(TROMPO)
cur = WEEKS[0]

portada = (head('Tijuana Ahorita // Guía semanal de Tijuana', '') +
    '<div class="tape"></div><header class="panel hero"><div>'
    '<p class="eyebrow">GUÍA SEMANAL // TIJUANA</p><h1>TIJUANA AHORITA</h1>'
    '<p class="tagline">Tu guía de la semana en Tijuana: qué ver, a dónde ir y qué no perderte, con fuentes para confirmar cada plan.</p></div></header>'
    '<section class="panel door"><p class="eyebrow">VISTA SEMANAL</p>'
    f'<h2><a href="semana/{cur["slug"]}.html">{E(cur["label"])}</a></h2>'
    f'<p class="small">{total} eventos con fecha, {npaseos} paseos por zona y {len(SPORTS_LEADS) + 1} fichas de deportes y lucha. '
    'Empieza por «Lo mejor de la semana» y baja a la agenda día por día.</p>'
    f'<p><a class="sgo" href="semana/{cur["slug"]}.html">Abrir la semana &rarr;</a></p></section>'
    '<section class="panel door"><p class="eyebrow">HISTORIAL</p>'
    '<h2><a href="semana/">Semanas anteriores</a></h2>'
    '<p class="small">Cada semana queda guardada con su propia dirección, para consultar qué hubo en fechas pasadas. '
    'Esta agenda arranca con la semana del 14 al 20 de diciembre de 2026; no hay semanas más antiguas.</p>'
    '<p><a class="sgo" href="semana/">Ver el historial &rarr;</a></p></section>'
    + FOOT + '</body></html>')

rows = ''.join(f'<li><a href="{w["slug"]}.html">{E(w["label"])}</a> <span class="small">semana/{w["slug"]}.html</span></li>' for w in WEEKS)
historial = (head('Tijuana Ahorita // Historial', '../') +
    '<header class="panel"><p class="eyebrow">HISTORIAL</p><h1>SEMANAS</h1>'
    '<p class="small">Todas las semanas publicadas, de la más reciente a la más antigua. Las semanas pasadas se conservan tal como se publicaron; '
    'esta agenda arranca en diciembre de 2026, así que no existen semanas más antiguas.</p></header>'
    f'<section class="panel"><ul class="days">{rows}</ul></section>' + FOOT + '</body></html>')

actual = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
          f'<meta http-equiv="refresh" content="0; url={cur["slug"]}.html"><title>Vista semanal</title></head>'
          f'<body><p><a href="{cur["slug"]}.html">{E(cur["label"])}</a></p></body></html>')

out = sys.argv[1] if len(sys.argv) > 1 else 'site'
os.makedirs(os.path.join(out, 'assets'), exist_ok=True)
os.makedirs(os.path.join(out, 'semana'), exist_ok=True)
shutil.copy('assets/style.css', os.path.join(out, 'assets/style.css'))
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(portada)
open(os.path.join(out, 'semana', f'{cur["slug"]}.html'), 'w', encoding='utf-8').write(week_page('../'))
open(os.path.join(out, 'semana', 'index.html'), 'w', encoding='utf-8').write(historial)
open(os.path.join(out, 'semana', 'actual.html'), 'w', encoding='utf-8').write(actual)
print('built', out, '| portada + semana/' + cur['slug'] + ' + historial + actual |', total, 'events +', npaseos, 'outings')
