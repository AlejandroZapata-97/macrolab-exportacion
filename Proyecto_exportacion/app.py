import json
import os
import sys
import webbrowser
from threading import Timer
from flask import Flask, render_template, request, jsonify

# Configuración de rutas para ejecutable (PyInstaller)
if getattr(sys, 'frozen', False):
    # Si corre desde el .exe
    BASE_DIR = sys._MEIPASS
    EXE_DIR = os.path.dirname(sys.executable)
else:
    # Si corre en modo desarrollo
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    EXE_DIR = BASE_DIR

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, 'templates'))

# El catálogo se guardará en la carpeta del ejecutable para no perder datos
CATALOGO_FILE = os.path.join(EXE_DIR, 'catalogo.json')

DEFAULT_CATALOGO = {
    "PT0368": {
        "nombre": "DENTAL FLOSS MENTA 5 YRDS X 2880 UND",
        "unid_caja": 2880,
        "peso_caja_neto": 11.16,
        "peso_caja_bruto": 11.94
    }
}

def cargar_catalogo():
    if not os.path.exists(CATALOGO_FILE):
        guardar_catalogo(DEFAULT_CATALOGO)
        return DEFAULT_CATALOGO
    try:
        with open(CATALOGO_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return DEFAULT_CATALOGO

def guardar_catalogo(data):
    with open(CATALOGO_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/catalogo", methods=["GET"])
def get_catalogo():
    return jsonify(cargar_catalogo())

@app.route("/api/catalogo/agregar", methods=["POST"])
def agregar_referencia():
    data = request.json
    sku = data.get("sku", "").strip().upper()
    nombre = data.get("nombre", "").strip()
    unid_caja = int(data.get("unid_caja", 0))
    peso_neto = float(data.get("peso_caja_neto", 0.0))
    tara_caja = float(data.get("tara_caja", 0.78))
    
    if not sku or not nombre or unid_caja <= 0:
        return jsonify({"success": False, "error": "Campos incompletos o inválidos"}), 400

    catalogo = cargar_catalogo()
    catalogo[sku] = {
        "nombre": nombre,
        "unid_caja": unid_caja,
        "peso_caja_neto": peso_neto,
        "peso_caja_bruto": round(peso_neto + tara_caja, 2)
    }
    guardar_catalogo(catalogo)
    return jsonify({"success": True, "catalogo": catalogo})

@app.route("/api/calcular", methods=["POST"])
def calcular():
    data = request.json
    raw_items = data.get("items", [])
    catalogo = cargar_catalogo()
    
    items_calculados = []
    tot_unidades = 0
    tot_cajas = 0
    tot_peso_neto = 0.0
    tot_peso_bruto = 0.0
    pallets_set = set()

    for item in raw_items:
        sku = item.get("sku")
        p = catalogo.get(sku, {})
        unidades = int(item.get("unidades", 0))
        unid_caja = p.get("unid_caja", 1)
        
        cajas = int(unidades / unid_caja) if unid_caja else 0
        peso_neto = cajas * p.get("peso_caja_neto", 0)
        peso_bruto = cajas * p.get("peso_caja_bruto", 0)
        
        pallet_no = item.get("pallet_no", 1)
        pallets_set.add(pallet_no)

        tot_unidades += unidades
        tot_cajas += cajas
        tot_peso_neto += peso_neto
        tot_peso_bruto += peso_bruto

        items_calculados.append({
            **item,
            "nombre": p.get("nombre", "Desconocido"),
            "cajas": cajas,
            "peso_neto": round(peso_neto, 2),
            "peso_bruto": round(peso_bruto, 2)
        })

    tara_estibas = len(pallets_set) * 7.0
    tot_peso_bruto_final = tot_peso_bruto + tara_estibas

    return jsonify({
        "items": items_calculados,
        "totales": {
            "unidades": tot_unidades,
            "cajas": tot_cajas,
            "total_pallets": len(pallets_set),
            "peso_neto": round(tot_peso_neto, 2),
            "peso_bruto": round(tot_peso_bruto_final, 2)
        }
    })

def abrir_navegador():
    webbrowser.open_new('http://127.0.0.1:5000/')

if __name__ == "__main__":
    # Toma el puerto que le asigna Render automáticamente o 5000 por defecto
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)