from flask import Flask, render_template, request

app = Flask(__name__)

def calcular_bolivianos(monto, moneda):
    resultado = 0

    if moneda == "CLP":
        # Rangos para CLP
        if 1000 <= monto <= 49900:
            tasa = 12.00
        elif 50000 <= monto <= 99900:
            tasa = 12.30
        elif 100000 <= monto <= 999900:
            tasa = 12.60
        else:  # 1.000.000 o más
            tasa = 12.70

        resultado = monto * tasa
        # Descuento oculto
        resultado -= (monto / 100000) * 60

    elif moneda == "ARS":
        # Rangos para ARS
        if 1000 <= monto <= 49900:
            tasa = 7.70
        elif 50000 <= monto <= 99900:
            tasa = 8.00
        elif 100000 <= monto <= 999900:
            tasa = 8.10
        else:  # 1.000.000 o más
            tasa = 8.20

        resultado = monto * tasa
        # Descuento oculto
        resultado -= (monto / 100000) * 60

    # Redondear para que el cliente vea enteros
    return round(resultado)

@app.route("/", methods=["GET", "POST"])
def index():
    recibido = None
    if request.method == "POST":
        try:
            monto = float(request.form["monto"])
            moneda = request.form["moneda"]
            recibido = calcular_bolivianos(monto, moneda)
        except:
            recibido = "Error en el cálculo"
    return render_template("index.html", recibido=recibido)

if __name__ == "__main__":
    # Para Render y para correr local
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
