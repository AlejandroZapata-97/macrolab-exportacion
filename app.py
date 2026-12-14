import os
import hmac
import math
import uuid
from flask import Flask, jsonify, render_template, request
from catalogo import Catalogo

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"))
cat = Catalogo()


@app.before_request
def proteger_aplicacion():
    expected_password = os.environ.get("APP_PASSWORD", "")
    if request.path == "/health" or not expected_password:
        return None
    auth = request.authorization
    if auth and hmac.compare_digest(auth.password or "", expected_password):
        return None
    return ("Acceso restringido. Ingresa la clave configurada para esta aplicación.", 401,
            {"WWW-Authenticate": 'Basic realm="Macrolab Exportaciones", charset="UTF-8"'})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/catalogo", methods=["GET"])
def get_catalogo():
    return jsonify(cat.obtener_todos())


def leer_datos_referencia(data):
    sku = str(data.get("sku", "")).strip().upper()
    nombre = str(data.get("nombre", "")).strip()
    unid_caja = int(data.get("unid_caja", 0))
    peso_neto = float(data.get("peso_caja_neto", 0))
    tara = float(data.get("tara_caja", 0.78))
    if not sku or len(sku) > 40 or not nombre or len(nombre) > 250:
        raise ValueError
    if unid_caja <= 0 or not math.isfinite(peso_neto) or not math.isfinite(tara) or peso_neto < 0 or tara < 0:
        raise ValueError
    return sku, nombre, unid_caja, peso_neto, tara


@app.route("/api/catalogo/agregar", methods=["POST"])
def agregar_referencia():
    data = request.get_json(silent=True) or {}
    try:
        sku, nombre, unid_caja, peso_neto, tara = leer_datos_referencia(data)
    except (TypeError, ValueError, OverflowError):
        return jsonify({"success": False, "error": "Datos de referencia inválidos"}), 400
    producto = cat.agregar_referencia(sku, nombre, unid_caja, peso_neto, tara)
    return jsonify({"success": True, "producto": producto, "catalogo": cat.obtener_todos()})


@app.route("/api/catalogo/<sku>", methods=["PUT"])
def editar_referencia(sku):
    data = request.get_json(silent=True) or {}
    try:
        codigo, nombre, unid_caja, peso_neto, tara = leer_datos_referencia(data)
    except (TypeError, ValueError, OverflowError):
        return jsonify({"success": False, "error": "Datos de referencia inválidos"}), 400
    if codigo != sku.strip().upper():
        return jsonify({"success": False, "error": "No se puede cambiar el SKU desde la edición"}), 400
    producto = cat.actualizar_referencia(codigo, nombre, unid_caja, peso_neto, tara)
    if producto is None:
        return jsonify({"success": False, "error": "Referencia no encontrada"}), 404
    return jsonify({"success": True, "producto": producto, "catalogo": cat.obtener_todos()})


def leer_datos_embarque(data, embarque_id=None):
    if not isinstance(data, dict):
        raise ValueError("El documento recibido no es válido")
    fields = ("factura", "fecha", "empresa", "telefono", "direccion", "codigo_postal", "ciudad_pais")
    limits = {"factura": 80, "fecha": 30, "empresa": 250, "telefono": 80,
              "direccion": 250, "codigo_postal": 40, "ciudad_pais": 120}
    embarque = {key: str(data.get(key, "")).strip() for key in fields}
    if not embarque["factura"] or not embarque["empresa"]:
        raise ValueError("La factura y el cliente son obligatorios")
    if any(len(embarque[key]) > limits[key] for key in fields):
        raise ValueError("Uno de los datos del documento supera el largo permitido")
    items = data.get("items")
    if not isinstance(items, list) or not items or len(items) > 1000:
        raise ValueError("Agrega entre 1 y 1000 referencias al documento")
    catalogo_actual = cat.obtener_todos()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Hay una referencia inválida")
        sku = str(item.get("sku", "")).strip().upper()
        if sku not in catalogo_actual:
            raise ValueError(f"El SKU {sku or '(vacío)'} no existe en el catálogo")
        try:
            unidades = int(item.get("unidades", 0))
            peso_extra = float(item.get("peso_extra", 0) or 0)
            if unidades <= 0 or not math.isfinite(peso_extra) or peso_extra < 0:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            raise ValueError("Unidades o peso extra inválidos")
        item["sku"] = sku
        item["unidades"] = unidades
        item["peso_extra"] = peso_extra
        if len(str(item.get("lote", ""))) > 100 or len(str(item.get("po", ""))) > 100:
            raise ValueError("El lote o la orden superan el largo permitido")
        if len(str(item.get("medidas", ""))) > 100 or len(str(item.get("tipo_empaque", "Pallet"))) > 40:
            raise ValueError("Las medidas o el tipo de empaque superan el largo permitido")
        item["nombre"] = str(item.get("nombre") or catalogo_actual[sku]["nombre"])[:250]
    embarque["id"] = embarque_id or uuid.uuid4().hex
    return embarque, items


@app.route("/api/embarques", methods=["GET", "POST"])
def listar_o_guardar_embarques():
    if request.method == "GET":
        return jsonify(cat.obtener_embarques())
    data = request.get_json(silent=True) or {}
    try:
        embarque, items = leer_datos_embarque(data)
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    return jsonify({"success": True, "embarque": cat.guardar_embarque(embarque, items)}), 201


@app.route("/api/embarques/<embarque_id>", methods=["GET", "PUT"])
def obtener_o_actualizar_embarque(embarque_id):
    if request.method == "GET":
        embarque = cat.obtener_embarque(embarque_id)
        if embarque is None:
            return jsonify({"error": "Documento no encontrado"}), 404
        return jsonify(embarque)
    if cat.obtener_embarque(embarque_id) is None:
        return jsonify({"success": False, "error": "Documento no encontrado"}), 404
    data = request.get_json(silent=True) or {}
    try:
        embarque, items = leer_datos_embarque(data, embarque_id)
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    return jsonify({"success": True, "embarque": cat.guardar_embarque(embarque, items)})


@app.route("/api/calcular", methods=["POST"])
def calcular():
    data = request.get_json(silent=True) or {}
    raw_items = data.get("items", [])
    if not isinstance(raw_items, list) or len(raw_items) > 1000:
        return jsonify({"error": "La lista de referencias no es válida"}), 400

    items_calculados = []
    catalogo_actual = cat.obtener_todos()
    tot_unidades = tot_cajas = 0
    tot_peso_neto = tot_peso_bruto_cajas = tot_extra = 0.0
    pallets = set()
    for item in raw_items:
        if not isinstance(item, dict):
            return jsonify({"error": "Referencia inválida"}), 400
        sku = str(item.get("sku", "")).strip().upper()
        p = catalogo_actual.get(sku)
        if not p:
            return jsonify({"error": f"El SKU {sku or '(vacío)'} no existe en el catálogo"}), 400
        try:
            unidades = int(item.get("unidades", 0))
            extra = float(item.get("peso_extra", 0) or 0)
            pallet_no = item.get("pallet_no", 1)
            if unidades < 0 or extra < 0:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            return jsonify({"error": "Unidades o peso extra inválidos"}), 400

        cajas = unidades // p["unid_caja"]
        neto = cajas * p["peso_caja_neto"]
        bruto_cajas = cajas * p["peso_caja_bruto"]
        tipo = str(item.get("tipo_empaque", "Pallet"))
        peso_estiba_item = 0.0
        if tipo == "Pallet":
            if pallet_no not in pallets:
                peso_estiba_item = 7.0
            pallets.add(pallet_no)
        tot_unidades += unidades
        tot_cajas += cajas
        tot_peso_neto += neto
        tot_peso_bruto_cajas += bruto_cajas
        tot_extra += extra
        items_calculados.append({
            "id": item.get("id"), "tipo_empaque": tipo, "pallet_no": pallet_no,
            "sku": sku, "nombre": p["nombre"], "descripcion": p["nombre"],
            "unidades": unidades, "cajas": cajas, "peso_neto": round(neto, 2),
            "peso_bruto": round(bruto_cajas + extra + peso_estiba_item, 2),
            "lote": item.get("lote", ""), "po": item.get("po", ""),
            "orden": item.get("po", ""), "expiry": item.get("expiry", ""),
            "vencimiento": item.get("expiry", ""), "medidas": item.get("medidas", ""),
            "peso_extra": round(extra, 2)
        })

    # La tara de estiba se contabiliza una vez por pallet, no por cada referencia.
    bruto = tot_peso_bruto_cajas + tot_extra + len(pallets) * 7.0
    return jsonify({"items": items_calculados, "totales": {
        "unidades": tot_unidades, "cajas": tot_cajas, "total_pallets": len(pallets),
        "peso_neto": round(tot_peso_neto, 2), "peso_bruto": round(bruto, 2),
        "tara_estibas": round(len(pallets) * 7.0, 2)
    }})


if __name__ == "__main__":
    from waitress import serve
    serve(app, host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
