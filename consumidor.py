
import json
import pika
import psycopg2

# ---- Configuracion de RabbitMQ ----
RABBIT_HOST = "localhost"
RABBIT_PORT = 5672
RABBIT_USER = "admin"
RABBIT_PASS = "admin"
QUEUE = "solicitudes_inscripcion"

# ---- Configuracion de PostgreSQL ----
PG = dict(host="localhost", port=5432, dbname="universidad",
          user="cursos_user", password="cursos_pass")


def procesar_solicitud(conn, mensaje):
    """Procesa una solicitud dentro de una transaccion. Devuelve True si el
    mensaje queda gestionado (ACK) o False si fue un fallo tecnico (NACK)."""
    solicitud_id = mensaje["solicitud_id"]
    curso_id = mensaje["curso_id"]
    codigo = mensaje["codigo_estudiante"]

    with conn.cursor() as cur:
        
        cur.execute("SELECT 1 FROM inscripciones WHERE id = %s", (solicitud_id,))
        if cur.fetchone():
            conn.rollback()
            print("[DUPLICADO] La solicitud %s ya estaba registrada. No se repite." % solicitud_id)
            return True

        cur.execute("SELECT nombre, cupos_disponibles FROM cursos WHERE id = %s FOR UPDATE", (curso_id,))
        fila = cur.fetchone()
        if fila is None:
            conn.rollback()
            print("[RECHAZO] El curso id=%s no existe. ROLLBACK." % curso_id)
            return True

        nombre, cupos = fila

        if cupos > 0:
            cur.execute("UPDATE cursos SET cupos_disponibles = cupos_disponibles - 1 WHERE id = %s", (curso_id,))
            cur.execute(
                "INSERT INTO inscripciones (id, curso_id, codigo_estudiante) VALUES (%s, %s, %s)",
                (solicitud_id, curso_id, codigo),
            )
            conn.commit()
            print("[OK/COMMIT] Inscripcion registrada: estudiante %s -> curso '%s'. Cupos: %d -> %d"
                  % (codigo, nombre, cupos, cupos - 1))
        else:
            conn.rollback()
            print("[SIN CUPOS/ROLLBACK] Curso '%s' sin cupos. No se inscribe a %s. Cupos siguen en %d."
                  % (nombre, codigo, cupos))
        return True


def callback(ch, method, properties, body):
    print("\n[CONSUMIDOR] Mensaje recibido: %s" % body.decode("utf-8"))

    # Validacion de datos del mensaje (rechazo definitivo si viene mal)
    try:
        mensaje = json.loads(body)
        for campo in ("solicitud_id", "curso_id", "codigo_estudiante"):
            if campo not in mensaje:
                raise ValueError("falta el campo '%s'" % campo)
    except (ValueError, json.JSONDecodeError) as e:
        print("[DESCARTADO] Mensaje invalido (%s). No se reencola." % e)
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        return

    # Procesamiento transaccional
    conn = callback.conn
    try:
        procesar_solicitud(conn, mensaje)
        ch.basic_ack(delivery_tag=method.delivery_tag)  # ACK: gestionado
    except psycopg2.Error as e:
        # Fallo tecnico recuperable -> deshacer y reencolar para reintentar
        try:
            conn.rollback()
        except Exception:
            pass
        print("[FALLO TECNICO] %s. Se reencola el mensaje para reintentar." % str(e).strip())
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)


def main():
    # Conexion persistente a PostgreSQL
    conn = psycopg2.connect(**PG)
    callback.conn = conn

    # Conexion a RabbitMQ
    credenciales = pika.PlainCredentials(RABBIT_USER, RABBIT_PASS)
    parametros = pika.ConnectionParameters(host=RABBIT_HOST, port=RABBIT_PORT, credentials=credenciales)
    conexion = pika.BlockingConnection(parametros)
    canal = conexion.channel()
    canal.queue_declare(queue=QUEUE, durable=True)

    # Un mensaje a la vez (reparto justo)
    canal.basic_qos(prefetch_count=1)
    canal.basic_consume(queue=QUEUE, on_message_callback=callback)

    print("[CONSUMIDOR] Esperando solicitudes en la cola '%s'. Ctrl+C para salir." % QUEUE)
    try:
        canal.start_consuming()
    except KeyboardInterrupt:
        print("\n[CONSUMIDOR] Detenido por el usuario.")
        canal.stop_consuming()
    finally:
        conexion.close()
        conn.close()


if __name__ == "__main__":
    main()
 