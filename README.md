# Procesamiento transaccional distribuido con RabbitMQ y PostgreSQL

Actividad Experiencial – Unidad 3. Implementación de un flujo de procesamiento distribuido para la
**inscripción a cursos electivos con cupos limitados**, usando **RabbitMQ** como middleware de
mensajería, **PostgreSQL** para la persistencia, **Python** para el productor y el consumidor, y
**Docker** para levantar los servicios.

## Caso

En una universidad, los estudiantes solicitan la inscripción a cursos electivos con cupos limitados.
Las solicitudes se envían mediante RabbitMQ y un consumidor verifica la disponibilidad del curso,
registra la inscripción y actualiza los cupos en PostgreSQL. Cada inscripción consume un único cupo.

## Arquitectura

```
                 publica (JSON,              entrega 1 msg
                  persistente)              (prefetch=1, ACK)
  Estudiante  →  Productor  ──────────►  RabbitMQ  ──────────►  Consumidor
                (productor.py)      cola durable            (consumidor.py)
                                 solicitudes_inscripcion            │
                                                                    │ transacción
                                                                    ▼
                                                             PostgreSQL
                                                        (cursos, inscripciones)
                                                        COMMIT / ROLLBACK

  [ Docker: PostgreSQL + RabbitMQ ]      [ Host (Python): productor + consumidor ]
```

- **Productor**: arma la solicitud en JSON y la publica en la cola (no espera respuesta).
- **RabbitMQ**: conserva el mensaje en una cola durable hasta que el consumidor lo procese y confirme (ACK).
- **Consumidor**: valida los datos, verifica idempotencia (UUID), bloquea la fila del curso con
  `SELECT ... FOR UPDATE` y ejecuta la transacción.
- **PostgreSQL**: garantiza la atomicidad con `COMMIT` / `ROLLBACK`.

## Requisitos

- Docker Desktop
- Python 3.10+
- Dependencias de Python (ver `requirements.txt`): `pika`, `psycopg2-binary`

## Puesta en marcha

```bash
# 1) Levantar los servicios (PostgreSQL + RabbitMQ)
docker compose up -d
docker ps

# 2) Instalar dependencias de Python
python -m pip install -r requirements.txt

# 3) Ejecutar el consumidor (Terminal 1)
python consumidor.py

# 4) Enviar una solicitud (Terminal 2)
python productor.py 1 EST-2024-001
```

- **PostgreSQL**: `localhost:5432` · BD `universidad` · usuario `cursos_user` / `cursos_pass`
- **RabbitMQ (UI)**: http://localhost:15672 · usuario `admin` / `admin`

## Uso del productor

```bash
python productor.py [curso_id] [codigo_estudiante] [uuid]
```

- `curso_id`: id del curso (por defecto `1`).
- `codigo_estudiante`: código del estudiante (por defecto `EST-####` aleatorio).
- `uuid`: identificador de la solicitud (por defecto se genera uno nuevo). Reutilízalo para probar
  la **idempotencia**.

## Escenarios de prueba

| # | Escenario | Comando | Resultado esperado |
|---|-----------|---------|--------------------|
| 1 | COMMIT | `python productor.py 1 EST-2024-001` | Inscripción registrada; cupos del curso 1: 3 → 2 |
| 2 | ROLLBACK (sin cupos) | `python productor.py 3 EST-2024-002` | Rechazo por regla de negocio; curso 3 sigue en 0 |
| 3 | Asincronía | detener consumidor, enviar 2 solicitudes, reiniciar | Los 2 mensajes esperan en la cola (Ready) y se procesan al volver |
| 4 | Idempotencia | enviar 2 veces el **mismo UUID** | La 2.ª vez: `[DUPLICADO]`, sin nueva inscripción |

## Datos iniciales (`init.sql`)

| id | nombre | cupos |
|----|--------|-------|
| 1 | Compiladores y Lenguajes Formales | 3 |
| 2 | Redes de Computadoras | 2 |
| 3 | Sistemas Operativos | 0 |

> El curso 3 inicia sin cupos para probar el escenario de ROLLBACK.

## Estructura del repositorio

```
.
├── docker-compose.yml   # Servicios PostgreSQL y RabbitMQ
├── init.sql             # Crea tablas cursos e inscripciones y carga datos
├── productor.py         # Publica solicitudes de inscripción en RabbitMQ
├── consumidor.py        # Procesa las solicitudes de forma transaccional
├── requirements.txt     # Dependencias de Python
└── README.md
```

## Reiniciar el entorno desde cero

```bash
docker compose down -v   # elimina contenedores y el volumen de datos
docker compose up -d     # vuelve a cargar init.sql con los datos iniciales
```
