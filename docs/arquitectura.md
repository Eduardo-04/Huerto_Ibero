# Arquitectura de Software y Persistencia Flexible

Este documento detalla la estructura lógica de los componentes de **Delfín Smart-Grow**, justifica las decisiones técnicas del diseño de su arquitectura y describe cómo lograr una persistencia híbrida y flexible capaz de adaptarse a múltiples fuentes de datos y almacenamiento.

---

## 1. Descripción Detallada de los Módulos del Prototipo

El sistema se compone de cuatro servicios modulares independientes que interactúan de forma asíncrona a través de un bus de eventos (MQTT) y un repositorio común de datos (base de datos relacional y sistema de archivos/storage):

```text
                               ┌─────────────────┐
                               │   Broker MQTT   │
                               └────────┬────────┘
                                        ▲
             ┌──────────────────────────┼─────────────────────────┐
             ▼                          ▼                         ▼
   ┌──────────────────┐       ┌──────────────────┐      ┌──────────────────┐
   │ IngestionService │       │  VisionService   │      │    RuleEngine    │
   └────────┬─────────┘       └────────┬─────────┘      └────────┬─────────┘
            │                          │                         │
     (Telemetría IoT)             (Imágenes)             (Alertas/Eventos)
            │                          │                         │
            ▼                          ▼                         ▼
   ┌───────────────────────────────────────────────────────────────────────┐
   │                       Capa de Persistencia                            │
   │   ┌──────────────────────────┐         ┌──────────────────────────┐   │
   │   │  Base de Datos (SQLite)  │         │  Storage Local (Evid.)   │   │
   │   └────────────▲─────────────┘         └────────────▲─────────────┘   │
   └────────────────┼────────────────────────────────────┼─────────────────┘
                    │                                    │
                    │         ┌────────────────┐         │
                    └─────────┤   BotService   │─────────┘
                              └────────┬───────┘
                                       ▲
                                       │ (HTTPS)
                                       ▼
                              ┌────────────────┐
                              │ Telegram Cloud │
                              └────────────────┘
```

### A. Servicio de Ingesta (`ingestion-service`)
*   **Responsabilidad:** Leer los sensores físicos (o emular su lectura en la maqueta), formatear la información en JSON y publicarla en el broker MQTT.
*   **Topics de Publicación:** 
    *   `iot/sensores/temperatura_humedad`: Envía temperatura (°C) y humedad relativa (%) del ambiente.
    *   `iot/sensores/humedad_suelo`: Envía el porcentaje de humedad del suelo (0-100%).
*   **Comportamiento en la Maqueta:** Un script en bucle con retraso configurable que lee de pines GPIO (o simula datos dentro de rangos normales con picos anómalos programados para forzar alertas).

### B. Servicio de Visión Artificial (`vision-service`)
*   **Responsabilidad:** Procesar el flujo de la cámara RGB convencional para detectar plagas o patógenos foliares.
*   **Disparadores:**
    *   **Periódico:** Toma una foto cada $N$ horas para análisis preventivo.
    *   **Event-Driven:** Recibe un comando de captura manual solicitado por el usuario a través del bot.
*   **Flujo:** Captura la imagen de la cámara $\rightarrow$ Inferencia con el modelo de visión local $\rightarrow$ Almacenamiento local de la imagen de evidencia (con recuadros delimitadores del patógeno detectado si aplica) $\rightarrow$ Publicación en el topic `iot/vision/alerta` (con ruta física del archivo y porcentaje de confianza).

### C. Motor de Reglas (`rule-engine`)
*   **Responsabilidad:** Actuar como el núcleo lógico analítico y supervisor del sistema.
*   **Mecanismo:** Se suscribe a todos los topics bajo el patrón `iot/#`. Al recibir una telemetría, evalúa los umbrales configurados (ej. humedad de suelo < 30%).
*   **Persistencia:** Guarda las telemetrías crudas y los eventos de alerta en la base de datos centralizada.
*   **Acción de Alerta:** Si se rompe una regla o se recibe una alerta de plaga desde el `vision-service`, invoca de manera asíncrona un webhook o publica en un topic específico para que el `bot-service` envíe la notificación de inmediato.

### D. Servicio de Bot conversacional (`bot-service`)
*   **Responsabilidad:** Gestionar la interacción conversacional bidireccional (Pull/Push) con el usuario final.
*   **Flujo Pull:** Recibe solicitudes del usuario desde Telegram (ej: `/estado`), realiza una consulta de los últimos registros a la Base de Datos y responde con un mensaje formateado en Markdown.
*   **Flujo Push:** Corre un cliente o webhook a la espera de peticiones de alerta emitidas por el `rule-engine`. Al recibir un evento de alerta, extrae el identificador de chat registrado (`chat_id`), compone el mensaje de advertencia y envía la foto de evidencia guardada en el storage usando la API asíncrona de Telegram.

---

## 2. Persistencia de Datos Flexible (Arquitectura Híbrida)

Una de las premisas más importantes del diseño es que **el prototipo no debe comprometer la ubicación final de los datos**. Para lograr esto, se implementa una arquitectura híbrida desacoplada mediante el uso del **Patrón Repositorio (Repository Pattern)** y un bus de eventos centralizado:

```text
                     ┌──────────────────────────────────┐
                     │         Servicio Cliente         │
                     └────────────────┬─────────────────┘
                                      │
                                      ▼
                     ┌──────────────────────────────────┐
                     │     Interface de Repositorio     │
                     └────────────────┬─────────────────┘
                                      │
             ┌────────────────────────┼────────────────────────┐
             ▼                        ▼                        ▼
┌─────────────────────────┐ ┌───────────────────┐  ┌───────────────────────┐
│     Adaptador Local     │ │ Adaptador Cloud   │  │ Adaptador Proveedor   │
│ (SQLite / File System)  │ │ (RDS PostgreSQL)  │  │   (API IoT Cloud)     │
└─────────────────────────┘ └───────────────────┘  └───────────────────────┘
```

### Estructura de Datos Híbrida
1.  **Datos en la Nube del Proveedor (Lecturas IoT):** Muchos sensores comerciales envían datos directamente a nubes propietarias (ej. Tuya, AWS IoT, SmartThings). Para el prototipo, el `ingestion-service` puede consultar la API REST del proveedor en lugar de leer hardware directo, transformando esos datos en mensajes MQTT internos.
2.  **Base de Datos Propia (SQLite / PostgreSQL):** Almacena las configuraciones de los usuarios, umbrales de alerta, registro histórico de telemetrías locales y metadatos de las plagas detectadas. El código del backend usa un ORM (como *SQLAlchemy*) que permite cambiar de un archivo SQLite local a un servidor PostgreSQL de producción en la nube mediante un simple cambio en la variable de entorno `DATABASE_URL`.
3.  **Almacenamiento de Evidencias (Bucket de Objetos vs. Carpeta Local):** Las imágenes procesadas por el módulo de visión artificial pueden ser pesadas y no deben guardarse en bases de datos relacionales. El sistema define una abstracción de almacenamiento (`StorageInterface`):
    *   *Modo Prototipo:* Escribe los archivos en la carpeta local `./storage/evidences`.
    *   *Modo Producción:* Sube los archivos a un bucket de AWS S3 u MinIO usando la biblioteca `boto3`. Ambas implementaciones comparten las mismas firmas de método (`save_image`, `get_image_url`).

---

## 3. Justificación de Decisiones Técnicas

*   **Uso de MQTT en lugar de HTTP directo para IoT:** Los sensores y cámaras pueden tener conexiones inestables. MQTT es extremadamente ligero, maneja reconexión automática, consume muy poco ancho de banda y permite un acoplamiento laxo. Los sensores publican y se olvidan; el backend procesa a su propio ritmo.
*   **Procesamiento de Visión en el Edge (Local):** Enviar streams de video constantes o imágenes de alta resolución a una API en la nube (como Google Cloud Vision o AWS Rekognition) es costoso en ancho de banda y dinero. Correr un modelo ligero como YOLOv8 Nano en local asegura autonomía, baja latencia y costo operativo cero para el agricultor urbano.
*   **Implementación Asíncrona (Asyncio en Telegram y FastAPI):** El bot de Telegram debe responder de inmediato a múltiples usuarios concurrentes mientras maneja el flujo de alertas Push en segundo plano sin bloquear el hilo principal de ejecución.
*   **Abstracción de Base de Datos y Storage:** Evita el "vendor lock-in" (dependencia tecnológica de un proveedor). Si el cliente decide migrar de un servidor físico local a AWS, la reescritura de código es nula.

---

## 4. Supuestos, Dependencias y Límites del Prototipo

### Supuestos
*   El usuario interactúa con un único bot y cuenta con conexión a internet en el dispositivo que aloja el bot para comunicarse con los servidores de Telegram.
*   El dispositivo de captura (Raspberry Pi con cámara o computadora local) tiene suficiente capacidad de cómputo para ejecutar inferencias de modelos ligeros (como YOLOv8 Nano) en menos de 2 segundos por frame.

### Dependencias Principales
*   **Bibliotecas de Python:** `aiomqtt` (comunicación asíncrona MQTT), `python-telegram-bot` (interfaz conversacional), `opencv-python` (manipulación de imágenes), `ultralytics` (inferencia del modelo YOLO), `sqlalchemy` (ORM para flexibilidad en bases de datos).
*   **Servicios Externos:** Servidor de Telegram API (acceso gratuito).

### Límites del Prototipo
*   **Sin Gestión Avanzada de Usuarios:** En el MVP, el bot asocia las alertas a los `chat_id` almacenados tras la primera interacción. No cuenta con autenticación multiusuario ni jerarquía de permisos.
*   **Frecuencia de Muestreo Visual:** Para evitar el calentamiento del procesador y consumo de espacio, la cámara no graba video continuo; solo procesa fotografías a intervalos establecidos o bajo petición.
*   **Seguridad:** El broker MQTT local de la maqueta no requiere certificados SSL/TLS ni autenticación por usuario/contraseña, componentes que sí son obligatorios en producción.

---

## 5. Extensibilidad: Escalado a Acuaponia (Fase 2)

El diseño modular de Delfín Smart-Grow permite escalar a un sistema de acuaponia sin alterar la arquitectura base. En la Fase 2, la acuaponia introduce peces al ciclo, lo cual requiere monitorizar el agua además del suelo.

### Incorporaciones en Fase 2
1.  **Nuevos Topics de Ingesta:**
    *   `iot/sensores/agua_ph`: pH del agua (crítico para peces y plantas).
    *   `iot/sensores/agua_temp`: Temperatura del tanque de peces.
    *   `iot/sensores/agua_oxigeno`: Niveles de oxígeno disuelto.
    *   `iot/sensores/agua_nivel`: Nivel del tanque para evitar desbordamientos o vaciados.
2.  **Modificaciones en el Motor de Reglas:**
    *   Se añaden reglas de correlación: por ejemplo, si el pH del agua sube de 7.5 o baja de 6.0, o si la temperatura del agua es menor a 18°C, se activa una alarma de riesgo biológico para los peces.
3.  **Capa de Actuadores (Control Activo):**
    *   Se añade un topic de control `iot/actuadores/bomba` para encender/apagar bombas de oxigenación o de riego automáticamente desde el motor de reglas o por comando del bot de Telegram (`/activar_bomba`).
4.  **Base de Datos:**
    *   El esquema SQL se extiende añadiendo tablas para lecturas acuícolas y registro de alimentación de peces, manteniendo intacta la lógica de las tablas del huerto terrestre.
