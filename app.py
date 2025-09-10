import os
from flask import Flask, request, render_template_string

app = Flask(__name__)

# --- CONFIGURACIÓN FIJA ---
CLP_USDT = 0.00103
USDT_BOB = 12.33
BLOQUE_CLP = 100000
MARGEN_POR_BLOQUE = 60

def calcular_monto_cliente(monto_clp):
    usdt = monto_clp * CLP_USDT
    monto_bruto = usdt * USDT_BOB
    margen_oculto = (monto_clp / BLOQUE_CLP) * MARGEN_POR_BLOQUE
    monto_neto_cliente = monto_bruto - margen_oculto
    return round(monto_neto_cliente, 2)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Envíos Flash</title>
    <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;700&display=swap" rel="stylesheet">
    <style>
        /* Fondo animado Bolivia + Chile */
        body {
            margin: 0;
            padding: 0;
            font-family: 'Roboto', sans-serif;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            overflow: hidden;
            background: linear-gradient(180deg,
                /* Bolivia */ #d52b1e 33%, #ffcd00 33% 66%, #006233 66%,
                /* Chile */ #d52b1e 33%, #ffffff 33% 66%, #0039a6 66%
            );
            background-size: 200% 300%;
            animation: moveFlags 6s linear infinite;
        }

        @keyframes moveFlags {
            0% {background-position: 0 0;}
            50% {background-position: -50% 50%;}
            100% {background-position: 0 0;}
        }

        /* Tarjeta de calculadora */
        .card {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            padding: 40px 50px;
            width: 350px;
            text-align: center;
            box-shadow: 0 15px 30px rgba(0,0,0,0.2);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }

        .card:hover {
            transform: translateY(-10px);
            box-shadow: 0 25px 50px rgba(0,0,0,0.3);
        }

        h1 {
            color: #333;
            font-size: 26px;
            margin-bottom: 20px;
        }

        p {font-size: 20px; color: #555; margin: 15px 0;}
        input[type=number] {
            width: 80%;
            padding: 10px;
            margin-top: 10px;
            border-radius: 10px;
            border: 1px solid #ccc;
            font-size: 16px;
        }
        button {
            margin-top: 20px;
            padding: 12px 25px;
            font-size: 16px;
            border-radius: 10px;
            border: none;
            background: linear-gradient(to right, #ffb347, #ffcc33);
            color: #fff;
            font-weight: bold;
            cursor: pointer;
            transition: background 0.3s ease;
        }
        button:hover {
            background: linear-gradient(to right, #ffcc33, #ffb347);
        }

        .result {
            margin-top: 25px;
            padding: 15px;
            background: #f7f7f7;
            border-radius: 15px;
            box-shadow: inset 0 2px 5px rgba(0,0,0,0.1);
        }

        .result span {
            font-weight: bold;
            color: #333;
        }

        /* Responsividad */
        @media (max-width: 400px) {
            .card {
                width: 90%;
                padding: 30px 20px;
            }
        }
    </style>
</head>
<body>
    <div class="card">
        <h1>Envíos Flash 🇨🇱💵🇧🇴</h1>
        <form method="get" action="/">
            <input type="number" name="monto" placeholder="Ingresa CLP" required value="{{ monto_clp }}">
            <br>
            <button type="submit">Calcular</button>
        </form>
        {% if monto_a_recibir %}
        <div class="result">
            <p>📤 Monto enviado: <span>{{ monto_clp }}</span> CLP</p>
            <p>📥 Monto a recibir: <span>{{ monto_a_recibir }}</span> Bs</p>
        </div>
        {% endif %}
    </div>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def cotizar():
    monto_clp = request.args.get("monto", "")
    monto_a_recibir = None
    if monto_clp:
        try:
            monto_clp_int = int(float(monto_clp))
            monto_a_recibir = calcular_monto_cliente(monto_clp_int)
            monto_clp = monto_clp_int
        except:
            monto_clp = ""
    return render_template_string(HTML_TEMPLATE, monto_clp=monto_clp, monto_a_recibir=monto_a_recibir)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)