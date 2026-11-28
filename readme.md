# Python Fitness Backend

## Shop-API und ERP-Import

FastAPI stellt die beiden PDF-Trainingspläne unter `GET /api/v1/products` als
Beispieldaten bereit. Das Importskript ruft die API per HTTP ab, validiert den
gesamten Katalog und schreibt die Artikel in ein lokales Demo-ERP (SQLite).
Die Daten stammen aus `shop_catalog.py`. Die öffentliche Programmseite und
ihre PayPal-Zahlung sind von der Demo unabhängig.

Im Backend-Ordner die Python-Umgebung aktivieren. Wenn darin noch Pakete
fehlen, zuerst `python -m pip install -r requirements.txt` ausführen.
Für einen rein lokalen Test der Produkt-API reicht ein Platzhalter in der
beim Backend-Start benötigten Resend-Variable.

```powershell
$env:RESEND_API_KEY = "local-demo"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In einem zweiten Terminal im Backend-Ordner lässt sich erst die HTTP-Antwort
ansehen und dann derselbe Import zweimal starten.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/products | ConvertTo-Json -Depth 4
python erp_sync.py --db "$env:TEMP\pf-erp-demo.sqlite3"
python erp_sync.py --db "$env:TEMP\pf-erp-demo.sqlite3"
```

Bei einer frischen Datenbank meldet der erste Lauf zwei neue Artikel, der
zweite zwei unveränderte. Die `sku` aus dem Shop ist im ERP die
`artikelnummer`. Preise werden als ganze Centbeträge gespeichert. Ändert sich
ein Preis, wird der vorhandene Artikel anhand seiner Artikelnummer
aktualisiert. Fehlt ein Artikel im Katalog, bleibt sein ERP-Eintrag erhalten.
Bei einer ungültigen API-Antwort stoppt der Import vor dem Schreiben.

Mit `--url` lässt sich eine andere API-Adresse angeben. Das Schema steht im
lokal gestarteten Backend unter [FastAPI-Dokumentation](http://127.0.0.1:8000/docs).

## Bestellservice und ERP lokal starten

Für neue Testbestellungen zuerst die Produkt-API auf Port 8000 wie oben
starten. Bestellservice und ERP im Backend-Ordner jeweils in einem eigenen
PowerShell-Terminal starten.

```powershell
.\.venv\Scripts\python.exe -m uvicorn orders_uebung:app --host 127.0.0.1 --port 8001
```

```powershell
.\.venv\Scripts\python.exe -m uvicorn erp_uebung:app --host 127.0.0.1 --port 8002
```

- [Produktkatalog](http://127.0.0.1:8000/api/v1/products)
- [Bestell-API in Swagger](http://127.0.0.1:8001/docs)
- [ERP-Aufträge im Browser](http://127.0.0.1:8002/)

Die Windows-Verknüpfung „Python Fitness ERP“ startet Bestellservice und ERP
bei Bedarf und öffnet die Desktop-App.
