import os
import datetime
import qrcode
from flask import Flask, request, render_template_string, send_file
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

app = Flask(__name__)

# --- CONFIGURACIÓN MANUAL ---
# Chile
CLP_USDT = 0.00103
USDT_BOB_CLP = 12.33
BLOQUE_CLP = 100000
MARGEN_CLP = 60

# Argentina
ARS_USDT = 0.000699      # ejemplo: 100000 ARS -> 69.90 USD
USDT_BOB_ARS = 12.38
BLOQUE_ARS = 100000
MARGEN_ARS = 60

CURRENCY_NAMES = {
    "CLP": "Pesos Chilenos (CLP)",
    "ARS": "Pesos Argentinos (ARS)"
}

WHATSAPP_LINK_FIXED = "https://wa.me/56984428001?text=Hola,%20quiero%20cotizar%20un%20env%C3%ADo%20con%20Envíos%20Flash"


def calcular_monto_cliente(monto, moneda):
    if moneda == "CLP":
        usdt = monto * CLP_USDT
        monto_bruto = usdt * USDT_BOB_CLP
        margen_oculto = (monto / BLOQUE_CLP) * MARGEN_CLP
    elif moneda == "ARS":
        usdt = monto * ARS_USDT
        monto_bruto = usdt * USDT_BOB_ARS
        margen_oculto = (monto / BLOQUE_ARS) * MARGEN_ARS
    else:
        return None
    monto_neto_cliente = monto_bruto - margen_oculto
    return int(round(monto_neto_cliente, 0))


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Envíos Flash</title>
    <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;700&display=swap" rel="stylesheet">
    <style>
        body { margin:0; padding:0; font-family:'Roboto',sans-serif;
               display:flex; justify-content:center; align-items:center;
               min-height:100vh; background: linear-gradient(135deg,#1e3c72,#2a5298); }
        .card { background:#fff; border-radius:20px; padding:30px; width:90%; max-width:420px;
               text-align:center; box-shadow:0 10px 25px rgba(0,0,0,0.2); margin:20px; }
        .logo { width:80px; margin-bottom:10px; }
        h1 { color:#1e3c72; font-size:24px; margin-bottom:12px; }
        .small-sub { color:#555; font-size:14px; margin-bottom:10px; }
        select, input[type=number] {
            width:100%; padding:16px; margin-top:12px; border-radius:12px; border:1px solid #ccc;
            font-size:18px; text-align:center;
        }
        label#monto-label { display:block; margin-top:10px; font-weight:600; color:#333; }
        button { margin-top:16px; padding:16px; font-size:18px; border-radius:12px; border:none;
                 background:linear-gradient(to right,#4facfe,#00f2fe); color:#fff; font-weight:700;
                 cursor:pointer; transition:background .25s ease; width:100%; }
        button:hover { background:linear-gradient(to right,#00f2fe,#4facfe); }
        .result { margin-top:20px; padding:18px; background:#f1f4f9; border-radius:14px;
                 box-shadow: inset 0 2px 8px rgba(0,0,0,0.05); }
        .result p { font-size:18px; color:#333; margin:8px 0; }
        .result .highlight { font-size:28px; font-weight:800; color:#1e3c72; margin-top:8px; }
        .whatsapp-float { position: fixed; bottom: 18px; right: 18px; background:#25D366; color:#fff;
                          border-radius:50%; width:60px; height:60px; display:flex; justify-content:center;
                          align-items:center; box-shadow:0 4px 10px rgba(0,0,0,0.3); transition:transform .15s ease; }
        .whatsapp-float:hover { transform:scale(1.08); }
        .whatsapp-float img { width:35px; height:35px; }
        .meta-small { font-size:13px; color:#666; margin-top:6px; }
    </style>
</head>
<body>
    <div class="card">
        <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/6/62/Dollar_sign_icon.png/600px-Dollar_sign_icon.png" class="logo" alt="Logo">
        <h1>Envíos Flash 💸</h1>
        <div class="small-sub">Calcula cuánto recibirá tu contacto en Bolivia</div>

        <form method="get" action="/">
            <select id="moneda" name="moneda" required>
                <option value="CLP" {% if moneda=='CLP' %}selected{% endif %}>Pesos Chilenos (CLP)</option>
                <option value="ARS" {% if moneda=='ARS' %}selected{% endif %}>Pesos Argentinos (ARS)</option>
            </select>

            <label id="monto-label" for="monto">Ingresa el monto a enviar</label>
            <input id="monto" type="number" name="monto" placeholder="Ej: 100000" required value="{{ monto }}">

            <button type="submit">Calcular</button>
        </form>

        {% if monto_a_recibir is not none %}
        <div class="result">
            <p>📤 Monto enviado: <strong>{{ monto }}</strong> {{ currency_full }}</p>
            <p class="highlight">📥 Recibirás: {{ monto_a_recibir }} Bs</p>
            <form method="get" action="/comprobante" style="margin-top:12px;">
                <input type="hidden" name="moneda" value="{{ moneda }}">
                <input type="hidden" name="monto" value="{{ monto }}">
                <input type="hidden" name="monto_a_recibir" value="{{ monto_a_recibir }}">
                <button type="submit">Descargar comprobante 📄</button>
            </form>
            <div class="meta-small">Tasas y márgenes configurables en el servidor</div>
        </div>
        {% endif %}
    </div>

    <a class="whatsapp-float" target="_blank" href="{{ whatsapp_fixed }}">
        <img src="https://upload.wikimedia.org/wikipedia/commons/6/6b/WhatsApp.svg" alt="WhatsApp">
    </a>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def cotizar():
    monto = request.args.get("monto", "")
    moneda = request.args.get("moneda", "CLP")
    monto_a_recibir = None
    if monto:
        try:
            monto_int = int(float(monto))
            monto_a_recibir = calcular_monto_cliente(monto_int, moneda)
            monto = monto_int
        except:
            monto = ""
    currency_full = CURRENCY_NAMES.get(moneda, moneda)
    return render_template_string(
        HTML_TEMPLATE,
        monto=monto,
        moneda=moneda,
        monto_a_recibir=monto_a_recibir,
        currency_full=currency_full,
        whatsapp_fixed=WHATSAPP_LINK_FIXED
    )


@app.route("/comprobante", methods=["GET"])
def comprobante():
    moneda = request.args.get("moneda", "CLP")
    monto = request.args.get("monto", "0")
    monto_a_recibir = request.args.get("monto_a_recibir", "0")
    fecha = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    currency_full = CURRENCY_NAMES.get(moneda, moneda)

    whatsapp_link = WHATSAPP_LINK_FIXED
    qr_text = f"Envíos Flash - {monto} {currency_full} -> {monto_a_recibir} Bs\\nContacto: {whatsapp_link}"
    qr = qrcode.make(qr_text)
    qr_filename = "qr.png"
    qr.save(qr_filename)

    filename = "comprobante.pdf"
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width/2, height - 100, "Envíos Flash 💸")
    c.setFont("Helvetica", 12)
    c.drawCentredString(width/2, height - 130, "Comprobante de Cotización")

    c.setFont("Helvetica", 11)
    c.drawString(100, height - 180, f"Fecha: {fecha}")
    c.drawString(100, height - 210, f"Monto enviado: {monto} {currency_full}")
    c.drawString(100, height - 240, f"Monto a recibir: {monto_a_recibir} Bs")

    qr_img = ImageReader(qr_filename)
    c.drawImage(qr_img, width - 200, height - 300, 100, 100)

    c.line(100, height - 260, 400, height - 260)
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(100, height - 280, "Este comprobante es solo informativo, no reemplaza el recibo oficial.")

    c.save()

    return send_file(filename, as_attachment=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

