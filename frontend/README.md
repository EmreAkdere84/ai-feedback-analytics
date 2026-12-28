# Oberfläche

Die Webseite zur Analyse, in reinem HTML, CSS und JavaScript. Kein Framework, kein
Build-Schritt, keine externen Bibliotheken oder Schriften.

## Starten

Das Backend liefert die Seite selbst aus. Also nur den Server starten
(siehe `backend/README.md`) und `http://localhost:8000` öffnen. Die Datei
`index.html` direkt zu öffnen reicht nicht, weil dann die API fehlt.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `index.html` | Aufbau der Seite mit allen deutschen Texten |
| `styles.css` | Dunkles Neon-Design, auch für schmale Bildschirme |
| `app.js` | Datei senden, Kennzahlen, Diagramm und Tabelle anzeigen |

## So funktioniert es

1. CSV-Datei auswählen, hineinziehen oder die Beispiel-Datei ausprobieren.
2. `app.js` schickt die Datei an `POST /api/analyze`.
3. Die Antwort wird als Kennzahlen, Ringdiagramm (selbst gezeichnetes SVG) und
   Tabelle angezeigt. Das Ergebnis lässt sich als CSV herunterladen.
4. Urteile mit weniger als 60 % Sicherheit bekommen die Markierung „unsicher“.

Texte aus der CSV-Datei werden nur als reiner Text eingesetzt (`textContent` und
`append`), nie als HTML. So kann eine Bewertung keinen Code einschleusen.
