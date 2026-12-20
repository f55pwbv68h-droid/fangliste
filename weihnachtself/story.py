"""Inhalt des Buches „Flitz und der verlorene Kompass".

Jede Seite ist ein Dict mit:
  text  – Liste von Absätzen (ein kurzer Satz pro Zeile ist erwünscht)
  image – Dateiname in ./bilder oder None
"""

TITLE = "Flitz und der verlorene Kompass"
SUBTITLE = "Eine Weihnachtsgeschichte zum Selberlesen"
SUBTITLE_LINES = ["Eine Weihnachtsgeschichte", "zum Selberlesen"]  # Zeilenfall auf dem Cover
AUTHOR = "[Name der Autorin / des Autors]"
LANGUAGE = "de"

# Formale Angaben (Impressum). Platzhalter in [eckigen Klammern] vor der Veröffentlichung ersetzen.
# AUTHOR darf ein Pseudonym sein; PUBLISHER_* muss der echte Name und eine ladungsfähige Anschrift sein.
EDITION = "1. Auflage 2026"
PUBLISHER_NAME = "[Vor- und Nachname der verantwortlichen Person]"
PUBLISHER_ADDRESS = "[Straße Hausnummer, PLZ Ort, Deutschland]"
CONTACT = "[E-Mail-Adresse]"
ISBN = ""  # E-Book bei KDP: leer lassen (Amazon vergibt eine ASIN). Taschenbuch: ISBN eintragen.
AGE = "Für Kinder ab 6 Jahren, zum Vorlesen und Selberlesen (1. und 2. Klasse)"
COVER_IMAGE = "cover.jpg"

PAGES = [
    {"image": "s01_flitz_dorf.jpg", "text": [
        "Das ist Flitz.",
        "Flitz ist ein Weihnachtself.",
        "Er ist ganz klein.",
        "Er ist so klein wie eine Hand.",
        "Flitz hat eine grüne Mütze.",
        "An der Mütze ist ein Glöckchen.",
        "Kling, kling!",
    ]},
    {"image": None, "text": [
        "Flitz wohnt am Nordpol.",
        "Dort gibt es viel Schnee.",
        "Dort ist das Weihnachtswichteldorf.",
        "Hier bauen die Elfen Geschenke.",
        "Sie hämmern und sägen.",
        "Sie malen und kleben.",
    ]},
    {"image": "s03_tuer.jpg", "text": [
        "Flitz hat einen Kompass.",
        "Der Kompass ist aus Gold.",
        "In der Mitte leuchtet ein blauer Stern.",
        "Mit dem Kompass geht die Elfentür auf.",
        "Die Elfentür ist eine magische Tür.",
        "Sie führt zu den Menschen.",
        "Und wieder zurück.",
    ]},
    {"image": "s04_familie.jpg", "text": [
        "Im Dezember geht Flitz durch die Elfentür.",
        "Hui!",
        "Schon ist er in einem Haus.",
        "Hier wohnt Familie Berg.",
        "Mama, Papa, Mia und Paul.",
        "Und der dicke Kater Moppel.",
    ]},
    {"image": "s05_kueche.jpg", "text": [
        "Flitz liebt Schabernack.",
        "In der Nacht ist alles still.",
        "Flitz schleicht in die Küche.",
        "Er baut einen Turm aus Klopapier.",
        "Er legt Socken in den Kühlschrank.",
        "Hihi!",
    ]},
    {"image": None, "text": [
        "Am Morgen staunt Mia.",
        "„Wer war das?“, ruft sie.",
        "Paul lacht.",
        "„Das war bestimmt ein Elf!“",
        "Papa sucht seine Socken.",
        "Sie liegen im Kühlschrank.",
        "Brr, sind die kalt!",
    ]},
    {"image": "s07_baum.jpg", "text": [
        "Dann kommt die nächste Nacht.",
        "Flitz macht noch mehr Quatsch.",
        "Er hängt eine Unterhose an den Weihnachtsbaum.",
        "Es ist Papas Unterhose.",
        "Sie hat lustige Streifen.",
        "Flitz kichert.",
    ]},
    {"image": None, "text": [
        "Flitz hüpft und tanzt.",
        "Er springt auf das Sofa.",
        "Hops! Hops! Hops!",
        "Da fällt der Kompass aus seiner Tasche.",
        "Er rollt unter das Sofa.",
        "Flitz merkt es nicht.",
    ]},
    {"image": "s09_kompass_weg.jpg", "text": [
        "Am Morgen will Flitz nach Hause.",
        "Er greift in seine Tasche.",
        "Die Tasche ist leer!",
        "„Oh nein!“, flüstert Flitz.",
        "„Wo ist mein Kompass?“",
        "Vor dem Sofa schläft Kater Moppel.",
        "Da traut sich Flitz nicht hin.",
    ]},
    {"image": None, "text": [
        "Ohne Kompass geht die Elfentür nicht auf.",
        "Flitz drückt.",
        "Flitz zieht.",
        "Die Tür bleibt zu.",
        "Flitz ist traurig.",
        "Doch dann hat er eine Idee.",
        "„Ich reise heimlich zum Nordpol!“",
    ]},
    {"image": "s11_handtasche.jpg", "text": [
        "Mama nimmt ihre Handtasche.",
        "Sie will zur Post fahren.",
        "Schnell springt Flitz in die Tasche.",
        "Er versteckt sich ganz unten.",
        "Es riecht nach Kaugummi.",
        "Die Tasche schaukelt hin und her.",
    ]},
    {"image": None, "text": [
        "Mama legt die Tasche in den Kofferraum.",
        "Neben ein großes Paket.",
        "Flitz klettert aus der Tasche.",
        "Klapp!",
        "Der Kofferraum ist zu.",
        "Jetzt ist es ganz dunkel.",
    ]},
    {"image": "s13_kofferraum.jpg", "text": [
        "Brumm, brumm!",
        "Das Auto fährt los.",
        "Es ruckelt und wackelt.",
        "Flitz hält sich am Paket fest.",
        "Sein Glöckchen klingelt.",
        "Kling, kling, kling!",
    ]},
    {"image": None, "text": [
        "Das Auto hält an.",
        "Sie sind bei der Post.",
        "Mama holt das Paket heraus.",
        "Flitz huscht schnell hinaus.",
        "Dort steht ein großer Lastwagen.",
        "Ein Mann ruft: „Ab zum Flughafen!“",
    ]},
    {"image": "s15_lkw.jpg", "text": [
        "Flitz klettert in den Lastwagen.",
        "Hier sind ganz viele Pakete.",
        "Große und kleine.",
        "Flitz setzt sich auf ein Paket.",
        "Er isst einen Keks.",
        "Der Lastwagen fährt lange.",
        "Flitz schläft ein.",
    ]},
    {"image": None, "text": [
        "Der Lastwagen hält.",
        "Flitz wacht auf.",
        "Er hört ein lautes Brausen.",
        "Was ist das?",
        "Flitz springt hinaus.",
        "Er ist am Flughafen!",
    ]},
    {"image": "s17_flughafen.jpg", "text": [
        "Hier stehen große Flugzeuge.",
        "Überall sind Koffer.",
        "Da sieht Flitz einen roten Koffer.",
        "Auf dem Koffer klebt ein Bild.",
        "Es zeigt einen Eisbären im Schnee.",
        "Flitz denkt: „Der fliegt in den Norden!“",
    ]},
    {"image": None, "text": [
        "Der Koffer ist ein bisschen offen.",
        "Flitz quetscht sich hinein.",
        "Er liegt zwischen dicken Pullis.",
        "Zipp! Jemand macht den Koffer zu.",
        "Dann fährt der Koffer in ein Flugzeug.",
        "Das Flugzeug hebt ab.",
        "Flitz fliegt!",
    ]},
    {"image": None, "text": [
        "Im Koffer ist es warm und weich.",
        "Flitz kuschelt sich in einen Pulli.",
        "„Ich fliege nach Hause“, flüstert er.",
        "Aber das Flugzeug fliegt nur ein Stück.",
        "Bis zum Nordpol fliegt es nicht.",
    ]},
    {"image": "s21_stadt.jpg", "text": [
        "Das Flugzeug landet.",
        "Es landet in einer Stadt im hohen Norden.",
        "Hier ist alles weiß.",
        "Der Himmel leuchtet grün und lila.",
        "Das sind Polarlichter.",
        "Flitz klettert aus dem Koffer.",
    ]},
    {"image": None, "text": [
        "Es ist kalt.",
        "Sehr kalt!",
        "Flitz zittert.",
        "Bis zum Nordpol ist es noch weit.",
        "Zu Fuß ist es viel zu weit.",
        "Was soll er nur tun?",
    ]},
    {"image": "s23_ski.jpg", "text": [
        "Flitz kommt zu einem Weihnachtsmarkt.",
        "Dort findet er zwei Holzlöffel.",
        "Er bindet sie an seine Füße.",
        "Fertig sind die Ski!",
        "Zwei Zahnstocher sind seine Stöcke.",
    ]},
    {"image": None, "text": [
        "Flitz fährt los.",
        "Er saust einen Berg hinunter.",
        "Schneller und schneller!",
        "„Juhu!“, ruft Flitz.",
        "Der Wind pfeift um seine Ohren.",
    ]},
    {"image": None, "text": [
        "Doch dann wird es dunkel.",
        "Es schneit dicke Flocken.",
        "Flitz ist ganz allein.",
        "Er friert und hat Angst.",
        "Da sieht er ein rotes Licht.",
        "Es kommt näher und näher.",
        "Was ist das?",
    ]},
    {"image": "s27_rentier.jpg", "text": [
        "Es ist ein Rentier!",
        "Es hat ein großes Geweih.",
        "Und eine rote Nase.",
        "Die Nase leuchtet hell wie eine Lampe.",
        "„Hallo, kleiner Elf“, sagt das Rentier.",
        "„Ich bin Lumo.“",
    ]},
    {"image": None, "text": [
        "Flitz erzählt Lumo alles.",
        "Vom Schabernack.",
        "Vom verlorenen Kompass.",
        "Von der langen Reise.",
        "Lumo lacht.",
        "„Steig auf! Ich bringe dich nach Hause.“",
    ]},
    {"image": "cover.jpg", "text": [
        "Flitz klettert auf Lumos Rücken.",
        "Er hält sich am Fell fest.",
        "Lumo läuft los.",
        "Dann hebt er ab!",
        "Er fliegt über den Wald.",
        "Die rote Nase leuchtet den Weg.",
    ]},
    {"image": None, "text": [
        "Da vorne leuchten viele Lichter.",
        "Kleine Häuser mit Schnee auf dem Dach.",
        "Das Weihnachtswichteldorf!",
        "Alle Elfen jubeln.",
        "„Flitz ist wieder da!“",
    ]},
    {"image": "s01_flitz_dorf.jpg", "text": [
        "Oma Elfe nimmt Flitz in den Arm.",
        "Sie gibt ihm heißen Kakao.",
        "Und einen neuen Kompass.",
        "„Pass gut auf ihn auf!“, sagt sie.",
        "Flitz nickt.",
        "„Danke, Lumo!“, ruft er.",
    ]},
    {"image": "s32_mia.jpg", "text": [
        "Bei Familie Berg ist Heiligabend.",
        "Mia sucht ihren Ball unter dem Sofa.",
        "Da findet sie etwas.",
        "Einen kleinen Kompass aus Gold!",
        "In der Mitte leuchtet ein blauer Stern.",
    ]},
    {"image": None, "text": [
        "Mia legt den Kompass vor die Elfentür.",
        "Am Morgen ist er weg.",
        "Dafür liegt dort ein winziger Brief.",
        "Darauf steht:",
        "„Danke, Mia!",
        "Frohe Weihnachten!",
        "Dein Flitz“",
    ]},
    {"image": None, "text": [
        "Und Flitz?",
        "Der macht bald wieder Schabernack.",
        "Ganz bestimmt!",
        "",
        "ENDE",
    ]},
]

QUESTIONS = [
    "Wie heißt der kleine Elf?",
    "Welche Farbe hat seine Mütze?",
    "Was verliert Flitz?",
    "Wo versteckt sich Flitz zuerst?",
    "Womit fliegt Flitz in den Norden?",
    "Woraus baut Flitz seine Ski?",
    "Wie heißt das Rentier?",
    "Wer findet den Kompass?",
]
