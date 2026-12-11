"""
Genera las fotografías sintéticas de la demostración (evidencias de compromisos).

No son fotos reales: son ilustraciones simples, marcadas como «imagen sintética de demostración», para que la
bandeja de aprobación y la app móvil muestren evidencias con sentido sin usar datos ni imágenes de personas reales.
Uso (requiere Pillow, solo en desarrollo):  python scripts/generar_fotos_demo.py
"""

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

DESTINO = Path(__file__).resolve().parent.parent / 'gestion' / 'demo_evidencias'
ANCHO, ALTO = 1024, 768
FUENTE = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FUENTE_NEGRITA = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def fuente(tamano, negrita=False):
    try:
        return ImageFont.truetype(FUENTE_NEGRITA if negrita else FUENTE, tamano)
    except OSError:
        return ImageFont.load_default()


def cielo(d, arriba, abajo, hasta):
    for y in range(hasta):
        t = y / hasta
        color = tuple(int(arriba[i] + (abajo[i] - arriba[i]) * t) for i in range(3))
        d.line([(0, y), (ANCHO, y)], fill=color)


def arbol(d, x, y, r, verde=(58, 125, 68)):
    d.rectangle([x - r // 7, y, x + r // 7, y + r * 1.3], fill=(110, 78, 50))
    for dx, dy, rr in ((0, 0, r), (-r * .6, r * .3, r * .75), (r * .6, r * .3, r * .75), (0, -r * .5, r * .7)):
        d.ellipse([x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr], fill=verde)


def rotulo(img, titulo, detalle):
    d = ImageDraw.Draw(img, 'RGBA')
    d.rectangle([0, ALTO - 92, ANCHO, ALTO], fill=(20, 20, 20, 170))
    d.text((28, ALTO - 82), titulo, font=fuente(30, True), fill=(255, 255, 255))
    d.text((28, ALTO - 40), detalle, font=fuente(20), fill=(230, 230, 230))
    marca = 'Imagen sintética de demostración · SGR La Serena'
    ancho = d.textlength(marca, font=fuente(16))
    d.rectangle([ANCHO - ancho - 34, 16, ANCHO - 14, 46], fill=(146, 0, 0, 200))
    d.text((ANCHO - ancho - 24, 21), marca, font=fuente(16), fill=(255, 255, 255))


def operativo_limpieza(azar):
    img = Image.new('RGB', (ANCHO, ALTO))
    d = ImageDraw.Draw(img)
    cielo(d, (125, 180, 230), (205, 228, 245), 380)
    d.rectangle([0, 380, ANCHO, ALTO], fill=(186, 170, 140))
    d.polygon([(380, 380), (640, 380), (900, ALTO), (120, ALTO)], fill=(150, 150, 150))
    for x in (90, 250, 790, 950):
        arbol(d, x, 300, 70)
    for x0 in (40, 700):   # casas
        d.rectangle([x0, 250, x0 + 220, 390], fill=(236, 214, 170))
        d.polygon([(x0 - 10, 250), (x0 + 110, 180), (x0 + 230, 250)], fill=(170, 70, 50))
        d.rectangle([x0 + 90, 320, x0 + 130, 390], fill=(120, 80, 50))
    d.rectangle([420, 430, 640, 540], fill=(240, 240, 240))            # camión municipal
    d.rectangle([640, 470, 720, 540], fill=(146, 0, 0))
    for cx in (470, 600, 690):
        d.ellipse([cx - 26, 520, cx + 26, 572], fill=(40, 40, 40))
    for _ in range(14):                                                   # bolsas ya cargadas
        x, y = azar.randint(440, 620), azar.randint(400, 440)
        d.ellipse([x - 20, y - 18, x + 20, y + 18], fill=(30, 30, 30))
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    rotulo(img, 'Operativo de limpieza · microbasural retirado', 'Delegación Rural · sitio despejado y residuos cargados')
    return img


def taller_proyectos(azar):
    img = Image.new('RGB', (ANCHO, ALTO), (232, 226, 214))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 520, ANCHO, ALTO], fill=(176, 140, 104))
    d.rectangle([270, 90, 754, 330], fill=(40, 70, 50), outline=(110, 80, 50), width=10)
    d.text((300, 116), 'Formulación de proyectos', font=fuente(28, True), fill=(240, 240, 230))
    d.text((300, 180), '1. Idea y objetivos', font=fuente(24), fill=(220, 230, 220))
    d.text((300, 220), '2. Presupuesto', font=fuente(24), fill=(220, 230, 220))
    d.text((300, 260), '3. Postulación al fondo', font=fuente(24), fill=(220, 230, 220))
    for fila, y in enumerate((440, 625)):
        for x in range(150, 900, 120):
            color = azar.choice([(70, 110, 160), (160, 90, 70), (90, 140, 90), (120, 90, 140)])
            d.ellipse([x, y - 70, x + 50, y - 20], fill=(200, 160, 130))      # cabeza
            d.rounded_rectangle([x - 10, y - 20, x + 60, y + 50], radius=18, fill=color)
    d.rectangle([40, 600, 170, 700], fill=(150, 110, 70))                     # mesa con carpetas
    d.rectangle([60, 585, 110, 600], fill=(230, 230, 240))
    rotulo(img, 'Taller de formulación de proyectos', 'Delegación Rural · sede vecinal · dirigentes de organizaciones')
    return img


def desmalezado(azar):
    img = Image.new('RGB', (ANCHO, ALTO))
    d = ImageDraw.Draw(img)
    cielo(d, (150, 195, 235), (220, 235, 245), 430)
    d.rectangle([0, 430, ANCHO, ALTO], fill=(110, 160, 90))
    d.rectangle([0, 600, ANCHO, 660], fill=(200, 190, 170))                  # vereda
    arbol(d, 520, 250, 120, verde=(70, 140, 70))
    for _ in range(9):                                                       # ramas cortadas en el suelo
        x, y = azar.randint(250, 800), azar.randint(470, 580)
        d.line([(x, y), (x + azar.randint(40, 90), y + azar.randint(-15, 15))], fill=(110, 78, 50), width=8)
    d.line([(700, 600), (640, 260)], fill=(200, 200, 60), width=10)          # escalera
    d.line([(760, 600), (700, 260)], fill=(200, 200, 60), width=10)
    for k in range(7):
        y = 580 - k * 48
        d.line([(700 - k * 8.5 + 2, y), (760 - k * 8.5 - 2, y)], fill=(200, 200, 60), width=7)
    d.rectangle([140, 560, 260, 580], fill=(140, 100, 60))                   # escaño
    rotulo(img, 'Desmalezado y poda en la plaza', 'Delegación Rural · ramas y maleza retiradas, vereda despejada')
    return img


def alumbrado(azar):
    img = Image.new('RGB', (ANCHO, ALTO))
    d = ImageDraw.Draw(img, 'RGBA')
    cielo(d, (30, 40, 80), (220, 140, 90), 470)
    d.rectangle([0, 470, ANCHO, ALTO], fill=(60, 60, 64))
    d.polygon([(0, 560), (ANCHO, 520), (ANCHO, 540), (0, 580)], fill=(230, 230, 230, 120))
    for x0, h in ((40, 160), (260, 120), (720, 180), (880, 140)):
        d.rectangle([x0, 470 - h, x0 + 170, 470], fill=(70, 70, 90))
        for wx in range(x0 + 20, x0 + 150, 40):
            d.rectangle([wx, 490 - h, wx + 18, 510 - h], fill=(250, 210, 120, azar.randint(120, 255)))
    d.rectangle([505, 180, 519, 640], fill=(80, 80, 85))                      # poste
    d.line([(512, 190), (600, 180)], fill=(80, 80, 85), width=10)
    d.ellipse([570, 170, 640, 205], fill=(255, 240, 180))
    d.polygon([(605, 200), (470, 640), (760, 640)], fill=(255, 240, 170, 70))  # luz
    rotulo(img, 'Alumbrado reparado frente a la casa del vecino', 'Delegación Rural · prueba de encendido al anochecer')
    return img


FOTOS = {
    'registro-operativo-limpieza.jpg': operativo_limpieza,
    'registro-taller-proyectos.jpg': taller_proyectos,
    'registro-desmalezado.jpg': desmalezado,
    'registro-alumbrado.jpg': alumbrado,
}

if __name__ == '__main__':
    DESTINO.mkdir(parents=True, exist_ok=True)
    azar = random.Random(2026)
    for nombre, dibujar in FOTOS.items():
        ruta = DESTINO / nombre
        dibujar(azar).save(ruta, 'JPEG', quality=82, optimize=True, progressive=True)
        print(f'{ruta.name}: {ruta.stat().st_size // 1024} KB')
