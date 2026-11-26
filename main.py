# Station météo connectée - MicroPython pour micro:bit V2 (à écrire dans VS Code)
# Capteurs intégrés du micro:bit : température et lumière
# Affichage : matrice LED | Alarme : haut-parleur | Boutons : A = seuil -1, B = seuil +1
from microbit import *
import music

SEUIL_MIN, SEUIL_MAX = 10, 40
PERIODE = 5000  # ms
seuil = 30
dernier = running_time()

uart.init(baudrate=115200)

while True:
    # Réglage du seuil avec les boutons
    if button_a.was_pressed() and seuil > SEUIL_MIN:
        seuil -= 1
        display.scroll("S" + str(seuil), wait=False)
    if button_b.was_pressed() and seuil < SEUIL_MAX:
        seuil += 1
        display.scroll("S" + str(seuil), wait=False)

    # Réglage du seuil depuis le Raspberry : envoyer "S32" par exemple
    if uart.any():
        cmd = uart.readline()
        if cmd:
            cmd = cmd.decode().strip()
            if cmd.startswith("S") and cmd[1:].isdigit():
                v = int(cmd[1:])
                if SEUIL_MIN <= v <= SEUIL_MAX:
                    seuil = v

    # Mesure périodique (timer) toutes les 2 s
    if running_time() - dernier >= PERIODE:
        dernier = running_time()
        temp = temperature()
        # Le capteur de lumière utilise les LED : on arrête l'affichage avant de mesurer
        display.clear()
        display.read_light_level()
        sleep(100)
        luminosite = display.read_light_level() * 100 // 255

        # Envoi au Raspberry : temperature;luminosite;seuil
        print("{};{};{}".format(temp, luminosite, seuil))

        if temp >= seuil:
            # Alarme : sirène à deux tons + croix clignotante
            display.show([Image.NO, Image("00000:" * 5)], delay=250, loop=True, wait=False)
            music.play(["C6:2", "G5:2", "C6:2", "G5:2", "C6:2", "G5:2"], wait=False)
        else:
            display.scroll(str(temp) + "C", wait=False)

    sleep(50)
