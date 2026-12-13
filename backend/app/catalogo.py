"""Catálogo de platos y recetas (espejo de frontend/src/data/demo.js).

`base`, `lluvia`, `viernes` solo se usan para GENERAR ventas sintéticas de demostración.
`error` y `k` son los valores iniciales de la política de porciones sugeridas.
"""

PLATOS = [
    {"id": "ejecutivo", "nombre": "Almuerzo ejecutivo", "base": 62, "lluvia": 0.02, "viernes": 0.0, "k": 1.0,
     "receta": {"arroz": 0.09, "frijol": 0.06, "pollo": 0.12, "platano": 0.5, "tomate": 0.03, "aguacate": 0.25}},
    {"id": "sopa", "nombre": "Sopa de pasta", "base": 34, "lluvia": 0.22, "viernes": 0.0, "k": 0.8,
     "receta": {"pasta": 0.05, "papa": 0.08, "res": 0.04, "cebolla": 0.02}},
    {"id": "mute", "nombre": "Mute santandereano", "base": 18, "lluvia": 0.28, "viernes": 0.0, "k": 0.6,
     "receta": {"maiz_peto": 0.07, "cerdo": 0.1, "papa": 0.08, "frijol": 0.03}},
    {"id": "pechuga", "nombre": "Pechuga a la plancha", "base": 24, "lluvia": -0.06, "viernes": 0.0, "k": 1.0,
     "receta": {"pollo": 0.22, "papa": 0.12, "lechuga": 0.15, "tomate": 0.04}},
    {"id": "carne", "nombre": "Carne asada", "base": 20, "lluvia": -0.05, "viernes": 0.0, "k": 1.0,
     "receta": {"res": 0.22, "papa": 0.12, "platano": 0.5, "aguacate": 0.25}},
    {"id": "hamburguesa", "nombre": "Hamburguesa clásica", "base": 28, "lluvia": -0.1, "viernes": 0.35, "k": 1.2,
     "receta": {"pan": 1, "carne_molida": 0.15, "queso": 0.03, "lechuga": 0.1, "tomate": 0.03}},
    {"id": "arepa", "nombre": "Arepa rellena", "base": 30, "lluvia": 0.0, "viernes": 0.0, "k": 1.0,
     "receta": {"harina_arepa": 0.12, "queso": 0.05, "pollo": 0.05}},
]


# Insumos y datos comerciales (espejo de frontend/src/data/demo.js)
INSUMOS = {
    "arroz": ("Arroz", "kg", "Granos y secos"),
    "papa": ("Papa pastusa", "kg", "Verduras y tubérculos"),
    "pollo": ("Pechuga de pollo", "kg", "Proteínas"),
    "res": ("Carne de res", "kg", "Proteínas"),
    "cerdo": ("Costilla de cerdo", "kg", "Proteínas"),
    "carne_molida": ("Carne molida", "kg", "Proteínas"),
    "maiz_peto": ("Maíz peto", "kg", "Granos y secos"),
    "frijol": ("Fríjol", "kg", "Granos y secos"),
    "platano": ("Plátano maduro", "und", "Verduras y tubérculos"),
    "tomate": ("Tomate", "kg", "Verduras y tubérculos"),
    "cebolla": ("Cebolla larga", "kg", "Verduras y tubérculos"),
    "lechuga": ("Lechuga", "und", "Verduras y tubérculos"),
    "pan": ("Pan de hamburguesa", "und", "Panadería y lácteos"),
    "queso": ("Queso campesino", "kg", "Panadería y lácteos"),
    "harina_arepa": ("Harina para arepa", "kg", "Granos y secos"),
    "pasta": ("Pasta para sopa", "kg", "Granos y secos"),
    "aguacate": ("Aguacate", "und", "Verduras y tubérculos"),
}
PLATO_META = {  # id -> (categoría, precio COP)
    "ejecutivo": ("Almuerzos", 16000), "sopa": ("Sopas", 7000), "mute": ("Sopas", 14000),
    "pechuga": ("Platos fuertes", 19000), "carne": ("Platos fuertes", 22000),
    "hamburguesa": ("Comida rápida", 15000), "arepa": ("Comida rápida", 9000),
}
