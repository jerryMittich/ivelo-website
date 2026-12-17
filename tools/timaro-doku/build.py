"""Erzeugt die Dokumentation von Timaro als PDF, auf Deutsch und Italienisch.

Inhalt nach dem Code und den Texten im Repository time-clock (README, docs/support.md,
App-Texte), Stand Version 1.7.0. Gleiches Layout wie tools/tresorio-doku/build.py.

Aufruf aus dem Ordner ivelo-website:
    python3 tools/timaro-doku/build.py
Benötigt: reportlab. Schrift aus tools/fonts/, App-Icon tools/timaro-doku/timaro-icon.png.
Ergebnis: timaro/dokumentation/Timaro-Dokumentation.pdf und
          timaro/dokumentation/Timaro-Documentazione.pdf
"""

import argparse
import sys
from pathlib import Path

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents


VERSION = "1.7.0"
STAND = {"de": "17. Dezember 2026", "it": "17 dicembre 2026"}

_args = argparse.ArgumentParser()
_args.add_argument("--lang", choices=["de", "it"], help="nur diese Sprache (intern)")
ARGS = _args.parse_args()

SITE = Path(__file__).resolve().parent.parent.parent
HERE = Path(__file__).resolve().parent
FONTS = HERE.parent / "fonts"
OUT_DIR = SITE / "timaro" / "dokumentation"
OUT = {"de": OUT_DIR / "Timaro-Dokumentation.pdf", "it": OUT_DIR / "Timaro-Documentazione.pdf"}

if ARGS.lang is None:
    # Jede Sprache in einem eigenen Prozess, weil der Inhalt beim Import aufgebaut wird.
    import subprocess
    for lang in ("de", "it"):
        subprocess.run([sys.executable, __file__, "--lang", lang], check=True)
    sys.exit(0)

LANG = ARGS.lang

NAVY = colors.HexColor("#0B2A4A")
GOLD = colors.HexColor("#1A7FE0")
MUTED = colors.HexColor("#646B7D")
BORDER = colors.HexColor("#D9DCE3")
HEAD_BG = colors.HexColor("#E6F3FF")
TEXT = colors.HexColor("#1F2433")
NOTE_BG = colors.HexColor("#FEF3C7")
NOTE_BORDER = colors.HexColor("#F3D38A")
NOTE_TEXT = colors.HexColor("#92400E")
CODE_BG = colors.HexColor("#F2F3F7")

for weight in ["Regular", "Medium", "SemiBold", "Bold", "ExtraBold"]:
    pdfmetrics.registerFont(
        TTFont(f"Manrope-{weight}", FONTS / f"Manrope-{weight}.ttf")
    )
pdfmetrics.registerFontFamily(
    "Manrope",
    normal="Manrope-Regular",
    bold="Manrope-Bold",
    italic="Manrope-Regular",
    boldItalic="Manrope-Bold",
)

BODY = ParagraphStyle(
    "body", fontName="Manrope-Regular", fontSize=9.5, leading=14.5,
    textColor=TEXT, spaceAfter=6, alignment=TA_LEFT,
)
BULLET = ParagraphStyle(
    "bullet", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=3,
)
H1 = ParagraphStyle(
    "h1", fontName="Manrope-Bold", fontSize=22, leading=28, textColor=NAVY,
    spaceBefore=4, spaceAfter=6, keepWithNext=1,
)
H2 = ParagraphStyle(
    "h2", fontName="Manrope-Bold", fontSize=13.5, leading=18, textColor=NAVY,
    spaceBefore=12, spaceAfter=4, keepWithNext=1,
)
H3 = ParagraphStyle(
    "h3", fontName="Manrope-SemiBold", fontSize=10, leading=14, textColor=NAVY,
    spaceBefore=6, spaceAfter=2, keepWithNext=1,
)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.5, leading=12, spaceAfter=0)
CELL_HEAD = ParagraphStyle("cellhead", parent=CELL, fontName="Manrope-SemiBold", textColor=NAVY)
NOTE = ParagraphStyle("note", parent=BODY, fontSize=9, leading=13.5, textColor=NOTE_TEXT, spaceAfter=0)
CODE = ParagraphStyle("code", fontName="Courier", fontSize=8.5, leading=12, textColor=NAVY)


def md(text: str) -> str:
    """**fett** und `Code` in ReportLab-Markup."""
    out, bold, code = [], False, False
    i = 0
    while i < len(text):
        if text.startswith("**", i) and not code:
            out.append("</b>" if bold else "<b>")
            bold = not bold
            i += 2
        elif text[i] == "`":
            out.append("</font>" if code else '<font name="Courier" size="8.5">')
            code = not code
            i += 1
        else:
            ch = text[i]
            out.append({"&": "&amp;", "<": "&lt;", ">": "&gt;"}.get(ch, ch))
            i += 1
    return "".join(out)


class GoldBar(Flowable):
    def __init__(self, width=40, height=3):
        super().__init__()
        self.width, self.height = width, height

    def wrap(self, *_):
        return self.width, self.height + 10

    def draw(self):
        self.canv.setFillColor(GOLD)
        self.canv.rect(0, 6, self.width, self.height, stroke=0, fill=1)


story = []


def h1(text):
    p = Paragraph(text, H1)
    p.toc_level = 0
    bar = GoldBar()
    bar.keepWithNext = 1
    story.extend([p, bar])


def h2(text):
    p = Paragraph(text, H2)
    p.toc_level = 1
    story.append(p)


def h3(text):
    story.append(Paragraph(md(text), H3))


def p(text):
    story.append(Paragraph(md(text), BODY))


def bullets(*items):
    for item in items:
        story.append(Paragraph(md(item), BULLET, bulletText="•"))
    story.append(Spacer(1, 4))


def table(header, rows, widths):
    data = [[Paragraph(md(h), CELL_HEAD) for h in header]]
    data += [[Paragraph(md(c), CELL) for c in row] for row in rows]
    total = A4[0] - 2 * 20 * mm
    t = Table(data, colWidths=[w * total for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))


def note(label, text):
    t = Table([[Paragraph(f"<b>{label}:</b> " + md(text), NOTE)]], colWidths=[A4[0] - 40 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NOTE_BG),
        ("BOX", (0, 0), (-1, -1), 0.7, NOTE_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(Spacer(1, 4))
    story.append(t)
    story.append(Spacer(1, 10))


def code(*lines):
    t = Table([[Preformatted("\n".join(lines), CODE)]], colWidths=[A4[0] - 40 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))



# ---------------------------------------------------------------------------
# Inhalt
# ---------------------------------------------------------------------------

def T(de, it):
    return it if LANG == "it" else de


h1(T("1 Überblick", "1 Panoramica"))
p(T("Timaro ist eine Stempeluhr für das iPhone, die von selbst stempelt: Kommst du an deinem Arbeitsplatz an, "
    "stempelt Timaro dich ein. Gehst du, stempelt Timaro dich aus. Dazu kommen Pausen, Stundenkonto, Urlaub "
    "und Abwesenheiten, ein Stundenzettel pro Monat, Statistiken, Verdienst und Widgets.",
    "Timaro è un cartellino per iPhone che timbra da solo: quando arrivi al lavoro, Timaro timbra l'entrata. "
    "Quando te ne vai, timbra l'uscita. In più ci sono pause, banca ore, ferie e assenze, un cartellino "
    "mensile, statistiche, guadagno e widget."))
p(T("Der Grundsatz der App: **Alle Daten bleiben auf deinem iPhone.** Es gibt kein Konto, keinen Server, keine "
    "Werbung und kein Tracking.",
    "Il principio dell'app: **tutti i dati restano sul tuo iPhone.** Non c'è nessun account, nessun server, "
    "nessuna pubblicità e nessun tracciamento."))

h2(T("1.1 Eckdaten", "1.1 Dati principali"))
table(T(["Merkmal", "Wert"], ["Voce", "Valore"]), [
    [T("App-Name", "Nome dell'app"), "Timaro"],
    [T("Version", "Versione"), VERSION],
    [T("Plattform", "Piattaforma"), T("iPhone ab iOS 17 (App Store)", "iPhone da iOS 17 (App Store)")],
    [T("Sprachen", "Lingue"), T("Deutsch, Italienisch, Englisch; folgt der Sprache des iPhones",
                                "Italiano, tedesco, inglese; segue la lingua dell'iPhone")],
    [T("Preis", "Prezzo"), T("Kostenlos", "Gratuita")],
    [T("Datenspeicherung", "Archiviazione dati"), T("nur auf dem Gerät", "solo sul dispositivo")],
    [T("Externe Dienste", "Servizi esterni"), T("keine; nur Funktionen von Apple (Standort, Karten, Widgets, Mitteilungen)",
                                                "nessuno; solo funzioni di Apple (posizione, mappe, widget, notifiche)")],
], [0.3, 0.7])

h2(T("1.2 Funktionen auf einen Blick", "1.2 Funzioni in breve"))
bullets(*T([
    "**Automatisch stempeln**: jeder Arbeitsort ist ein Bereich auf der Karte (100–1000 m), auch im Hintergrund "
    "und nach einem Neustart",
    "**Schicht fortsetzen**: wer kurz weg ist und rechtzeitig zurückkommt, setzt dieselbe Schicht fort",
    "**Von Hand stempeln** mit Start, Pause, Weiter und Beenden, mit Live-Timer",
    "**Stundenkonto** mit Tagessoll und Anfangssaldo",
    "**Urlaub und Abwesenheiten**: Jahresanspruch, ganze und halbe Tage, Zeiträume ohne Wochenenden, eigene "
    "Abwesenheitsgründe mit Symbol und Farbe",
    "**Stundenzettel** pro Monat mit Wochendiagramm, Zusammenfassung und allen Schichten",
    "**Schlagwörter** für Schichten, zum Beispiel Homeoffice",
    "**Statistik** für Woche, Monat, Jahr, Gesamt oder eigenen Zeitraum",
    "**Verdienst** nach Stundenlohn pro Arbeitsort",
    "**Rundung** der Stempelzeiten auf 5, 10, 15 oder 30 Minuten",
    "**CSV-Export** und **CSV-Import** von Tagessummen aus anderen Apps",
    "**Widgets** für Home- und Sperrbildschirm, mit Stempeln direkt im Widget",
], [
    "**Timbratura automatica**: ogni luogo di lavoro è un'area sulla mappa (100–1000 m), anche in background "
    "e dopo un riavvio",
    "**Ripresa del turno**: chi si allontana poco e torna in tempo continua lo stesso turno",
    "**Timbratura manuale** con Inizio, Pausa, Riprendi e Termina, con timer in tempo reale",
    "**Banca ore** con obiettivo giornaliero e saldo iniziale",
    "**Ferie e assenze**: ferie spettanti per anno, giornate intere e mezze giornate, periodi senza weekend, "
    "motivi di assenza propri con icona e colore",
    "**Cartellino** mensile con grafico settimanale, riepilogo e tutti i turni",
    "**Etichette** per i turni, per esempio smart working",
    "**Statistiche** per settimana, mese, anno, sempre o periodo personalizzato",
    "**Guadagno** in base alla paga oraria di ogni luogo di lavoro",
    "**Arrotondamento** delle timbrature a 5, 10, 15 o 30 minuti",
    "**Esportazione CSV** e **importazione CSV** dei totali giornalieri da altre app",
    "**Widget** per schermata Home e schermata di blocco, con timbratura direttamente dal widget",
]))

h1(T("2 Funktionen im Einzelnen", "2 Le funzioni nel dettaglio"))
p(T("Die App hat fünf Bereiche in der unteren Leiste: **Stempeln**, **Zeiten**, **Urlaub**, **Statistik** und "
    "**Einstellungen**.",
    "L'app ha cinque sezioni nella barra in basso: **Timbra**, **Cartellino**, **Ferie**, **Statistiche** e "
    "**Impostazioni**."))

h2(T("2.1 Erster Start", "2.1 Primo avvio"))
p(T("Beim ersten Start erklärt Timaro kurz, was die App kann. Mit **„Los geht's“** fragt sie nach dem "
    "Standortzugriff und nach Mitteilungen. Für das automatische Stempeln braucht Timaro den Standortzugriff "
    "**„Immer“**: iOS fragt zuerst „Beim Verwenden“ und danach „Immer“. Von Hand stempeln geht auch ganz ohne "
    "Standortzugriff.",
    "Al primo avvio Timaro spiega brevemente cosa fa l'app. Con **«Inizia»** chiede l'accesso alla posizione e "
    "il permesso per le notifiche. Per la timbratura automatica Timaro ha bisogno dell'accesso alla posizione "
    "**«Sempre»**: iOS chiede prima «Durante l'uso» e poi «Sempre». La timbratura manuale funziona anche senza "
    "accesso alla posizione."))

h2(T("2.2 Arbeitsorte und automatisches Stempeln", "2.2 Luoghi di lavoro e timbratura automatica"))
p(T("Arbeitsorte legst du unter **Einstellungen › Arbeitsorte** an: Name, Farbe, Adresse suchen oder "
    "„Aktuellen Standort verwenden“, Radius und Stundenlohn. Durch Tippen auf die Karte versetzt du die "
    "Stecknadel.",
    "I luoghi di lavoro si aggiungono in **Impostazioni › Luoghi di lavoro**: nome, colore, ricerca "
    "dell'indirizzo o «Usa posizione attuale», raggio e paga oraria. Toccando la mappa si sposta il segnaposto."))
bullets(*T([
    "Ist **„Automatisch ein-/ausstempeln“** eingeschaltet, überwacht iOS den Bereich um den Arbeitsort. Beim "
    "Betreten startet eine Schicht, beim Verlassen endet sie.",
    "Der **Radius** reicht von 100 bis 1000 m. Ab 150 m funktioniert es am zuverlässigsten.",
    "Das klappt im Hintergrund und nach einem Neustart, weil iOS die App beim Überschreiten der Grenze startet.",
    "iOS kann höchstens **20 Orte** gleichzeitig überwachen. Nur die ersten 20 werden automatisch gestempelt.",
    "iOS meldet das Betreten oder Verlassen manchmal mit einigen Minuten Verzögerung, im Stromsparmodus "
    "auch später.",
    "Auf Wunsch schickt Timaro bei jedem automatischen Stempeln eine **Mitteilung**.",
], [
    "Se **«Timbra in automatico»** è attivo, iOS controlla l'area intorno al luogo di lavoro. Entrando inizia "
    "un turno, uscendo il turno finisce.",
    "Il **raggio** va da 100 a 1000 m. Da 150 m in su funziona in modo più affidabile.",
    "Funziona in background e dopo un riavvio, perché iOS avvia l'app quando si attraversa il confine.",
    "iOS può monitorare al massimo **20 luoghi** contemporaneamente. Solo i primi 20 vengono timbrati in automatico.",
    "A volte iOS segnala l'entrata o l'uscita con qualche minuto di ritardo, in modalità risparmio energetico "
    "anche più tardi.",
    "Se lo desideri, Timaro invia una **notifica** a ogni timbratura automatica.",
]))
h3(T("Schicht fortsetzen", "Ripresa del turno"))
p(T("Gehst du mittags kurz weg oder springt das GPS, beginnt nicht gleich eine neue Schicht: Kommst du innerhalb "
    "der eingestellten Zeit zurück, läuft dieselbe Schicht weiter. Einstellbar unter „Schicht fortsetzen, wenn "
    "zurück innerhalb von“: Aus, 5 (Standard), 10, 15, 30 oder 60 Minuten.",
    "Se a pranzo ti allontani un attimo o il GPS oscilla, non parte subito un nuovo turno: se torni entro il "
    "tempo impostato, continua lo stesso turno. Si imposta in «Riprendi il turno se torni entro»: No, 5 "
    "(predefinito), 10, 15, 30 o 60 minuti."))

h2(T("2.3 Von Hand stempeln", "2.3 Timbratura manuale"))
bullets(*T([
    "**Start** am Morgen, **Pause** und **Weiter** am Mittag, **Beenden** am Abend.",
    "Der Live-Timer läuft während der Arbeit und hält in der Pause an.",
    "Die Startseite zeigt die heutige Arbeitszeit im Verhältnis zum Tagessoll, die Uhrzeit, zu der das Soll "
    "erreicht ist, die Pausen, das Stundenkonto, den Resturlaub und die laufende Woche.",
    "Stempelzeiten lassen sich runden: exakt (Standard), auf 5, 10, 15 oder 30 Minuten.",
], [
    "**Inizio** al mattino, **Pausa** e **Riprendi** a pranzo, **Termina** la sera.",
    "Il timer scorre durante il lavoro e si ferma durante la pausa.",
    "La pagina iniziale mostra l'orario di lavoro di oggi rispetto all'obiettivo giornaliero, l'ora in cui "
    "l'obiettivo viene raggiunto, le pause, la banca ore, le ferie residue e la settimana in corso.",
    "Le timbrature si possono arrotondare: esatte (predefinito), a 5, 10, 15 o 30 minuti.",
]))

h2(T("2.4 Stundenkonto", "2.4 Banca ore"))
p(T("Jeder abgeschlossene Arbeitstag wird mit dem **Tagessoll** verglichen (Standard 8 Stunden, einstellbar von "
    "0 bis 12 Stunden in halben Stunden). Zeit über dem Soll wird dem Stundenkonto gutgeschrieben, kürzere Tage "
    "werden daraus ausgeglichen. Tage ohne Schicht, etwa Wochenenden und Feiertage, zählen nicht. Ein Tag mit "
    "laufender Schicht wird erst nach dem Beenden gebucht.",
    "Ogni giornata lavorativa conclusa viene confrontata con l'**obiettivo giornaliero** (predefinito 8 ore, "
    "impostabile da 0 a 12 ore a mezz'ore). Il tempo oltre l'obiettivo va nella banca ore, i giorni più corti "
    "vengono coperti da essa. I giorni senza turni, come weekend e festivi, non contano. Un giorno con un "
    "turno in corso viene registrato solo dopo la fine del turno."))
p(T("Mit dem **Anfangssaldo** übernimmst du bestehende Überstunden oder korrigierst das Konto "
    "(bis ±200 Stunden, in Schritten von 15 Minuten).",
    "Con il **saldo iniziale** riporti straordinari esistenti o correggi la banca ore (fino a ±200 ore, a "
    "passi di 15 minuti)."))

h2(T("2.5 Urlaub und Abwesenheiten", "2.5 Ferie e assenze"))
bullets(*T([
    "**Urlaubsanspruch** pro Jahr (Standard 30 Tage), einstellbar im Bereich Urlaub. Ohne eigene Angabe gilt der Anspruch des Vorjahres.",
    "Ganze und **halbe Tage**; Zeiträume von–bis, auf Wunsch ohne Wochenenden.",
    "Übersicht über genommene, geplante und übrige Urlaubstage.",
    "Ein halber Urlaubstag halbiert das Tagessoll, ein ganzer setzt es auf null.",
    "**Andere Abwesenheiten** wie Krankheit, Vaterschaftsurlaub oder Hochzeitsurlaub senken das Tagessoll "
    "wie Urlaub, zählen aber nicht zum Urlaubsanspruch.",
    "Die Abwesenheitsgründe legst du in den Einstellungen fest, jeweils mit Symbol und Farbe. Gelb bleibt dem "
    "Urlaub vorbehalten. Wird ein Grund entfernt, bleiben die damit eingetragenen Tage erhalten.",
    "Mit **„Auswählen“** lassen sich mehrere Tage auf einmal löschen.",
], [
    "**Ferie spettanti** per anno (predefinite 30 giorni), impostabili nella sezione Ferie. Senza un valore proprio vale quello dell'anno precedente.",
    "Giornate intere e **mezze giornate**; periodi dal–al, se vuoi escludendo i weekend.",
    "Panoramica delle ferie godute, pianificate e residue.",
    "Mezza giornata di ferie dimezza l'obiettivo del giorno, una giornata intera lo azzera.",
    "Le **altre assenze** come malattia, congedo di paternità o congedo matrimoniale riducono l'obiettivo del "
    "giorno come le ferie, ma non vengono scalate dalle ferie spettanti.",
    "I motivi di assenza si definiscono nelle impostazioni, ognuno con icona e colore. Il giallo è riservato "
    "alle ferie. Se un motivo viene rimosso, i giorni già inseriti con esso restano.",
    "Con **«Seleziona»** si possono eliminare più giorni in una volta.",
]))

h2(T("2.6 Zeiten (Stundenzettel)", "2.6 Cartellino"))
bullets(*T([
    "Zwischen den Monaten wischen. Jeder Monat zeigt ein Wochendiagramm im Vergleich zum Tagessoll: Urlaub in "
    "Gelb, andere Abwesenheiten in der Farbe ihres Grundes.",
    "Darunter stehen die Monatszusammenfassung (Soll, gearbeitet, Differenz) und die Schichten nach Tagen, "
    "mit Pausen und Notizen.",
    "Eine Schicht antippen, um sie zu bearbeiten: Arbeitsort, Beginn, Ende, Pause, Schlagwörter und Notiz. "
    "Mit **+** trägst du eine Schicht von Hand nach.",
    "Automatisch gestempelte Schichten sind mit einem Standort-Symbol gekennzeichnet.",
], [
    "Si scorre tra i mesi. Ogni mese mostra un grafico settimanale rispetto all'obiettivo giornaliero: ferie in "
    "giallo, altre assenze nel colore del loro motivo.",
    "Sotto ci sono il riepilogo del mese (obiettivo, lavorato, differenza) e i turni per giorno, con pause e note.",
    "Toccando un turno lo si modifica: luogo di lavoro, inizio, fine, pausa, etichette e nota. Con **+** si "
    "aggiunge un turno a mano.",
    "I turni timbrati in automatico sono contrassegnati da un simbolo di posizione.",
]))

h2(T("2.7 Schlagwörter", "2.7 Etichette"))
p(T("Schlagwörter wie „Homeoffice“ legst du in den Einstellungen an und wählst sie beim Eintragen oder "
    "Bearbeiten einer Schicht aus. Sie erscheinen im Stundenzettel, im CSV-Export und in der Statistik. Wird ein "
    "Schlagwort entfernt, bleibt es bei den Schichten erhalten, die es schon haben.",
    "Le etichette come «Smart working» si creano nelle impostazioni e si scelgono quando si aggiunge o si "
    "modifica un turno. Compaiono nel cartellino, nell'esportazione CSV e nelle statistiche. Se un'etichetta "
    "viene rimossa, resta sui turni che la hanno già."))

h2(T("2.8 Statistik", "2.8 Statistiche"))
p(T("Für eine Woche, einen Monat, ein Jahr, die gesamte Zeit oder einen eigenen Zeitraum, auf Wunsch nur für "
    "einen Arbeitsort oder ein Schlagwort:",
    "Per una settimana, un mese, un anno, tutto il periodo o un periodo personalizzato, se vuoi solo per un "
    "luogo di lavoro o un'etichetta:"))
bullets(*T([
    "Summen: gearbeitet, Überstunden, Arbeitstage, Durchschnitt pro Arbeitstag, Pausen, Verdienst und freie Tage",
    "Diagramme: Stunden pro Tag, Woche oder Monat, Durchschnitt pro Wochentag, Stunden pro Arbeitsort und "
    "pro Schlagwort",
    "Eine Liste pro Zeitabschnitt",
], [
    "Totali: lavorato, straordinari, giorni lavorativi, media per giorno lavorativo, pause, guadagno e giorni liberi",
    "Grafici: ore al giorno, alla settimana o al mese, media per giorno della settimana, ore per luogo di "
    "lavoro e per etichetta",
    "Un elenco per periodo",
]))

h2(T("2.9 Verdienst", "2.9 Guadagno"))
p(T("Pro Arbeitsort lässt sich ein Stundenlohn hinterlegen. Timaro rechnet daraus den Verdienst jeder Schicht "
    "und zeigt ihn in der Statistik und im CSV-Export. Währung und Zahlenformat folgen den Einstellungen des iPhones.",
    "Per ogni luogo di lavoro si può indicare una paga oraria. Timaro calcola il guadagno di ogni turno e lo "
    "mostra nelle statistiche e nell'esportazione CSV. Valuta e formato dei numeri seguono le impostazioni "
    "dell'iPhone."))

h2(T("2.10 Export und Import", "2.10 Esportazione e importazione"))
bullets(*T([
    "**Alle Schichten exportieren (CSV)** in den Einstellungen oder über das Teilen-Symbol im Stundenzettel. "
    "Die Datei enthält Arbeitsort, Beginn, Ende, Pause, Stunden, Verdienst, automatisch ja/nein, Schlagwörter "
    "und Notiz und lässt sich mit Excel, Numbers oder Google Tabellen öffnen.",
    "**Zeiten importieren (CSV)** übernimmt Tagessummen aus anderen Stempeluhr-Apps im Format "
    "`Datum;Stunden;Sollstunden;Überstunden;Pause;Abwesenheitstyp`. Vor dem Import zeigt Timaro, wie viele "
    "Tage übernommen werden. Abwesenheitstage und Tage ohne Zeit werden übersprungen, Tage mit vorhandenen "
    "Schichten bleiben unverändert.",
], [
    "**Esporta tutti i turni (CSV)** nelle impostazioni o con l'icona di condivisione nel cartellino. Il file "
    "contiene luogo di lavoro, inizio, fine, pausa, ore, guadagno, automatico sì/no, etichette e nota e si apre "
    "con Excel, Numbers o Fogli Google.",
    "**Importa orari (CSV)** riprende i totali giornalieri da altre app di timbratura nel formato "
    "`Datum;Stunden;Sollstunden;Überstunden;Pause;Abwesenheitstyp`. Prima dell'importazione Timaro mostra "
    "quanti giorni verranno ripresi. I giorni di assenza e quelli senza orario vengono saltati, i giorni che "
    "hanno già turni restano invariati.",
]))

h2(T("2.11 Widgets", "2.11 Widget"))
table(T(["Ort", "Größen", "Inhalt"], ["Dove", "Dimensioni", "Contenuto"]), T([
    ["Home-Bildschirm", "klein, mittel", "Live-Timer, Beginn und Pausen, Tagesfortschritt, Stundenkonto, Resturlaub; "
                                         "Tasten Start, Pause, Weiter und Beenden"],
    ["Sperrbildschirm", "rund, rechteckig, als Zeile", "laufende Zeit, Pause, Tagesfortschritt und Stundenkonto in Kurzform"],
], [
    ["Schermata Home", "piccolo, medio", "timer, inizio e pause, avanzamento della giornata, banca ore, ferie residue; "
                                         "pulsanti Inizio, Pausa, Riprendi e Termina"],
    ["Schermata di blocco", "rotondo, rettangolare, in linea", "tempo in corso, pausa, avanzamento della giornata e banca ore in breve"],
]), [0.22, 0.24, 0.54])
p(T("Die Tasten im Widget stempeln direkt, ohne die App zu öffnen. Zeigt ein Widget einen alten Stand, Timaro "
    "kurz öffnen: iOS aktualisiert Widgets nach eigenem Zeitplan.",
    "I pulsanti del widget timbrano direttamente, senza aprire l'app. Se un widget mostra dati vecchi, basta "
    "aprire Timaro un attimo: iOS aggiorna i widget secondo i propri tempi."))

h2(T("2.12 Einstellungen", "2.12 Impostazioni"))
table(T(["Bereich", "Inhalt"], ["Sezione", "Contenuto"]), T([
    ["Oben", "Arbeitsorte, Schlagwörter, Abwesenheitsgründe"],
    ["Automatisches Stempeln", "Standortzugriff (mit „iOS-Einstellungen öffnen“), Mitteilung bei automatischem "
                               "Stempeln, Schicht fortsetzen"],
    ["Stundenkonto", "Tagessoll, Anfangssaldo"],
    ["Zeiten", "Stempelzeiten runden"],
    ["Daten", "Alle Schichten exportieren (CSV), Zeiten importieren (CSV), Version"],
], [
    ["In alto", "Luoghi di lavoro, etichette, motivi di assenza"],
    ["Timbratura automatica", "accesso alla posizione (con «Apri Impostazioni iOS»), notifica delle timbrature "
                              "automatiche, ripresa del turno"],
    ["Banca ore", "obiettivo giornaliero, saldo iniziale"],
    ["Cartellino", "arrotondamento delle timbrature"],
    ["Dati", "esporta tutti i turni (CSV), importa orari (CSV), versione"],
]), [0.3, 0.7])
p(T("Den Urlaubsanspruch stellst du im Bereich **Urlaub** ein.",
    "Le ferie spettanti si impostano nella sezione **Ferie**."))

h1(T("3 Datenschutz", "3 Privacy"))
bullets(*T([
    "**Alle Daten bleiben auf dem iPhone.** Arbeitsorte, Schichten, Urlaub und Einstellungen liegen nur auf dem "
    "Gerät. Es gibt kein Konto, keinen Server, keine Analyse, keine Werbung und kein Tracking.",
    "Der **Standort** wird nur genutzt, um das Ankommen an deinen Arbeitsorten und das Verlassen zu erkennen. "
    "Timaro speichert keinen Standortverlauf und gibt den Standort nicht weiter.",
    "**Karten und Adresssuche** kommen von Apple (MapKit).",
    "**Mitteilungen** sind lokal auf dem iPhone geplant.",
    "**Sicherung**: Die Daten sind im iCloud- oder Computer-Backup des iPhones enthalten. Zusätzlich lässt sich "
    "jederzeit ein CSV-Export erstellen.",
    "**Löschen**: Wird die App gelöscht, sind alle Daten entfernt.",
    "Im App Store hat Timaro die Datenschutz-Angabe „Keine Daten erfasst“.",
], [
    "**Tutti i dati restano sull'iPhone.** Luoghi di lavoro, turni, ferie e impostazioni si trovano solo sul "
    "dispositivo. Non c'è nessun account, nessun server, nessuna analisi, nessuna pubblicità e nessun tracciamento.",
    "La **posizione** viene usata solo per riconoscere quando arrivi ai tuoi luoghi di lavoro e quando te ne "
    "vai. Timaro non salva una cronologia delle posizioni e non le trasmette a nessuno.",
    "**Mappe e ricerca degli indirizzi** sono fornite da Apple (MapKit).",
    "Le **notifiche** sono programmate in locale sull'iPhone.",
    "**Backup**: i dati sono inclusi nel backup iCloud o sul computer dell'iPhone. In più si può creare in "
    "qualsiasi momento un'esportazione CSV.",
    "**Eliminazione**: eliminando l'app vengono rimossi tutti i dati.",
    "Nell'App Store Timaro ha l'indicazione sulla privacy «Dati non raccolti».",
]))

h1(T("4 Hilfe bei Problemen", "4 Aiuto in caso di problemi"))
h2(T("4.1 Automatisches Stempeln funktioniert nicht", "4.1 La timbratura automatica non funziona"))
bullets(*T([
    "iOS-Einstellungen › Timaro › Standort: **Immer** und **Genauer Standort** müssen aktiv sein.",
    "Beim Arbeitsort muss „Automatisch ein-/ausstempeln“ eingeschaltet sein.",
    "Einen Radius von mindestens 150 m wählen. Kleinere Radien erkennt iOS unzuverlässig.",
    "Verzögerungen von einigen Minuten sind normal, im Stromsparmodus auch längere.",
], [
    "Impostazioni di iOS › Timaro › Posizione: **Sempre** e **Posizione esatta** devono essere attivi.",
    "Per il luogo di lavoro deve essere attivo «Timbra in automatico».",
    "Scegliere un raggio di almeno 150 m. iOS riconosce i raggi più piccoli in modo poco affidabile.",
    "Ritardi di qualche minuto sono normali, in modalità risparmio energetico anche più lunghi.",
]))
h2(T("4.2 Grenzen", "4.2 Limiti"))
bullets(*T([
    "Timaro gibt es nur für das iPhone.",
    "Höchstens 20 Arbeitsorte werden automatisch gestempelt.",
    "Es gibt keine Synchronisierung zwischen mehreren Geräten.",
    "Der CSV-Import übernimmt Tagessummen, keine einzelnen Stempelzeiten.",
], [
    "Timaro è disponibile solo per iPhone.",
    "Al massimo 20 luoghi di lavoro vengono timbrati in automatico.",
    "Non c'è sincronizzazione tra più dispositivi.",
    "L'importazione CSV riprende i totali giornalieri, non le singole timbrature.",
]))
h2(T("4.3 Kontakt", "4.3 Contatti"))
p(T("Fragen, Probleme oder Ideen an **support@ivelo.app**. Hilfreich sind iPhone-Modell, iOS-Version, "
    "Timaro-Version (Einstellungen › Version) und eine kurze Beschreibung, was passiert ist.",
    "Domande, problemi o idee a **support@ivelo.app**. Sono utili modello di iPhone, versione di iOS, versione "
    "di Timaro (Impostazioni › Versione) e una breve descrizione di cosa è successo."))


# ---------------------------------------------------------------------------
# Seitenaufbau
# ---------------------------------------------------------------------------

class Doc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        level = getattr(flowable, "toc_level", None)
        if level is not None:
            self.notify("TOCEntry", (level, flowable.getPlainText(), self.page))


def cover(canvas, doc):
    w, h = A4
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, w, h, stroke=0, fill=1)
    x = 25 * mm
    canvas.drawImage(str(HERE / "timaro-icon.png"),
                     x, h - 95 * mm, 26 * mm, 26 * mm, mask="auto")
    canvas.setFillColor(colors.white)
    canvas.setFont("Manrope-ExtraBold", 34)
    canvas.drawString(x, h - 120 * mm, "Timaro")
    canvas.setFillColor(GOLD)
    canvas.rect(x, h - 128 * mm, 18 * mm, 1.3 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#E6EAF2"))
    canvas.setFont("Manrope-Medium", 12)
    canvas.drawString(x, h - 140 * mm, T("Die Stempeluhr, die von selbst stempelt",
                                         "Il cartellino che timbra da solo"))
    canvas.drawString(x, h - 160 * mm, T("Dokumentation der App: Funktionen, Datenschutz und Hilfe",
                                         "Documentazione dell'app: funzioni, privacy e aiuto"))
    canvas.setFillColor(colors.HexColor("#AEB6C8"))
    canvas.setFont("Manrope-Regular", 8.5)
    canvas.drawString(x, h - 225 * mm, T(f"Version {VERSION} · iPhone", f"Versione {VERSION} · iPhone"))
    canvas.drawString(x, h - 230 * mm, T("Stand: ", "Aggiornato al ") + STAND[LANG])
    canvas.drawString(x, h - 235 * mm, "ivelo.app/timaro")
    canvas.restoreState()


def page(canvas, doc):
    w, h = A4
    canvas.saveState()
    canvas.setFont("Manrope-ExtraBold", 7.5)
    canvas.setFillColor(NAVY)
    canvas.drawString(20 * mm, h - 13 * mm, "TIMARO")
    canvas.setFont("Manrope-Regular", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(w - 20 * mm, h - 13 * mm, T(f"Dokumentation · Version {VERSION}", f"Documentazione · Versione {VERSION}"))
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(20 * mm, h - 15.5 * mm, w - 20 * mm, h - 15.5 * mm)
    canvas.drawString(20 * mm, 12 * mm, T("Stand: ", "Aggiornato al ") + STAND[LANG])
    canvas.drawRightString(w - 20 * mm, 12 * mm, T("Seite ", "Pagina ") + str(doc.page))
    canvas.restoreState()


def build():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = Doc(
        str(OUT[LANG]), pagesize=A4, lang=LANG,
        title=T("Timaro – Dokumentation", "Timaro – Documentazione"),
        subject=T("Funktionen, Datenschutz und Hilfe", "Funzioni, privacy e aiuto"),
        author="iVelo Apps",
    )
    w, h = A4
    content = Frame(20 * mm, 20 * mm, w - 40 * mm, h - 45 * mm, id="content",
                    leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[Frame(0, 0, w, h)], onPage=cover),
        PageTemplate(id="page", frames=[content], onPage=page),
    ])

    toc = TableOfContents(dotsMinLevel=1)
    toc.levelStyles = [
        ParagraphStyle("toc0", fontName="Manrope-SemiBold", fontSize=10, leading=14,
                       textColor=NAVY, spaceBefore=6),
        ParagraphStyle("toc1", fontName="Manrope-Regular", fontSize=9, leading=13,
                       textColor=TEXT, leftIndent=14),
    ]
    front = [
        NextPageTemplate("page"), PageBreak(),
        Paragraph(T("Inhalt", "Indice"), H1), GoldBar(), toc, PageBreak(),
    ]
    doc.multiBuild(front + story)


build()
print(f"Geschrieben: {OUT[LANG]}")
