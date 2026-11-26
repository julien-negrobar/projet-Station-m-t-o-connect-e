"""Station météo connectée - site web (Flask)

Lit les mesures du micro:bit sur le port série, les enregistre dans mesures.csv
et les affiche en direct sur http://localhost:5000

Installation : pip install flask pyserial
Lancement    : python app.py COM8            (Windows)
               python3 app.py /dev/ttyACM0   (Raspberry)
"""
import csv
import os
import sys
import threading
import time
from datetime import datetime

import serial
from flask import Flask, jsonify, render_template, request

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM8"
FICHIER = "mesures.csv"
MAX_POINTS = 300  # nombre de mesures gardées pour le graphique

app = Flask(__name__)
mesures = []          # liste de dict {date, temperature, luminosite, seuil}
verrou = threading.Lock()
ser = None


def charger_historique():
    """Recharge les dernières mesures déjà enregistrées."""
    if not os.path.exists(FICHIER):
        return
    with open(FICHIER, newline="") as f:
        for ligne in csv.DictReader(f, delimiter=";"):
            mesures.append({
                "date": ligne["date"],
                "temperature": float(ligne["temperature"]),
                "luminosite": int(ligne["luminosite"]),
                "seuil": int(ligne["seuil"]),
            })
    del mesures[:-MAX_POINTS]


def lire_serie():
    """Tourne en tâche de fond : lit le micro:bit et enregistre chaque mesure."""
    global ser
    while True:
        try:
            ser = serial.Serial(PORT, 115200, timeout=3)
            print(f"Connecté au micro:bit sur {PORT}")
            while True:
                ligne = ser.readline().decode(errors="ignore").strip()
                parties = ligne.split(";")
                if len(parties) != 3:
                    continue
                try:
                    m = {
                        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "temperature": float(parties[0]),
                        "luminosite": int(float(parties[1])),
                        "seuil": int(float(parties[2])),
                    }
                except ValueError:
                    continue
                nouveau = not os.path.exists(FICHIER)
                with open(FICHIER, "a", newline="") as f:
                    w = csv.writer(f, delimiter=";")
                    if nouveau:
                        w.writerow(["date", "temperature", "luminosite", "seuil"])
                    w.writerow(m.values())
                with verrou:
                    mesures.append(m)
                    del mesures[:-MAX_POINTS]
        except serial.SerialException as e:
            print(f"Micro:bit non disponible ({e}), nouvel essai dans 3 s...")
            ser = None
            time.sleep(3)


@app.route("/")
def accueil():
    return render_template("index.html")


@app.route("/api/mesures")
def api_mesures():
    with verrou:
        return jsonify(mesures)


@app.route("/api/seuil", methods=["POST"])
def api_seuil():
    valeur = int(request.json.get("seuil", 0))
    if not 10 <= valeur <= 40:
        return jsonify({"ok": False, "erreur": "Le seuil doit être entre 10 et 40 °C"}), 400
    if ser is None:
        return jsonify({"ok": False, "erreur": "Micro:bit non connecté"}), 503
    ser.write(f"S{valeur}\n".encode())
    return jsonify({"ok": True})


if __name__ == "__main__":
    charger_historique()
    threading.Thread(target=lire_serie, daemon=True).start()
    # host="0.0.0.0" : le site est aussi accessible depuis un autre appareil du réseau
    app.run(host="0.0.0.0", port=5000)
