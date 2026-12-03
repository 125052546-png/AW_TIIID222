#Importamos la libreria de flask
from flask import Flask, abort, redirect, render_template, request, session, url_for, flash

#Importar la librería de MYSQL para Flask
from flask_mysqldb import MySQL
import MySQLdb

#Importamos librerías para generar un hash y para comprobar que el hash coincida con la contraseña
from werkzeug.security import generate_password_hash, check_password_hash

#Creamos unas instancia del proyecto
app = Flask(__name__)

#Permite cargar las vistas cuando se modifican
app.config["TEMPLATES_AUTO_RELOAD"]=True

#Configuracion de la conexion
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'db_flask'
app.secret_key = 'mysecretkey'

mysql = MySQL(app)


def es_administrador():
    return session.get("rol") == "administrador"


def obtener_roles(cursor):
    cursor.execute("SELECT id_rd, nombre FROM roles ORDER BY id_rd")
    return cursor.fetchall()


#Creamos nuestra ruta de registro
@app.route("/")
def home():
    return render_template("login.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        correo = request.form["correo"]
        password = request.form["password"]

        cursor = mysql.connection.cursor()

        sql = """
            SELECT
            usuarios.id,
            usuarios.nombre,
            usuarios.apellido_p,
            usuarios.apellido_m,
            usuarios.correo,
            usuarios.password_hash,
            roles.nombre
            FROM usuarios
            INNER JOIN roles
            ON usuarios.id_rol = roles.id_rd
            WHERE usuarios.correo = %s
"""

        cursor.execute(sql,(correo,))

        usuario = cursor.fetchone()

        cursor.close()

        if usuario and check_password_hash(usuario[5], password):
            session["id_usuario"] = usuario[0]

            session["nombre"] = usuario[1]
            session["rol"] = usuario[6]

            if session["rol"] == "administrador":
                return redirect(url_for("admin"))

            return redirect(url_for("usuario"))

    return render_template("login.html")

@app.route("/registro", methods=["GET", "POST"])
def registro():

    if request.method == "POST":

        nombre = request.form["nombre"]
        apellido_p = request.form["apellido_p"]
        apellido_m = request.form["apellido_m"]
        correo = request.form["correo"]
        password = request.form["password"]
        id_rol_form = request.form.get("id_rol", "")

        con = mysql.connection.cursor()

        # Comprobar si el correo ya existe
        con.execute(
            "SELECT id FROM usuarios WHERE correo = %s",
            (correo,)
        )

        if con.fetchone():
            con.close()
            flash("El correo ya está registrado")

            if es_administrador():
                return redirect(url_for("admin"))

            return redirect(url_for("registro"))

        # Validar que el rol seleccionado exista en la base de datos
        con.execute(
            "SELECT id_rd FROM roles WHERE id_rd = %s",
            (id_rol_form,)
        )
        rol = con.fetchone()

        if not rol:
            con.close()
            flash("Selecciona un rol válido")
            return redirect(url_for("registro"))

        id_rol = rol[0]

        # Generar hash de contraseña
        password_hash = generate_password_hash(password)

        # Insertar usuario
        con.execute("""
            INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            nombre,
            apellido_p,
            apellido_m,
            correo,
            password_hash,
            id_rol
        ))

        mysql.connection.commit()
        con.close()

        flash("El usuario fue agregado correctamente")

        if es_administrador():
            return redirect(url_for("admin"))

        return redirect(url_for("login"))

    es_admin = es_administrador()
    cursor = mysql.connection.cursor()
    roles = obtener_roles(cursor)
    cursor.close()

    return render_template("registro.html", es_admin=es_admin, roles=roles)

@app.route("/admin")
def admin():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if not es_administrador():
        abort(403)

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT usuarios.id, usuarios.nombre, usuarios.apellido_p,
               usuarios.apellido_m, usuarios.correo, roles.nombre
        FROM usuarios
        INNER JOIN roles ON usuarios.id_rol = roles.id_rd
        ORDER BY usuarios.id
    """)
    usuarios = cursor.fetchall()
    cursor.close()

    return render_template("administrador.html", usuarios=usuarios)


@app.route("/admin/usuarios/<int:id_usuario>/editar", methods=["GET", "POST"])
def editar_usuario(id_usuario):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if not es_administrador():
        abort(403)

    cursor = mysql.connection.cursor()

    if request.method == "POST":
        nombre = request.form["nombre"].strip()
        apellido_p = request.form["apellido_p"].strip()
        apellido_m = request.form["apellido_m"].strip()
        correo = request.form["correo"].strip()
        id_rol = request.form.get("id_rol", "")
        password = request.form.get("password", "")

        cursor.execute("SELECT id FROM usuarios WHERE id = %s", (id_usuario,))
        if not cursor.fetchone():
            cursor.close()
            abort(404)

        cursor.execute(
            "SELECT id FROM usuarios WHERE correo = %s AND id <> %s",
            (correo, id_usuario)
        )
        if cursor.fetchone():
            cursor.close()
            flash("Ese correo ya está registrado")
            return redirect(url_for("editar_usuario", id_usuario=id_usuario))

        cursor.execute("SELECT id_rd FROM roles WHERE id_rd = %s", (id_rol,))
        rol = cursor.fetchone()
        if not rol:
            cursor.close()
            flash("Selecciona un rol válido")
            return redirect(url_for("editar_usuario", id_usuario=id_usuario))

        if password:
            password_hash = generate_password_hash(password)
            cursor.execute("""
                UPDATE usuarios
                SET nombre = %s, apellido_p = %s, apellido_m = %s,
                    correo = %s, id_rol = %s, password_hash = %s
                WHERE id = %s
            """, (nombre, apellido_p, apellido_m, correo, rol[0], password_hash, id_usuario))
        else:
            cursor.execute("""
                UPDATE usuarios
                SET nombre = %s, apellido_p = %s, apellido_m = %s,
                    correo = %s, id_rol = %s
                WHERE id = %s
            """, (nombre, apellido_p, apellido_m, correo, rol[0], id_usuario))

        mysql.connection.commit()
        cursor.close()
        flash("Los datos del usuario fueron actualizados")
        return redirect(url_for("admin"))

    cursor.execute("""
        SELECT id, nombre, apellido_p, apellido_m, correo, id_rol
        FROM usuarios
        WHERE id = %s
    """, (id_usuario,))
    usuario = cursor.fetchone()
    if not usuario:
        cursor.close()
        abort(404)

    roles = obtener_roles(cursor)
    cursor.close()
    return render_template("editar_usuario.html", usuario=usuario, roles=roles)


@app.route("/admin/usuarios/<int:id_usuario>/eliminar", methods=["POST"])
def eliminar_usuario(id_usuario):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if not es_administrador():
        abort(403)

    cursor = mysql.connection.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id = %s", (id_usuario,))
    eliminado = cursor.rowcount > 0
    mysql.connection.commit()
    cursor.close()

    if eliminado:
        flash("El usuario fue eliminado")
    else:
        flash("No se encontró ese usuario")
    return redirect(url_for("admin"))


@app.route("/usuario")
def usuario():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "usuario":
        return "Acceso denegado"

    return redirect(url_for("productos_examen2do"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


def usuario_autorizado():
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    if session.get("rol") != "usuario":
        abort(403)
    return None


def conectar_db_productos():
    return MySQLdb.connect(
        host=app.config["MYSQL_HOST"],
        user=app.config["MYSQL_USER"],
        passwd=app.config["MYSQL_PASSWORD"],
        db="crud_pape",
    )


@app.route("/usuario/examen2do")
def productos_examen2do():
    respuesta = usuario_autorizado()
    if respuesta:
        return respuesta

    conexion = conectar_db_productos()
    cursor = conexion.cursor()
    cursor.execute("SELECT * FROM producto")
    productos = cursor.fetchall()
    cursor.close()
    conexion.close()
    return render_template("examen2do_index.html", listProd=productos)


@app.route("/usuario/examen2do/guardar", methods=["POST"])
def guardar_producto_examen2do():
    respuesta = usuario_autorizado()
    if respuesta:
        return respuesta

    producto = (
        request.form["nombre"],
        request.form["descripcion"],
        request.form["precio"],
        request.form["stock"],
    )
    conexion = conectar_db_productos()
    cursor = conexion.cursor()
    cursor.execute(
        "INSERT INTO producto (nombre, descripcion, precio, stock) VALUES (%s, %s, %s, %s)",
        producto,
    )
    conexion.commit()
    cursor.close()
    conexion.close()
    flash("El producto fue agregado correctamente")
    return redirect(url_for("productos_examen2do"))


@app.route("/usuario/examen2do/editar/<int:id_producto>")
def editar_producto_examen2do(id_producto):
    respuesta = usuario_autorizado()
    if respuesta:
        return respuesta

    conexion = conectar_db_productos()
    cursor = conexion.cursor()
    cursor.execute("SELECT * FROM producto WHERE id = %s", (id_producto,))
    producto = cursor.fetchone()
    cursor.close()
    conexion.close()
    if producto is None:
        flash("El producto no existe")
        return redirect(url_for("productos_examen2do"))
    return render_template("examen2do_editar.html", producto=producto)


@app.route("/usuario/examen2do/actualizar/<int:id_producto>", methods=["POST"])
def actualizar_producto_examen2do(id_producto):
    respuesta = usuario_autorizado()
    if respuesta:
        return respuesta

    producto = (
        request.form["nombre"],
        request.form["descripcion"],
        request.form["precio"],
        request.form["stock"],
        id_producto,
    )
    conexion = conectar_db_productos()
    cursor = conexion.cursor()
    cursor.execute(
        "UPDATE producto SET nombre = %s, descripcion = %s, precio = %s, stock = %s WHERE id = %s",
        producto,
    )
    conexion.commit()
    cursor.close()
    conexion.close()
    flash("El producto fue actualizado correctamente")
    return redirect(url_for("productos_examen2do"))


@app.route(
    "/usuario/examen2do/eliminar/<int:id_producto>",
    methods=["POST"],
)
def eliminar_producto_examen2do(id_producto):
    respuesta = usuario_autorizado()
    if respuesta:
        return respuesta

    conexion = conectar_db_productos()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM producto WHERE id = %s", (id_producto,))
    eliminado = cursor.rowcount > 0
    conexion.commit()
    cursor.close()
    conexion.close()
    flash(
        "El producto fue eliminado correctamente"
        if eliminado else "El producto no existe"
    )
    return redirect(url_for("productos_examen2do"))


#Ejecutar el proyecto en el puerto 5000
if __name__ == "__main__":
    app.run(port=5000)