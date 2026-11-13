from flask import Flask,flash, redirect, render_template, request, url_for

from flask_mysqldb import MySQL

from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config["TEMPLATES_AUTO_RELOAD"]=True

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'crud_pape'
app.secret_key = 'mysecretkey'

mysql = MySQL(app)

@app.route("/guardar", methods=["POST"])
def guardar():

    if request.method == "POST":

        nombre = request.form["nombre"]
        descripcion = request.form["descripcion"]
        precio = request.form["precio"]
        stock = request.form["stock"]

        con = mysql.connection.cursor()
        con.execute('INSERT INTO producto(nombre, descripcion, precio, stock) VALUES(%s,%s,%s,%s)', (nombre,descripcion,precio,stock))
        mysql.connection.commit()
        flash('el producto fue agregado correctamente')
        return redirect(url_for('index'))

@app.route("/")
def index():
    con = mysql.connection.cursor()
    con.execute('SELECT * FROM producto')
    conProds = con.fetchall()
    print(conProds)

    return render_template("index.html", listProd = conProds)


@app.route("/editar/<int:id>")
def editar(id):
    con = mysql.connection.cursor()
    con.execute('SELECT * FROM producto WHERE id = %s', (id,))
    producto = con.fetchone()
    if producto is None:
        flash('el producto no existe')
        return redirect(url_for('index'))
    return render_template("editar.html", producto=producto)


@app.route("/actualizar/<int:id>", methods=["POST"])
def actualizar(id):
    nombre = request.form["nombre"]
    descripcion = request.form["descripcion"]
    precio = request.form["precio"]
    stock = request.form["stock"]

    con = mysql.connection.cursor()
    con.execute('UPDATE producto SET nombre=%s, descripcion=%s, precio=%s, stock=%s WHERE id=%s',
                (nombre, descripcion, precio, stock, id))
    mysql.connection.commit()
    flash('el producto fue actualizado correctamente')
    return redirect(url_for('index'))


@app.route("/eliminar/<int:id>", methods=["POST"])
def eliminar(id):
    con = mysql.connection.cursor()
    con.execute('DELETE FROM producto WHERE id = %s', (id,))
    mysql.connection.commit()
    flash('el producto fue eliminado correctamente')
    return redirect(url_for('index'))






if __name__ == "__main__":
    app.run(port=5000)