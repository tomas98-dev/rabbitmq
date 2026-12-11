
import json
import sys
import uuid
import random
import pika

# ---- Configuracion de RabbitMQ ----
RABBIT_HOST = "localhost"
RABBIT_PORT = 5672
RABBIT_USER = "admin"
RABBIT_PASS = "admin"
QUEUE = "solicitudes_inscripcion"


def main():
    # Argumentos de linea de comandos (con valores por defecto)
    curso_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    codigo_estudiante = sys.argv[2] if len(sys.argv) > 2 else f"EST-{random.randint(1000, 9999)}"
    solicitud_id = sys.argv[3] if len(sys.argv) > 3 else str(uuid.uuid4())

    # Mensaje en formato JSON
    mensaje = {
        "solicitud_id": solicitud_id,
        "curso_id": curso_id,
        "codigo_estudiante": codigo_estudiante,
    }

    # Conexion a RabbitMQ
    credenciales = pika.PlainCredentials(RABBIT_USER, RABBIT_PASS)
    parametros = pika.ConnectionParameters(host=RABBIT_HOST, port=RABBIT_PORT, credentials=credenciales)
    conexion = pika.BlockingConnection(parametros)
    canal = conexion.channel()

    # Cola durable (sobrevive a reinicios del broker)
    canal.queue_declare(queue=QUEUE, durable=True)

    # Publicar el mensaje de forma persistente (delivery_mode=2)
    canal.basic_publish(
        exchange="",
        routing_key=QUEUE,
        body=json.dumps(mensaje),
        properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
    )

    print("[PRODUCTOR] Solicitud enviada a la cola '%s':" % QUEUE)
    print("            " + json.dumps(mensaje, ensure_ascii=False))

    conexion.close()


if __name__ == "__main__":
    main()
     
