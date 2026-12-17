"""Erzeugt die Nutzer-Dokumentation von Tresorio als PDF, auf Deutsch und Italienisch.

Grundlage ist docs/build_documentation.py im Repository tresorio-app (Kapitel 1–3 und
"Grenzen und Hinweise"). Technik, Server und Release bleiben bewusst draußen, weil die
PDFs öffentlich auf ivelo.app liegen.

Aufruf aus dem Ordner ivelo-website:
    python3 tools/tresorio-doku/build.py --app ../tresorio-app
Benötigt: reportlab. Schrift und App-Icon kommen aus dem tresorio-app-Repository.
Ergebnis: tresorio/dokumentation/Tresorio-Dokumentation.pdf und
          tresorio/dokumentation/Tresorio-Documentazione.pdf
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


VERSION = "1.2.0"
STAND = {"de": "17. Dezember 2026", "it": "17 dicembre 2026"}

_args = argparse.ArgumentParser()
_args.add_argument("--app", default="../tresorio-app", help="Pfad zum tresorio-app-Repository")
_args.add_argument("--lang", choices=["de", "it"], help="nur diese Sprache (intern)")
ARGS = _args.parse_args()

SITE = Path(__file__).resolve().parent.parent.parent
ROOT = Path(ARGS.app).resolve()
OUT_DIR = SITE / "tresorio" / "dokumentation"
OUT = {"de": OUT_DIR / "Tresorio-Dokumentation.pdf", "it": OUT_DIR / "Tresorio-Documentazione.pdf"}

if ARGS.lang is None:
    # Jede Sprache in einem eigenen Prozess, weil der Inhalt beim Import aufgebaut wird.
    import subprocess
    for lang in ("de", "it"):
        subprocess.run([sys.executable, __file__, "--app", str(ROOT), "--lang", lang], check=True)
    sys.exit(0)

LANG = ARGS.lang

NAVY = colors.HexColor("#14213D")
GOLD = colors.HexColor("#C9A227")
MUTED = colors.HexColor("#646B7D")
BORDER = colors.HexColor("#D9DCE3")
HEAD_BG = colors.HexColor("#EDEFF4")
TEXT = colors.HexColor("#1F2433")
NOTE_BG = colors.HexColor("#FEF3C7")
NOTE_BORDER = colors.HexColor("#F3D38A")
NOTE_TEXT = colors.HexColor("#92400E")
CODE_BG = colors.HexColor("#F2F3F7")

for weight in ["Regular", "Medium", "SemiBold", "Bold", "ExtraBold"]:
    pdfmetrics.registerFont(
        TTFont(f"Manrope-{weight}", ROOT / "assets" / "fonts" / f"Manrope-{weight}.ttf")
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
# Inhalt (Nutzer-Fassung: ohne Technik, Server und Release)
# ---------------------------------------------------------------------------

def T(de, it):
    return it if LANG == "it" else de


h1(T("1 Überblick", "1 Panoramica"))
p(T("Tresorio ist ein verschlüsselter Tresor für persönliche Dokumente: Ausweise, Pässe, Führerscheine, "
    "Gesundheitskarten, Fahrzeugscheine, Versicherungen und Verträge. Dokumente werden mit der Kamera "
    "gescannt, das Ablaufdatum wird automatisch erkannt, und die App erinnert rechtzeitig vor dem Ablauf. Ein "
    "Tresor kann Dokumente mehrerer Personen enthalten, zum Beispiel von Partner/in und Kindern.",
    "Tresorio è una cassaforte cifrata per i documenti personali: carte d'identità, passaporti, patenti, "
    "tessere sanitarie, carte di circolazione, assicurazioni e contratti. I documenti si scansionano con la "
    "fotocamera, la data di scadenza viene riconosciuta automaticamente e l'app avvisa in tempo prima che "
    "scada. Una cassaforte può contenere i documenti di più persone, per esempio del partner e dei figli."))
p(T("Der Grundsatz der App: **Alles bleibt verschlüsselt auf dem Handy.** Es gibt kein Konto, solange man das "
    "Cloud-Backup nicht nutzt. Auch das Backup enthält nur verschlüsselte Daten, die sich allein mit dem "
    "Wiederherstellungsschlüssel öffnen lassen. Diesen Schlüssel kennt nur der Nutzer.",
    "Il principio dell'app: **tutto resta cifrato sul telefono.** Non serve alcun account finché non si usa il "
    "backup cloud. Anche il backup contiene solo dati cifrati, che si possono aprire unicamente con la chiave "
    "di recupero. Questa chiave la conosce solo l'utente."))
p(T("Die Dokumenttypen sind auf Italien und Südtirol zugeschnitten (Carta d'identità, Tessera sanitaria, Codice "
    "fiscale). Die App ist auf Deutsch und Italienisch verfügbar.",
    "I tipi di documento sono pensati per l'Italia e l'Alto Adige (carta d'identità, tessera sanitaria, codice "
    "fiscale). L'app è disponibile in italiano e in tedesco."))

h2(T("1.1 Eckdaten", "1.1 Dati principali"))
table(T(["Merkmal", "Wert"], ["Voce", "Valore"]), [
    [T("App-Name", "Nome dell'app"), "Tresorio"],
    ["Version", f"{VERSION}"] if LANG == "de" else ["Versione", f"{VERSION}"],
    [T("Plattformen", "Piattaforme"), T("Android (Google Play), iPhone (App Store)", "Android (Google Play), iPhone (App Store)")],
    [T("Sprachen", "Lingue"), T("Deutsch, Italienisch; Standard ist die Sprache des Handys, umstellbar in den Einstellungen",
                                "Italiano, tedesco; di base la lingua del telefono, modificabile nelle impostazioni")],
    [T("Darstellung", "Aspetto"), T("Hell, Dunkel oder wie am Handy", "Chiaro, scuro o come il telefono")],
    [T("Verschlüsselung", "Crittografia"), "AES-256 (SQLCipher, AES-256-GCM)"],
    [T("Bezahlmodell", "Prezzo"), T("Kostenlos mit Grenzen; Tresorio Plus als Monats- oder Jahresabo",
                                    "Gratuito con limiti; Tresorio Plus come abbonamento mensile o annuale")],
    [T("Externe Dienste", "Servizi esterni"), T("Supabase (Backup, Server in Frankfurt), RevenueCat (Abos)",
                                                "Supabase (backup, server a Francoforte), RevenueCat (abbonamenti)")],
], [0.3, 0.7])

h2(T("1.2 Funktionen auf einen Blick", "1.2 Funzioni in breve"))
bullets(*T([
    "**Karte oder Dokument** (neu in 1.2.0): Karten mit Vorder- und Rückseite, Dokumente wie Verträge "
    "mit bis zu 30 Seiten im A4-Format",
    "**Scannen** mit automatischem Zuschnitt",
    "**Datei hochladen**: PDF oder Bild vom Gerät übernehmen",
    "**Ablaufdatum erkennen** per Texterkennung auf dem Gerät, auch aus der maschinenlesbaren Zone (MRZ)",
    "**Erinnerungen** 90, 30 oder 7 Tage vor Ablauf",
    "**Familie**: Dokumente nach Personen getrennt",
    "**Kategorien**: vier Standard-Kategorien plus eigene mit Symbol",
    "**Suche** über alle Dokumente, unabhängig von Akzenten und Groß-/Kleinschreibung",
    "**Ansicht** aller Seiten zum Blättern, Vollbild mit Zoom (neu in 1.2.0)",
    "**Export** als PDF (Ausweise in Originalgröße, Dokumente Seite für Seite auf A4) oder als Bilder, "
    "zum Teilen oder Speichern",
    "**App-Sperre** mit 6-stelliger PIN, Fingerabdruck, Face ID oder Touch ID",
    "**Cloud-Backup** mit Ende-zu-Ende-Verschlüsselung (Plus)",
], [
    "**Tessera o documento** (novità della 1.2.0): tessere con fronte e retro, documenti come i contratti "
    "con fino a 30 pagine in formato A4",
    "**Scansione** con ritaglio automatico",
    "**Carica file**: importa un PDF o un'immagine dal dispositivo",
    "**Riconoscimento della scadenza** tramite lettura del testo sul dispositivo, anche dalla zona a lettura ottica (MRZ)",
    "**Promemoria** 90, 30 o 7 giorni prima della scadenza",
    "**Famiglia**: documenti separati per persona",
    "**Categorie**: quattro categorie predefinite più categorie proprie con simbolo",
    "**Ricerca** in tutti i documenti, senza badare ad accenti e maiuscole",
    "**Visualizzazione** di tutte le pagine da sfogliare, schermo intero con zoom (novità della 1.2.0)",
    "**Esportazione** in PDF (documenti d'identità in dimensioni reali, documenti pagina per pagina su A4) "
    "o come immagini, da condividere o salvare",
    "**Blocco dell'app** con PIN a 6 cifre, impronta digitale, Face ID o Touch ID",
    "**Backup cloud** con crittografia end-to-end (Plus)",
]))

h1(T("2 Funktionen im Einzelnen", "2 Le funzioni nel dettaglio"))
p(T("Die App hat drei Bereiche in der unteren Leiste: **Start**, **Suche** und **Einstellungen**. Beide Nebenseiten "
    "behalten ihren Zustand, und die Zurück-Taste führt aus Suche oder Einstellungen zuerst zur Startseite.",
    "L'app ha tre sezioni nella barra in basso: **Home**, **Cerca** e **Impostazioni**. Le due pagine secondarie "
    "mantengono il loro stato, e il tasto Indietro da Cerca o Impostazioni riporta prima alla Home."))

h2(T("2.1 Erster Start", "2.1 Primo avvio"))
p(T("Beim ersten Start zeigt die App einen Willkommensbildschirm mit den Kernversprechen (verschlüsselt auf "
    "dem Handy, Erinnerungen, Familie, Schutz durch Fingerabdruck oder PIN). Danach gibt es zwei Wege:",
    "Al primo avvio l'app mostra una schermata di benvenuto con le promesse principali (cifrati sul telefono, "
    "promemoria, famiglia, protezione con impronta o PIN). Poi ci sono due strade:"))
bullets(*T([
    "**Tresor einrichten**: Vorname eingeben (er bleibt nur auf dem Handy und wird zur Person „Ich“), 6-stellige "
    "PIN festlegen und bestätigen, optional Fingerabdruck bzw. Face ID einschalten.",
    "**Backup wiederherstellen**: mit E-Mail und Code anmelden, Wiederherstellungsschlüssel eingeben. Der "
    "Tresor aus der Cloud ersetzt dann den leeren Tresor auf dem Handy.",
], [
    "**Configura la cassaforte**: inserire il nome (resta solo sul telefono e diventa la persona «Io»), "
    "impostare e confermare un PIN a 6 cifre, attivare facoltativamente l'impronta o Face ID.",
    "**Ripristina backup**: accedere con e-mail e codice, inserire la chiave di recupero. La cassaforte "
    "dal cloud sostituisce allora quella vuota sul telefono.",
]))
p(T("Zu einfache PINs werden abgelehnt: sechs gleiche Ziffern sowie auf- oder absteigende Folgen wie 123456 "
    "oder 654321.",
    "I PIN troppo semplici vengono rifiutati: sei cifre uguali e sequenze crescenti o decrescenti come 123456 "
    "o 654321."))

h2(T("2.2 Startseite", "2.2 Home"))
bullets(*T([
    "Oben steht **„Läuft bald ab“**: bis zu drei Dokumente der ganzen Familie, die abgelaufen sind oder in den "
    "nächsten 180 Tagen ablaufen, das dringendste zuerst.",
    "Die Dringlichkeit ist farblich markiert: **abgelaufen**, **bald** (höchstens 30 Tage, gelb) und **später** (neutral).",
    "Darunter stehen die **Kategorien** mit der Anzahl der Dokumente. Die Zahlen lassen sich nach Person filtern.",
    "Über den **Plus-Button** rechts unten werden neue Dokumente und Kategorien hinzugefügt.",
], [
    "In alto c'è **«In scadenza»**: fino a tre documenti di tutta la famiglia già scaduti o in scadenza nei "
    "prossimi 180 giorni, il più urgente per primo.",
    "L'urgenza è segnalata a colori: **scaduto**, **a breve** (al massimo 30 giorni, giallo) e **più avanti** (neutro).",
    "Sotto ci sono le **categorie** con il numero di documenti. I numeri si possono filtrare per persona.",
    "Con il **pulsante +** in basso a destra si aggiungono nuovi documenti e categorie.",
]))

h2(T("2.3 Dokument hinzufügen", "2.3 Aggiungere un documento"))
p(T("Der Plus-Button öffnet die Auswahl **Dokument scannen**, **Datei hochladen** oder **Neue Kategorie**.",
    "Il pulsante + apre la scelta tra **Scansiona documento**, **Carica file** e **Nuova categoria**."))

h3(T("1. Karte oder Dokument wählen (neu in Version 1.2.0)", "1. Scegliere tessera o documento (novità della versione 1.2.0)"))
p(T("Nach „Dokument scannen“ oder „Datei hochladen“ fragt die App **„Karte oder Dokument?“**. Die Wahl "
    "bestimmt, wie viele Seiten übernommen werden und wie das Dokument später angezeigt wird. Sie lässt sich "
    "beim Prüfen und unter „Bearbeiten“ noch ändern.",
    "Dopo «Scansiona documento» o «Carica file» l'app chiede **«Tessera o documento?»**. La scelta "
    "determina quante pagine vengono acquisite e come il documento verrà mostrato. Si può ancora cambiare "
    "durante il controllo e in «Modifica»."))
table(T(["Format", "Beispiele", "Seiten", "Anzeige"], ["Formato", "Esempi", "Pagine", "Visualizzazione"]), [
    [T("Karte", "Tessera"), T("Ausweis, Führerschein, Gesundheitskarte, Codice fiscale",
                              "Carta d'identità, patente, tessera sanitaria, codice fiscale"),
     T("höchstens 2 (Vorder- und Rückseite)", "al massimo 2 (fronte e retro)"),
     T("Kartenformat, Umschalter Vorder-/Rückseite", "formato tessera, selettore fronte/retro")],
    [T("Dokument", "Documento"), T("Vertrag, Versicherung, Brief, Rechnung", "contratto, polizza, lettera, fattura"),
     T("höchstens 30", "al massimo 30"), T("A4-Hochformat, alle Seiten zum Blättern", "A4 verticale, tutte le pagine da sfogliare")],
], [0.14, 0.34, 0.24, 0.28])

h3(T("2. Scannen", "2. Scansione"))
p(T("Der Scanner öffnet sich für bis zu zwei Seiten (Karte) bzw. bis zu 30 Seiten (Dokument). Auf Android nutzt "
    "die App den Dokumentscanner von Google ML Kit, auf dem Handy selbst und mit Import aus der Galerie. Auf dem "
    "iPhone nutzt sie den Scanner von Apple (VisionKit). Kamera, Zuschnitt und Entzerrung übernimmt jeweils das System.",
    "Lo scanner si apre per un massimo di due pagine (tessera) o di 30 pagine (documento). Su Android l'app usa "
    "lo scanner di documenti di Google ML Kit, direttamente sul telefono e con importazione dalla galleria. Su "
    "iPhone usa lo scanner di Apple (VisionKit). Fotocamera, ritaglio e raddrizzamento sono gestiti dal sistema."))

h3(T("Alternative: Datei hochladen", "Alternativa: caricare un file"))
p(T("Statt zu scannen kann man im Hinzufügen-Menü **„Datei hochladen“** wählen und Dateien aus dem "
    "Speicher des Geräts übernehmen, zum Beispiel aus Downloads, Google Drive, iCloud Drive oder einem "
    "E-Mail-Anhang, den man vorher gespeichert hat. Die Auswahl öffnet den Dateidialog des Systems. Dafür "
    "braucht die App keine Berechtigung. Auch hier gilt die Seitenzahl des gewählten Formats.",
    "Invece di scansionare si può scegliere **«Carica file»** nel menu Aggiungi e importare file dalla memoria "
    "del dispositivo, per esempio da Download, Google Drive, iCloud Drive o da un allegato e-mail salvato in "
    "precedenza. La scelta apre la finestra dei file del sistema. Per questo l'app non ha bisogno di alcuna "
    "autorizzazione. Anche qui vale il numero di pagine del formato scelto."))
table(T(["Format", "Was passiert"], ["Formato", "Cosa succede"]), [
    ["PDF", T("Die Seiten werden mit dem PDF-Renderer des Systems in Bilder umgewandelt (200 dpi, A4 ergibt "
              "etwa 1650 × 2340 Pixel): bei einer Karte die ersten 2, bei einem Dokument die ersten 30. Hat "
              "das PDF mehr Seiten, weist die App darauf hin.",
              "Le pagine vengono convertite in immagini con il visualizzatore PDF del sistema (200 dpi, un A4 "
              "diventa circa 1650 × 2340 pixel): per una tessera le prime 2, per un documento le prime 30. Se "
              "il PDF ha più pagine, l'app lo segnala.")],
    ["JPG, PNG, WebP", T("Das Bild wird übernommen und auf höchstens 3000 Pixel an der längeren Seite verkleinert.",
                         "L'immagine viene importata e ridotta al massimo a 3000 pixel sul lato più lungo.")],
    ["HEIC / HEIF", T("Fotos vom iPhone werden ebenso übernommen.", "Anche le foto dell'iPhone vengono importate.")],
    [T("Mehrere Dateien", "Più file"), T("Man kann mehrere Dateien wählen, zum Beispiel jede Seite eines Vertrags als eigenes "
                                         "Bild. Übernommen werden insgesamt höchstens so viele Seiten, wie das Format erlaubt.",
                                         "Si possono scegliere più file, per esempio ogni pagina di un contratto come immagine "
                                         "separata. In totale vengono importate al massimo tante pagine quante ne consente il formato.")],
], [0.2, 0.8])
p(T("Jede Seite wird zu einem JPEG, genau wie beim Scan. Durchsichtige Stellen werden dabei weiß. Danach "
    "läuft die gleiche Texterkennung, und es folgt derselbe Prüfen-Bildschirm. Die Originaldateien bleiben "
    "unverändert. Kopien, die der Auswahldialog im Cache angelegt hat, löscht die App sofort wieder. Die "
    "umgewandelten Seiten werden nach dem Speichern oder Abbrechen gelöscht. Geschützte oder "
    "beschädigte Dateien lehnt die App mit einem Hinweis ab. Auch für hochgeladene Dateien gilt die Grenze "
    "von 5 Dokumenten in der kostenlosen Version.",
    "Ogni pagina diventa un JPEG, esattamente come nella scansione. Le parti trasparenti diventano bianche. Poi "
    "viene eseguito lo stesso riconoscimento del testo e segue la stessa schermata di controllo. I file "
    "originali restano invariati. Le copie create nella cache dalla finestra di scelta vengono eliminate "
    "subito dall'app. Le pagine convertite vengono eliminate dopo il salvataggio o l'annullamento. I file "
    "protetti o danneggiati vengono rifiutati con un avviso. Anche per i file caricati vale il limite di "
    "5 documenti della versione gratuita."))

h3(T("3. Ablaufdatum erkennen", "3. Riconoscimento della scadenza"))
p(T("Danach liest die Texterkennung (ML Kit, auf dem Gerät) den Text aller Seiten. Das gilt auch für "
    "hochgeladene Dateien. Die App sucht das Ablaufdatum in drei Stufen, die verlässlichste zuerst:",
    "Poi il riconoscimento del testo (ML Kit, sul dispositivo) legge il testo di tutte le pagine, anche dei "
    "file caricati. L'app cerca la data di scadenza in tre fasi, la più affidabile per prima:"))
table(T(["Stufe", "Quelle", "Beschreibung"], ["Fase", "Fonte", "Descrizione"]), [
    ["1", "MRZ", T("Maschinenlesbare Zone nach ICAO 9303 (TD1). Das Datum zählt nur, wenn die Prüfziffer stimmt.",
                   "Zona a lettura ottica secondo ICAO 9303 (TD1). La data vale solo se la cifra di controllo è corretta.")],
    ["2", T("Stichwort", "Parola chiave"),
     T("Datum neben „Scadenza“, „Scad.“, „Expiry“, „Valid until“, „Gültig bis“ oder „Ablaufdatum“, "
       "auch bis zu drei Zeilen darunter. Typische Lesefehler (O statt 0, I/l statt 1) werden toleriert.",
       "Data accanto a «Scadenza», «Scad.», «Expiry», «Valid until», «Gültig bis» o «Ablaufdatum», "
       "anche fino a tre righe sotto. Gli errori di lettura tipici (O invece di 0, I/l invece di 1) sono tollerati.")],
    ["3", T("Spätestes Datum", "Data più recente"), T("Notlösung: das späteste plausible Datum im Text.",
                                                      "Soluzione di riserva: la data plausibile più lontana nel testo.")],
], [0.08, 0.2, 0.72])

h3(T("4. Prüfen und speichern", "4. Controllare e salvare"))
p(T("Auf dem Prüfen-Bildschirm sieht man alle Seiten als Vorschau, Karten im Kartenformat und Dokumente im "
    "A4-Format, waagrecht scrollbar. Man ergänzt die Angaben: Anzeige (Karte oder Dokument), Dokumenttyp, "
    "eigener Name, Symbol, Kategorie, Person, Ablaufdatum und Erinnerungen. Erst beim Speichern werden die "
    "Bilder verschlüsselt im Tresor abgelegt. Die unverschlüsselten Scan-Dateien löscht die App nach dem "
    "Speichern oder Abbrechen.",
    "Nella schermata di controllo si vedono tutte le pagine in anteprima, le tessere in formato tessera e i "
    "documenti in formato A4, scorrevoli in orizzontale. Si completano i dati: visualizzazione (tessera o "
    "documento), tipo di documento, nome proprio, simbolo, categoria, persona, scadenza e promemoria. Solo al "
    "salvataggio le immagini vengono archiviate cifrate nella cassaforte. I file di scansione non cifrati "
    "vengono eliminati dopo il salvataggio o l'annullamento."))
p(T("Als Dokumenttyp ist bei einer Karte „Carta d'identità“ vorausgewählt, bei einem Dokument „Sonstiges“.",
    "Come tipo di documento è preselezionato «Carta d'identità» per una tessera e «Altro» per un documento."))
table(T(["Dokumenttyp", "Standard-Kategorie", "Exportgröße (als Karte)"],
        ["Tipo di documento", "Categoria predefinita", "Dimensione di esportazione (come tessera)"]), T([
    ["Carta d'identità", "Ausweise", "Scheckkarte, 85,6 mm"],
    ["Reisepass", "Ausweise", "Passformat, 125 mm"],
    ["Führerschein", "Ausweise", "Scheckkarte, 85,6 mm"],
    ["Codice fiscale", "Ausweise", "Scheckkarte, 85,6 mm"],
    ["Tessera sanitaria", "Gesundheit", "Scheckkarte, 85,6 mm"],
    ["Fahrzeugschein", "Fahrzeug", "auf A4 eingepasst"],
    ["Versicherungspolizze", "Verträge", "auf A4 eingepasst"],
    ["Sonstiges", "Verträge", "auf A4 eingepasst"],
], [
    ["Carta d'identità", "Documenti", "formato carta di credito, 85,6 mm"],
    ["Passaporto", "Documenti", "formato passaporto, 125 mm"],
    ["Patente", "Documenti", "formato carta di credito, 85,6 mm"],
    ["Codice fiscale", "Documenti", "formato carta di credito, 85,6 mm"],
    ["Tessera sanitaria", "Salute", "formato carta di credito, 85,6 mm"],
    ["Carta di circolazione", "Veicolo", "adattata ad A4"],
    ["Polizza assicurativa", "Contratti", "adattata ad A4"],
    ["Altro", "Contratti", "adattata ad A4"],
]), [0.36, 0.32, 0.32])
p(T("Ist ein Dokument als **Dokument** (A4) gespeichert, kommt beim PDF-Export jede Seite auf ein eigenes A4-Blatt, "
    "unabhängig vom Typ.",
    "Se un documento è salvato come **documento** (A4), nell'esportazione PDF ogni pagina va su un foglio A4 "
    "separato, indipendentemente dal tipo."))

h2(T("2.4 Dokument ansehen, bearbeiten und exportieren", "2.4 Visualizzare, modificare ed esportare un documento"))
p(T("Die Dokumentseite zeigt die Seiten und alle Angaben. Von dort aus lässt sich das Dokument bearbeiten, "
    "löschen oder exportieren.",
    "La pagina del documento mostra le pagine e tutti i dati. Da lì il documento si può modificare, "
    "eliminare o esportare."))
bullets(*T([
    "**Karte**: das Bild im Kartenformat; bei zwei Seiten schalten „Vorderseite“ und „Rückseite“ um, Wischen geht auch.",
    "**Dokument** (neu in 1.2.0): jede Seite vollständig im A4-Hochformat. Man wischt von Seite zu Seite oder "
    "nutzt die Pfeile; darunter steht „Seite 2 von 5“.",
    "**Vollbild** (neu in 1.2.0): Antippen öffnet die Seite auf schwarzem Grund. Mit zwei Fingern lässt sich "
    "bis zum Fünffachen zoomen; beim Schließen bleibt die zuletzt gezeigte Seite gewählt.",
    "**Bearbeiten**: alle Angaben einschließlich der Anzeige als Karte oder Dokument. So lassen sich auch "
    "ältere Verträge auf die A4-Ansicht umstellen. Die gespeicherten Seiten bleiben dabei unverändert.",
], [
    "**Tessera**: l'immagine in formato tessera; con due pagine si passa tra «Fronte» e «Retro», anche scorrendo.",
    "**Documento** (novità della 1.2.0): ogni pagina intera in A4 verticale. Si scorre da una pagina all'altra o "
    "si usano le frecce; sotto c'è scritto «Pagina 2 di 5».",
    "**Schermo intero** (novità della 1.2.0): toccando, la pagina si apre su sfondo nero. Con due dita si può "
    "ingrandire fino a cinque volte; alla chiusura resta selezionata l'ultima pagina mostrata.",
    "**Modifica**: tutti i dati, compresa la visualizzazione come tessera o documento. Così si possono "
    "passare alla vista A4 anche contratti salvati in precedenza. Le pagine salvate restano invariate.",
]))
p(T("Exportieren:", "Esportazione:"))
bullets(*T([
    "**PDF einer Karte**: eine A4-Seite mit Vorder- und Rückseite untereinander. Ausweise erscheinen in "
    "Originalgröße, damit ein Ausdruck als echte Kopie taugt.",
    "**PDF eines Dokuments**: jede Seite auf einem eigenen A4-Blatt, eingepasst mit 10 mm Rand.",
    "Das PDF enthält nur die Bilder, keinen Titel und keine Metadaten.",
    "**Bilder**: jede Seite als eigene JPG-Datei, benannt nach „Vorderseite“/„Rückseite“ bzw. „Seite 1“, „Seite 2“ …",
    "**Teilen** über das Teilen-Menü des Systems oder **Speichern** über den „Speichern unter“-Dialog.",
], [
    "**PDF di una tessera**: una pagina A4 con fronte e retro uno sotto l'altro. I documenti d'identità "
    "appaiono in dimensioni reali, così la stampa vale come vera copia.",
    "**PDF di un documento**: ogni pagina su un foglio A4 separato, adattata con un margine di 10 mm.",
    "Il PDF contiene solo le immagini, nessun titolo e nessun metadato.",
    "**Immagini**: ogni pagina come file JPG separato, chiamato «Fronte»/«Retro» o «Pagina 1», «Pagina 2» …",
    "**Condividi** tramite il menu di condivisione del sistema o **Salva** tramite la finestra «Salva con nome».",
]))
p(T("Vor dem Export warnt die App: „Exportierte Dateien sind nicht verschlüsselt. Teile und speichere Ausweise "
    "nur dort, wo du Personen und Apps vertraust.“ Kopien zum Teilen liegen im privaten Cache der App. Sie "
    "werden beim nächsten Teilen und bei jedem App-Start gelöscht und nicht sofort, weil manche Apps wie "
    "Gmail den Anhang erst beim Senden lesen.",
    "Prima dell'esportazione l'app avvisa: «I file esportati non sono cifrati. Condividi e salva i documenti "
    "d'identità solo dove ti fidi di persone e app.» Le copie da condividere si trovano nella cache privata "
    "dell'app. Vengono eliminate alla condivisione successiva e a ogni avvio dell'app, non subito, perché "
    "alcune app come Gmail leggono l'allegato solo al momento dell'invio."))

h2(T("2.5 Kategorien", "2.5 Categorie"))
p(T("Es gibt vier Standard-Kategorien: Ausweise, Fahrzeug, Gesundheit und Verträge. Eigene Kategorien haben "
    "einen Namen (bis 40 Zeichen) und eines von 19 Symbolen, zum Beispiel Haus, Schule, Arbeit, Bank, Reisen, "
    "Haustier oder Schlüssel. Wird eine eigene Kategorie gelöscht, bleiben ihre Dokumente erhalten und kommen "
    "zurück in ihre Standard-Kategorie.",
    "Ci sono quattro categorie predefinite: Documenti, Veicolo, Salute e Contratti. Le categorie proprie hanno "
    "un nome (fino a 40 caratteri) e uno di 19 simboli, per esempio Casa, Scuola, Lavoro, Banca, Viaggi, "
    "Animali o Chiavi. Se una categoria propria viene eliminata, i suoi documenti restano e tornano nella "
    "loro categoria predefinita."))

h2(T("2.6 Personen (Familie)", "2.6 Persone (famiglia)"))
p(T("Jedes Dokument gehört einer Person. Personen haben einen Namen (bis 100 Zeichen) und eine Rolle: Ich, "
    "Partner/in, Kind oder Andere Person. Wird eine Person gelöscht, werden auch ihre Dokumente gelöscht. "
    "In der kostenlosen Version gibt es nur „Ich“, weitere Personen gibt es mit Plus.",
    "Ogni documento appartiene a una persona. Le persone hanno un nome (fino a 100 caratteri) e un ruolo: Io, "
    "Partner, Figlio/a o Altra persona. Se una persona viene eliminata, vengono eliminati anche i suoi "
    "documenti. Nella versione gratuita c'è solo «Io», altre persone sono disponibili con Plus."))

h2(T("2.7 Suche", "2.7 Ricerca"))
p(T("Die Suche findet Dokumente, in deren Texten jedes eingegebene Wort vorkommt. Durchsucht werden zum "
    "Beispiel Dokumenttyp, eigener Name, Person, Inhaber und Kategorie. Groß- und Kleinschreibung, Akzente "
    "und Satzzeichen spielen keine Rolle („identita“ findet „Carta d'identità“). Die Treffer sind nach "
    "Ablaufdatum sortiert, Dokumente ohne Datum stehen am Ende.",
    "La ricerca trova i documenti nei cui testi compare ogni parola inserita. Vengono cercati per esempio "
    "tipo di documento, nome proprio, persona, titolare e categoria. Maiuscole, accenti e punteggiatura non "
    "contano («identita» trova «Carta d'identità»). I risultati sono ordinati per scadenza, i documenti senza "
    "data sono in fondo."))

h2(T("2.8 Erinnerungen", "2.8 Promemoria"))
bullets(*T([
    "Pro Dokument wählbar: 90, 30 und 7 Tage vor Ablauf. Voreingestellt sind 90 und 30 Tage.",
    "Die Benachrichtigung kommt um 9:00 Uhr Ortszeit.",
    "Die Texte sind bewusst neutral, ohne Dokumentname und ohne Person, weil das System geplante "
    "Benachrichtigungen unverschlüsselt speichert.",
    "Ein Tippen auf die Benachrichtigung öffnet das passende Dokument.",
    "Es werden höchstens 100 Erinnerungen gleichzeitig geplant, die nächsten zuerst.",
    "Die Zustellung ist nicht minutengenau. Deshalb braucht die App keine Berechtigung für exakte Wecker.",
    "Die Erlaubnis für Benachrichtigungen fragt die App erst, wenn sie gebraucht wird, nicht beim Start.",
], [
    "Selezionabili per ogni documento: 90, 30 e 7 giorni prima della scadenza. Preimpostati 90 e 30 giorni.",
    "La notifica arriva alle 9:00 ora locale.",
    "I testi sono volutamente neutri, senza nome del documento e senza persona, perché il sistema salva le "
    "notifiche programmate senza cifratura.",
    "Toccando la notifica si apre il documento corrispondente.",
    "Vengono programmati al massimo 100 promemoria contemporaneamente, i più vicini per primi.",
    "La consegna non è precisa al minuto. Per questo l'app non ha bisogno dell'autorizzazione per sveglie esatte.",
    "L'app chiede il permesso per le notifiche solo quando serve, non all'avvio.",
]))

h2(T("2.9 App-Sperre", "2.9 Blocco dell'app"))
h3(T("PIN und Fehlversuche", "PIN e tentativi errati"))
p(T("Der Tresor ist mit einer 6-stelligen PIN gesperrt. Nach fünf falschen Versuchen muss man warten: zuerst "
    "30 Sekunden, dann jeweils doppelt so lange, höchstens eine Stunde. Die Wartezeit ist gespeichert und "
    "lässt sich nicht durch einen Neustart der App umgehen.",
    "La cassaforte è bloccata con un PIN a 6 cifre. Dopo cinque tentativi errati bisogna attendere: prima "
    "30 secondi, poi ogni volta il doppio, al massimo un'ora. L'attesa viene salvata e non si può aggirare "
    "riavviando l'app."))
table(T(["Fehlversuch", "1 bis 4", "5", "6", "7", "8", "9", "10", "11", "ab 12"],
        ["Tentativo", "da 1 a 4", "5", "6", "7", "8", "9", "10", "11", "da 12"]),
      [[T("Wartezeit", "Attesa"), T("keine", "nessuna"), "30 s", "1 min", "2 min", "4 min", "8 min", "16 min", "32 min", "60 min"]],
      [0.14, 0.1, 0.09, 0.09, 0.09, 0.09, 0.09, 0.1, 0.1, 0.11])
h3(T("Fingerabdruck, Face ID, Touch ID", "Impronta digitale, Face ID, Touch ID"))
p(T("Biometrie lässt sich beim Einrichten oder in den Einstellungen einschalten. Beim Einschalten muss der "
    "Finger einmal erkannt werden. Die Geräte-PIN gilt bewusst nicht als Ersatz, sonst bräuchte man die App-PIN nie.",
    "La biometria si può attivare durante la configurazione o nelle impostazioni. All'attivazione il dito deve "
    "essere riconosciuto una volta. Il PIN del telefono volutamente non vale come alternativa, altrimenti il "
    "PIN dell'app non servirebbe mai."))
p(T("Wird am Handy ein neuer Finger oder ein neues Gesicht eingerichtet, schaltet Tresorio die Biometrie "
    "automatisch aus und verlangt die PIN. Der Nutzer sieht dazu einen Hinweis.",
    "Se sul telefono viene aggiunto un nuovo dito o un nuovo volto, Tresorio disattiva automaticamente la "
    "biometria e chiede il PIN. L'utente vede un avviso."))
h3(T("Automatisch sperren", "Blocco automatico"))
p(T("Die App sperrt, wenn sie länger als die gewählte Zeit im Hintergrund war: 30 Sekunden, 1 Minute "
    "(Standard), 5 oder 15 Minuten. Während der Sperre bleibt die App im Hintergrund erhalten, offene Seiten "
    "gehen also nicht verloren.",
    "L'app si blocca se è rimasta in background più a lungo del tempo scelto: 30 secondi, 1 minuto "
    "(predefinito), 5 o 15 minuti. Durante il blocco l'app resta in background, quindi le pagine aperte "
    "non vanno perse."))
h3(T("PIN vergessen", "PIN dimenticato"))
bullets(*T([
    "**Mit eingeschalteter Biometrie**: Fingerabdruck bestätigen und eine neue PIN festlegen.",
    "**Ohne Biometrie**: Der Tresor lässt sich nur zurücksetzen. Dabei werden alle Dokumente, Bilder, "
    "Schlüssel, die PIN und alle Erinnerungen gelöscht. Nur die gewählte Sprache bleibt. Danach kann man "
    "ein Backup wiederherstellen.",
], [
    "**Con la biometria attiva**: confermare con l'impronta e impostare un nuovo PIN.",
    "**Senza biometria**: la cassaforte si può solo reimpostare. Vengono eliminati tutti i documenti, le "
    "immagini, le chiavi, il PIN e tutti i promemoria. Resta solo la lingua scelta. Dopo si può "
    "ripristinare un backup.",
]))

h2(T("2.10 Einstellungen", "2.10 Impostazioni"))
table(T(["Bereich", "Inhalt"], ["Sezione", "Contenuto"]), T([
    ["Plan", "Aktueller Plan (Kostenlos oder Plus), Anzahl Dokumente, Upgrade auf Plus"],
    ["Allgemein", "Personen verwalten, Sprache (Deutsch, Italienisch), Darstellung (Hell, Dunkel, System)"],
    ["Sicherheit", "Fingerabdruck bzw. Face ID, Automatisch sperren"],
    ["Backup", "Cloud-Backup (Plus, Server in der EU), Wiederherstellungsschlüssel"],
    ["Hilfe", "Support-ID zum Kopieren, für Anfragen an den Support"],
], [
    ["Piano", "Piano attuale (Gratuito o Plus), numero di documenti, passaggio a Plus"],
    ["Generale", "Gestisci persone, lingua (italiano, tedesco), aspetto (chiaro, scuro, come il telefono)"],
    ["Sicurezza", "Impronta digitale o Face ID, blocco automatico"],
    ["Backup", "Backup cloud (Plus, server nell'UE), chiave di recupero"],
    ["Aiuto", "ID di supporto da copiare, per richieste all'assistenza"],
]), [0.2, 0.8])

h2("2.11 Tresorio Plus")
table(T(["", "Kostenlos", "Plus"], ["", "Gratuito", "Plus"]), T([
    ["Dokumente", "bis zu 5", "unbegrenzt"],
    ["Personen", "nur „Ich“", "ganze Familie"],
    ["Cloud-Backup", "nein", "ja, verschlüsselt, Server in der EU"],
    ["Scannen, Karte/Dokument, Erinnerungen, Export, Sperre", "ja", "ja"],
], [
    ["Documenti", "fino a 5", "illimitati"],
    ["Persone", "solo «Io»", "tutta la famiglia"],
    ["Backup cloud", "no", "sì, cifrato, server nell'UE"],
    ["Scansione, tessera/documento, promemoria, esportazione, blocco", "sì", "sì"],
]), [0.44, 0.24, 0.32])
p(T("Plus gibt es als Monats- und Jahresabo über Google Play bzw. den App Store. Die Preise kommen fertig "
    "formatiert aus dem Store. Über **Käufe wiederherstellen** holt man ein Abo auf ein neues Handy. Gekündigt "
    "wird im Store-Konto. Stößt man an eine Grenze, erklärt ein Hinweisfenster den Grund und verweist auf Plus.",
    "Plus è disponibile come abbonamento mensile o annuale tramite Google Play o l'App Store. I prezzi sono "
    "quelli indicati dallo store. Con **Ripristina acquisti** si trasferisce l'abbonamento su un nuovo telefono. "
    "La disdetta avviene nell'account dello store. Se si raggiunge un limite, una finestra spiega il motivo e "
    "rimanda a Plus."))

h2(T("2.12 Cloud-Backup und Wiederherstellung", "2.12 Backup cloud e ripristino"))
h3(T("Einrichten", "Configurazione"))
bullets(*T([
    "**Anmelden** mit E-Mail und Einmal-Code. Ein Passwort gibt es nicht, das Konto entsteht beim ersten Code.",
    "**Wiederherstellungsschlüssel** erzeugen und aufschreiben: 24 Zeichen in Vierergruppen, z. B. "
    "`K7QM-X2PA-…`. Wird ein neuer Schlüssel erzeugt, gilt der alte für neue Backups nicht mehr.",
], [
    "**Accesso** con e-mail e codice monouso. Non c'è una password, l'account nasce con il primo codice.",
    "Creare e trascrivere la **chiave di recupero**: 24 caratteri in gruppi di quattro, ad es. "
    "`K7QM-X2PA-…`. Se si crea una nuova chiave, quella vecchia non vale più per i nuovi backup.",
]))
h3(T("Sichern", "Backup"))
bullets(*T([
    "**Automatisch**, wenn man die App verlässt und sich seit dem letzten Backup etwas geändert hat "
    "(abschaltbar). Fehler bleiben still, beim nächsten Mal versucht es die App erneut.",
    "**Von Hand** über „Jetzt sichern“.",
    "Hochgeladen werden nur Bilder, die noch fehlen. Bricht etwas ab, bleibt das Backup trotzdem in sich "
    "stimmig. Mehrseitige Dokumente sind darin vollständig enthalten, weil jede Seite eine eigene "
    "verschlüsselte Datei ist.",
], [
    "**Automatico**, quando si esce dall'app e dall'ultimo backup è cambiato qualcosa (disattivabile). "
    "Gli errori restano silenziosi, la volta successiva l'app riprova.",
    "**Manuale** con «Esegui backup ora».",
    "Vengono caricate solo le immagini che mancano ancora. Se qualcosa si interrompe, il backup resta "
    "comunque coerente. I documenti di più pagine sono inclusi per intero, perché ogni pagina è un file "
    "cifrato separato.",
]))
h3(T("Wiederherstellen", "Ripristino"))
p(T("Beim ersten Start über „Backup wiederherstellen“. Die App lädt alles zuerst in einen Nebenordner und "
    "ersetzt den Tresor erst, wenn der Schlüssel stimmt und alles da ist. Ein falscher Schlüssel oder ein Abbruch "
    "lässt den bisherigen Tresor unberührt. Backups aus älteren Versionen werden beim Öffnen automatisch "
    "angepasst.",
    "Al primo avvio con «Ripristina backup». L'app scarica tutto prima in una cartella separata e sostituisce "
    "la cassaforte solo quando la chiave è corretta e tutto è presente. Una chiave errata o un'interruzione "
    "lasciano intatta la cassaforte esistente. I backup di versioni precedenti vengono adattati "
    "automaticamente all'apertura."))
h3(T("Abmelden und Konto löschen", "Uscire ed eliminare l'account"))
p(T("Beim Abmelden bleiben die Dokumente auf dem Handy. „Backup und Konto löschen“ entfernt erst alle "
    "Dateien am Server und dann das Konto. Das Abo wird dabei nicht gekündigt, darauf weist die App hin.",
    "Uscendo, i documenti restano sul telefono. «Elimina backup e account» rimuove prima tutti i file dal "
    "server e poi l'account. L'abbonamento non viene disdetto, e l'app lo segnala."))
note(T("Wichtig", "Importante"),
     T("Ohne Wiederherstellungsschlüssel lässt sich ein Backup nicht öffnen, auch nicht vom Betreiber. "
       "Es gibt bewusst keine Hintertür.",
       "Senza chiave di recupero un backup non si può aprire, nemmeno da parte del gestore. "
       "Volutamente non esiste alcuna porta di servizio."))

h1(T("3 Sicherheit und Datenschutz", "3 Sicurezza e privacy"))
h2(T("3.1 Schlüssel", "3.1 Chiavi"))
p(T("Beim Anlegen des Tresors erzeugt die App zwei zufällige Schlüssel mit je 256 Bit: einen für die Datenbank "
    "und einen für die Dateien. Sie liegen im geschützten Speicher des Systems (Android-Keystore bzw. "
    "iOS-Keychain). Zwei Schutzregeln sind eingebaut:",
    "Alla creazione della cassaforte l'app genera due chiavi casuali da 256 bit ciascuna: una per il database "
    "e una per i file. Si trovano nella memoria protetta del sistema (Keystore di Android o Portachiavi di "
    "iOS). Sono previste due regole di protezione:"))
bullets(*T([
    "Neue Schlüssel entstehen **nur**, wenn noch keine Tresor-Daten existieren. Fehlen Schlüssel bei "
    "vorhandenen Daten, meldet die App einen Fehler, statt die Dokumente unlesbar zu machen.",
    "Bei einem Fehler des geschützten Speichers löscht die App die Schlüssel nicht stillschweigend.",
], [
    "Nuove chiavi vengono create **solo** se non esistono ancora dati nella cassaforte. Se mancano le chiavi "
    "ma ci sono dati, l'app segnala un errore invece di rendere illeggibili i documenti.",
    "In caso di errore della memoria protetta l'app non cancella le chiavi in silenzio.",
]))

h2(T("3.2 Verschlüsselung", "3.2 Crittografia"))
table(T(["Was", "Verfahren", "Details"], ["Cosa", "Metodo", "Dettagli"]), T([
    ["Datenbank", "SQLCipher (AES-256, HMAC-SHA512)", "öffnet sich nicht, wenn der Schlüssel falsch ist"],
    ["Bilder (jede Seite)", "AES-256-GCM",
     "Jede Datei ist an ihre ID gebunden, so lassen sich Dateien nicht unbemerkt vertauschen."],
    ["PIN", "PBKDF2-HMAC-SHA256",
     "120.000 Runden, 16 Byte Salz, Vergleich in konstanter Zeit. Gespeichert wird nur der Hash."],
    ["Backup-Schlüssel", "AES-256-GCM, Schlüssel per HKDF-SHA256",
     "Schlüssel-Hülle mit beiden Tresor-Schlüsseln, geöffnet nur mit dem Wiederherstellungsschlüssel"],
], [
    ["Database", "SQLCipher (AES-256, HMAC-SHA512)", "non si apre se la chiave è errata"],
    ["Immagini (ogni pagina)", "AES-256-GCM",
     "Ogni file è legato al proprio ID, così i file non si possono scambiare senza che ce ne si accorga."],
    ["PIN", "PBKDF2-HMAC-SHA256",
     "120.000 iterazioni, salt da 16 byte, confronto a tempo costante. Viene salvato solo l'hash."],
    ["Chiavi del backup", "AES-256-GCM, chiave tramite HKDF-SHA256",
     "Involucro con entrambe le chiavi della cassaforte, apribile solo con la chiave di recupero"],
]), [0.2, 0.28, 0.52])

h2(T("3.3 Wiederherstellungsschlüssel", "3.3 Chiave di recupero"))
p(T("24 Zeichen aus einem Alphabet ohne verwechselbare Zeichen (ohne I, L, O, U), also 120 Bit Zufall. Bei der "
    "Eingabe sind Groß- und Kleinschreibung, Leerzeichen und Bindestriche egal, O wird als 0 und I/L als 1 "
    "gelesen. Der Schlüssel selbst wird nie gespeichert, nur die damit verschlossene Hülle.",
    "24 caratteri da un alfabeto senza caratteri confondibili (senza I, L, O, U), cioè 120 bit casuali. "
    "Nell'inserimento maiuscole, spazi e trattini non contano, O viene letta come 0 e I/L come 1. La chiave "
    "stessa non viene mai salvata, solo l'involucro chiuso con essa."))

h2(T("3.4 Schutz der Oberfläche", "3.4 Protezione dello schermo"))
bullets(*T([
    "**Android**: Screenshots und Bildschirmaufnahmen sind gesperrt. Ab Android 13 zeigt der App-Umschalter "
    "keine Vorschau.",
    "**iPhone**: Beim Wechsel in den Hintergrund legt die App eine Abdeckung über den Inhalt.",
    "Das Android-Systembackup ist ausgeschaltet, damit keine Tresor-Dateien in fremde Backups gelangen.",
    "Fehler werden nicht protokolliert, weil Fehlermeldungen Dateinamen oder Dokumentinhalte enthalten könnten.",
    "Entschlüsselte Seiten liegen nur im Arbeitsspeicher, auch in der Vollansicht, und verschwinden mit dem Bildschirm.",
], [
    "**Android**: screenshot e registrazioni dello schermo sono bloccati. Da Android 13 il selettore delle app "
    "non mostra l'anteprima.",
    "**iPhone**: passando in background l'app copre il contenuto.",
    "Il backup di sistema di Android è disattivato, così nessun file della cassaforte finisce in backup altrui.",
    "Gli errori non vengono registrati, perché i messaggi d'errore potrebbero contenere nomi di file o contenuti dei documenti.",
    "Le pagine decifrate restano solo in memoria, anche a schermo intero, e spariscono con la schermata.",
]))

h2(T("3.5 Welche Daten das Handy verlassen", "3.5 Quali dati lasciano il telefono"))
table(T(["Dienst", "Wann", "Welche Daten"], ["Servizio", "Quando", "Quali dati"]), T([
    ["Supabase (Frankfurt)", "nur bei Nutzung des Cloud-Backups",
     "E-Mail zur Anmeldung; verschlüsselte Datenbank, verschlüsselte Bilder, verschlüsselte Schlüssel-Hülle"],
    ["RevenueCat", "bei Abos", "Kaufdaten und eine zufällige Kunden-ID; keine Namen, keine Dokumente"],
    ["Google ML Kit / Apple VisionKit", "beim Scannen und Hochladen", "nichts, Erkennung läuft auf dem Gerät"],
    ["System-Benachrichtigungen", "bei Erinnerungen", "neutraler Text und Dokument-ID, lokal auf dem Handy"],
], [
    ["Supabase (Francoforte)", "solo se si usa il backup cloud",
     "e-mail per l'accesso; database cifrato, immagini cifrate, involucro delle chiavi cifrato"],
    ["RevenueCat", "per gli abbonamenti", "dati di acquisto e un ID cliente casuale; nessun nome, nessun documento"],
    ["Google ML Kit / Apple VisionKit", "durante scansione e caricamento", "niente, il riconoscimento avviene sul dispositivo"],
    ["Notifiche di sistema", "per i promemoria", "testo neutro e ID del documento, in locale sul telefono"],
]), [0.3, 0.26, 0.44])
p(T("Die Verbindung zum Backup-Server startet die App erst beim ersten Gebrauch. Wer kein Backup nutzt, spricht "
    "nie mit dem Server.",
    "L'app si collega al server di backup solo al primo utilizzo. Chi non usa il backup non comunica mai "
    "con il server."))

h1(T("4 Grenzen und Hinweise", "4 Limiti e avvertenze"))
bullets(*T([
    "Eine **Karte** hat höchstens zwei Seiten (Vorder- und Rückseite), ein **Dokument** höchstens 30 Seiten, "
    "beim Scannen wie beim Hochladen. Von längeren PDFs werden nur die ersten Seiten übernommen; die App weist darauf hin.",
    "Dokumente, die vor Version 1.2.0 gespeichert wurden, haben höchstens zwei Seiten, auch wenn das Original "
    "länger war. Weitere Seiten wurden damals nicht gespeichert und lassen sich nicht wiederherstellen. Solche "
    "Verträge neu scannen oder hochladen; die Anzeige lässt sich unter „Bearbeiten“ auf „Dokument“ umstellen.",
    "Seiten lassen sich nach dem Speichern nicht einzeln hinzufügen, löschen oder umsortieren.",
    "Hochgeladene PDFs werden als Bilder gespeichert. Text lässt sich danach nicht mehr markieren, und die "
    "Datei ist nicht mehr als Original-PDF verfügbar.",
    "Die Erkennung des Ablaufdatums ist auf italienische Ausweise (Carta d'identità, CIE) und Dokumente "
    "mit MRZ abgestimmt. Bei anderen Dokumenten ist die Notlösung „spätestes Datum“ weniger "
    "verlässlich, deshalb das Datum vor dem Speichern prüfen.",
    "Höchstens 100 Erinnerungen sind gleichzeitig geplant. Weitere folgen beim nächsten Abgleich.",
    "Wer PIN und Biometrie verliert, kann den Tresor nur zurücksetzen. Ohne Backup und "
    "Wiederherstellungsschlüssel sind die Dokumente dann verloren. Das ist gewollt.",
], [
    "Una **tessera** ha al massimo due pagine (fronte e retro), un **documento** al massimo 30 pagine, "
    "sia nella scansione sia nel caricamento. Dei PDF più lunghi vengono importate solo le prime pagine; l'app lo segnala.",
    "I documenti salvati prima della versione 1.2.0 hanno al massimo due pagine, anche se l'originale era più "
    "lungo. Le altre pagine allora non venivano salvate e non si possono recuperare. Questi contratti vanno "
    "scansionati o caricati di nuovo; la visualizzazione si può passare a «Documento» in «Modifica».",
    "Dopo il salvataggio le pagine non si possono aggiungere, eliminare o riordinare singolarmente.",
    "I PDF caricati vengono salvati come immagini. Dopo non si può più selezionare il testo e il file non "
    "è più disponibile come PDF originale.",
    "Il riconoscimento della scadenza è pensato per i documenti d'identità italiani (carta d'identità, CIE) e "
    "i documenti con MRZ. Per altri documenti la soluzione di riserva «data più recente» è meno affidabile, "
    "quindi conviene controllare la data prima di salvare.",
    "Sono programmati al massimo 100 promemoria contemporaneamente. Gli altri seguono alla sincronizzazione successiva.",
    "Chi perde PIN e biometria può solo reimpostare la cassaforte. Senza backup e chiave di recupero i "
    "documenti sono allora persi. È voluto.",
]))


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
    canvas.drawImage(str(ROOT / "assets/brand/png/app-icon/app-icon-gerundet-512.png"),
                     x, h - 95 * mm, 26 * mm, 26 * mm, mask="auto")
    canvas.setFillColor(colors.white)
    canvas.setFont("Manrope-ExtraBold", 34)
    canvas.drawString(x, h - 120 * mm, "Tresorio")
    canvas.setFillColor(GOLD)
    canvas.rect(x, h - 128 * mm, 18 * mm, 1.3 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#E6EAF2"))
    canvas.setFont("Manrope-Medium", 12)
    canvas.drawString(x, h - 140 * mm, T("Sicherer Dokumenten-Tresor für die ganze Familie",
                                         "La cassaforte sicura dei documenti per tutta la famiglia"))
    canvas.drawString(x, h - 160 * mm, T("Dokumentation der App: Funktionen, Sicherheit und Datenschutz",
                                         "Documentazione dell'app: funzioni, sicurezza e privacy"))
    canvas.setFillColor(colors.HexColor("#AEB6C8"))
    canvas.setFont("Manrope-Regular", 8.5)
    canvas.drawString(x, h - 225 * mm, T(f"Version {VERSION} · Android und iPhone", f"Versione {VERSION} · Android e iPhone"))
    canvas.drawString(x, h - 230 * mm, T("Stand: ", "Aggiornato al ") + STAND[LANG])
    canvas.drawString(x, h - 235 * mm, "ivelo.app/tresorio")
    canvas.restoreState()


def page(canvas, doc):
    w, h = A4
    canvas.saveState()
    canvas.setFont("Manrope-ExtraBold", 7.5)
    canvas.setFillColor(NAVY)
    canvas.drawString(20 * mm, h - 13 * mm, "TRESORIO")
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
        title=T("Tresorio – Dokumentation", "Tresorio – Documentazione"),
        subject=T("Funktionen, Sicherheit und Datenschutz", "Funzioni, sicurezza e privacy"),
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
