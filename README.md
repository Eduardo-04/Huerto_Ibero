# Delfín Smart-Grow: Agricultura de Precisión y Monitoreo Inteligente
> **Propuesta de Arquitectura y Prototipo Funcional de IoT y Visión Artificial para Huertos Urbanos (Fase 1) con Escalabilidad a Acuaponia (Fase 2).**

---

## 1. Descripción del Proyecto

**Delfín Smart-Grow** es un sistema de agricultura de precisión diseñado para optimizar el cuidado y monitoreo de huertos urbanos mediante Internet de las Cosas (IoT), visión artificial y un sistema conversacional interactivo. 

La interfaz principal con el usuario es un **Bot de Telegram Híbrido** que opera bajo dos modalidades:
*   **Pull (Consultas bajo demanda):** Respuestas instantáneas a comandos del usuario como `/estado`, `/temperatura`, `/humedad`, `/alertas` y solicitud de imágenes en tiempo real.
*   **Push (Alertas proactivas):** Notificaciones y alertas asíncronas inmediatas ante anomalías en las variables físicas (humedad crítica, estrés térmico) o ante la detección visual de patógenos/plagas en las hojas a través de la cámara convencional RGB.

El sistema se diseña bajo un paradigma **altamente desacoplado**, separando la ingesta de datos, el procesamiento de imágenes, el motor de reglas y la interfaz conversacional, facilitando la transición futura del almacenamiento local a servicios en la nube (AWS S3, bases de datos gestionadas, etc.).

---

## 2. Objetivo del Prototipo

El propósito de esta maqueta funcional es **demostrar la viabilidad técnica y la integración de extremo a extremo (E2E)** de las tecnologías propuestas. 

### Lo que Demuestra Funcionalmente (MVP)
*   **Mensajería Conversacional Híbrida:** Interacción asíncrona interactiva (Pull/Push) mediante la API de Telegram en Python.
*   **Integración E2E:** Flujo completo desde que un sensor genera un dato anómalo o la cámara detecta una plaga hasta que el usuario recibe la notificación.
*   **Procesamiento de Visión Artificial Local:** Ejecución de un pipeline de detección de plagas/anomalías utilizando imágenes de cámara RGB convencional y un modelo de deep learning optimizado.
*   **Orquestación Basada en Eventos:** Uso de un broker ligero (MQTT) para desacoplar los servicios.
*   **Flexibilidad de Almacenamiento:** Capacidad de almacenar los registros localmente simulando entornos de nube/buckets.

### Lo que se Simula o Desacopla (Límites del Prototipo)
*   **Ingesta de Hardware Real:** En ausencia de placas de desarrollo físicas (Raspberry Pi/ESP32) conectadas en esta fase, la ingesta se puede emular con scripts que inyectan datos aleatorios o grabaciones previas.
*   **Almacenamiento de Objetos (Bucket):** Se simula a través de un servicio de almacenamiento en disco local estructurado (`/storage/evidences`).
*   **Seguridad y Redundancia:** No incluye cifrado E2E en MQTT, balanceo de carga ni políticas complejas de IAM (AWS), las cuales se delegan a la fase de producción.

---

## 3. Arquitectura General del Prototipo

El prototipo se basa en una **arquitectura de microservicios orientada a eventos**, utilizando **MQTT** como bus de comunicación para asegurar que el sistema sea modular, escalable y fácilmente integrable con plataformas en la nube.

```mermaid
graph TD
    subgraph Capa_Captura [Capa de Captura IoT]
        S_Env[Sensores DHT22/Soil] -->|Lecturas Telemetría| Ingest[Servicio de Ingesta]
        Cam_RGB[Cámara RGB Convencional] -->|Captura de Fotos| Vision[Servicio de Visión Artificial]
    end

    subgraph Capa_Mensajeria [Broker & Eventos]
        Ingest -->|Publica en topics iot/#| Broker[Broker MQTT]
        Vision -->|Publica alertas/evidencias| Broker
    end

    subgraph Capa_Logica [Capa Lógica & Backend]
        Rules[Motor de Reglas] <-->|Suscribe a eventos| Broker
        Rules -->|Evalúa condiciones crítcas| Db[(Persistencia Local SQLite)]
        Rules -->|Dispara Alerta| Bot[Bot de Telegram]
    end

    subgraph Capa_Usuario [Interfaz de Usuario]
        Bot <-->|Comandos / Notificaciones Push| TelegramApp((Cliente Telegram))
    end

    subgraph Capa_Storage [Persistencia Flexible]
        Vision -->|Guarda Evidencias| Storage[(Storage Local / S3)]
        Db <-->|Consultas de Históricos| Bot
    end
```

---

## 4. Tecnologías Sugeridas

Para la construcción rápida y robusta del MVP se propone el siguiente stack tecnológico:

*   **Lenguaje Base:** Python 3.10+ (por su amplia compatibilidad con IoT, IA y desarrollo rápido).
*   **Framework de API & Servicios:** `FastAPI` (para crear endpoints ligeros y simular la persistencia de proveedores externos).
*   **Broker de Eventos:** `Eclipse Mosquitto` (MQTT) para mensajería asíncrona y liviana.
*   **Base de Datos Relacional:** `SQLite` (fácil de integrar localmente y migrar a PostgreSQL en producción).
*   **Motor de Visión Artificial:** `OpenCV` y `Ultralytics YOLOv8/v11 (versión Nano)` para inferencia rápida de detección de plagas usando imágenes RGB.
*   **Cliente Conversacional:** `python-telegram-bot` (asíncrono, basado en `asyncio`).
*   **Almacenamiento de Archivos:** Carpeta local mapeada mediante volúmenes o abstracción de sistema de archivos compatible con `boto3` (AWS S3) para simular almacenamiento de objetos.

---

## 5. Estructura del Repositorio

El proyecto se organiza en servicios independientes que facilitan el desarrollo, pruebas y despliegue modular:

```text
chatbot_huerto_acaponia/
├── README.md               # Este archivo (Descripción y guías del MVP)
├── requirements.txt         # Dependencias globales de Python
├── docker-compose.yml       # Orquestación de servicios locales (MQTT, DB)
├── docs/                    # Documentación técnica de arquitectura detallada
│   ├── arquitectura.md      # Detalles de servicios, supuestos y diseño híbrido
│   ├── flujo-datos.md       # Diagramas secuenciales de flujos Pull/Push
│   ├── modulo-vision.md     # Estrategia de visión con cámara RGB y YOLO
│   ├── sensores.md          # Especificaciones de hardware e IoT priorizados
│   └── roadmap.md           # Plan de desarrollo de 6 semanas y escalabilidad
├── database/                # Inicialización de la base de datos (SQLite)
│   └── schema.sql
├── storage/                 # Carpeta que simula el bucket S3 (Imágenes y evidencias)
│   └── evidences/           
└── services/                # Código fuente de los componentes del prototipo
    ├── ingestion_service/   # Simulación/Captura de datos de sensores y publicación en MQTT
    ├── vision_service/      # Pipeline de captura RGB, preprocesamiento e inferencia YOLO
    ├── rule_engine/         # Suscriptor MQTT que evalúa variables y almacena eventos críticos
    └── bot_service/         # Lógica del Bot de Telegram (consultas Pull y envío Push de alertas)
```

---

## 6. Instalación y Ejecución Rápida

### Requisitos Previos
*   Python 3.10 o superior instalado.
*   Docker y Docker Compose (opcional, para levantar el broker MQTT de forma local).
*   Un token de Bot de Telegram (obtenido a través de `@BotFather`).

### Paso 1: Clonar y configurar variables de entorno
Crea un archivo `.env` en la raíz del proyecto basándote en la siguiente plantilla:

```env
TELEGRAM_BOT_TOKEN=tu_token_de_telegram_aqui
TELEGRAM_CHAT_ID=tu_chat_id_para_alertas_push
MQTT_BROKER_HOST=localhost
MQTT_BROKER_PORT=1883
DATABASE_URL=sqlite:///database/smart_grow.db
STORAGE_PATH=./storage/evidences
```

### Paso 2: Instalar dependencias
```bash
pip install -r requirements.txt
```

### Paso 3: Levantar la Infraestructura Base (Broker MQTT)
Puedes arrancar un broker de prueba Eclipse Mosquitto con Docker:
```bash
docker run -d --name mosquitto -p 1883:1883 eclipse-mosquitto
```

### Paso 4: Iniciar los Servicios
Para ejecutar los servicios del prototipo de forma local para la demostración, ejecuta cada módulo en terminales separadas:

1.  **Ejecutar la Base de Datos y el Motor de Reglas:**
    ```bash
    python services/rule_engine/main.py
    ```
2.  **Iniciar el Bot de Telegram:**
    ```bash
    python services/bot_service/main.py
    ```
3.  **Iniciar el Servicio de Visión Artificial (Simulado/Webcam):**
    ```bash
    python services/vision_service/main.py
    ```
4.  **Iniciar el Servicio de Ingesta (Simulador de Telemetría):**
    ```bash
    python services/ingestion_service/main.py
    ```

---

## 7. Comandos del Bot de Telegram (Interfaz de Usuario)

Una vez iniciado el bot, puedes interactuar con él usando los siguientes comandos en tu chat:

*   `/start`: Inicializa la conversación, presenta el menú principal y guarda el ID del chat para recibir notificaciones automáticas (Push).
*   `/estado`: Muestra un resumen del estado actual del huerto (últimas mediciones de todos los sensores y estado de alertas).
*   `/temperatura`: Devuelve un gráfico simple de texto o valor numérico con la temperatura ambiental y la del agua (si aplica).
*   `/humedad`: Reporta la humedad del suelo y la humedad relativa del aire.
*   `/captura`: Ordena al servicio de visión tomar una fotografía en tiempo real y devolver la imagen analizada para comprobar si hay plagas.
*   `/alertas`: Listado de las alertas activas o eventos anómalos detectados en las últimas 24 horas.

---

## 8. Documentación Detallada (Guía de Referencia)

Para profundizar en el diseño e implementación del prototipo, consulta los siguientes archivos en la carpeta `docs/`:

1.  **[Arquitectura Detallada e Integración Híbrida](file:///d:/PROYECTOS/delfin/chatbot_huerto_acaponia/docs/arquitectura.md):** Decisiones de diseño, límites, supuestos y estrategia para desacoplar el almacenamiento.
2.  **[Flujo de Eventos y Datos (E2E)](file:///d:/PROYECTOS/delfin/chatbot_huerto_acaponia/docs/flujo-datos.md):** Explicación gráfica y paso a paso de los flujos Pull y Push mediante diagramas de secuencia.
3.  **[Módulo de Visión Artificial RGB](file:///d:/PROYECTOS/delfin/chatbot_huerto_acaponia/docs/modulo-vision.md):** Algoritmos, preprocesamiento y entrenamiento ligero para detección de plagas sin cámaras multiespectrales.
4.  **[Catálogo y Selección de Sensores](file:///d:/PROYECTOS/delfin/chatbot_huerto_acaponia/docs/sensores.md):** Sensores base, sugerencias de sensores adicionales por costo y utilidad técnica.
5.  **[Roadmap y Escalabilidad a Acuaponia](file:///d:/PROYECTOS/delfin/chatbot_huerto_acaponia/docs/roadmap.md):** Planificación por semanas para la maqueta y la transición de la Fase 2 (Acuaponia).
