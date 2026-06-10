# Flujo de Eventos y Datos Extremo a Extremo (E2E)

Este documento describe detalladamente la dinámica del sistema **Delfín Smart-Grow** a través de la explicación de sus dos flujos principales de comunicación: **Flujo Pull (Consultas bajo demanda)** y **Flujo Push (Notificaciones y Alertas Asíncronas)**.

---

## 1. Flujo Pull (Consulta bajo demanda)

El flujo Pull se inicia cuando el usuario interactúa activamente con el bot de Telegram enviando comandos para conocer el estado actual de las variables físicas o solicitar una captura de cámara en tiempo real. 

### Diagrama de Secuencia: Consulta de Estado (`/estado` o `/temperatura`)

```mermaid
sequenceDiagram
    autonumber
    actor Usuario as Usuario (Telegram)
    participant Bot as BotService
    participant Db as Base de Datos
    participant Broker as Broker MQTT
    participant Ingest as IngestionService

    Usuario->>Bot: Envía comando /estado
    Note over Bot: Procesa comando de forma asíncrona
    Bot->>Db: Consulta última telemetría registrada
    Db-->>Bot: Retorna datos (temp, humedad suelo, etc.)
    
    alt Datos recientes disponibles (< 10 min de antigüedad)
        Bot-->>Usuario: Envía mensaje formateado en Markdown
    else Datos antiguos o no disponibles
        Bot->>Broker: Publica solicitud temporal 'iot/solicitud/lectura_inmediata'
        Broker->>Ingest: Notifica petición de lectura
        Ingest->>Ingest: Lee sensores físicos/simulados
        Ingest->>Broker: Publica 'iot/sensores/temperatura_humedad' con datos frescos
        Broker->>Bot: Entrega datos frescos (Suscripción activa)
        Bot->>Db: Actualiza registro de base de datos
        Bot-->>Usuario: Envía mensaje con datos actualizados en tiempo real
    end
```

### Paso a Paso del Flujo Pull:
1.  El usuario envía un mensaje de texto con el comando `/estado` en el cliente de Telegram.
2.  La nube de Telegram redirige la actualización al `bot_service` a través de una petición HTTPS (usando el método *Long Polling* o un *Webhook* configurado).
3.  El `bot_service` captura el comando y, para no saturar los sensores ni el broker, consulta directamente la tabla de históricos o el estado actual en la **Base de Datos** local.
4.  Si el registro en base de datos es reciente (menor a un umbral de tiempo, por ejemplo, 10 minutos), el bot formatea la respuesta en Markdown incluyendo emojis descriptivos e indicadores visuales de salud de la planta, y la envía de vuelta al chat del usuario.
5.  En caso de que no existan lecturas previas o estas sean demasiado antiguas, el bot puede enviar un mensaje intermedio de *"Consultando sensores..."* y disparar una petición de lectura forzada mediante MQTT para actualizar los datos en tiempo real antes de responder.

---

## 2. Flujo Push (Alertas y Eventos Asíncronos)

El flujo Push es completamente asíncrono y proactivo. Ocurre cuando el sistema detecta una anomalía en las mediciones ambientales o una plaga mediante la cámara RGB, desencadenando una alerta que se empuja al usuario sin que este haya realizado ninguna acción previa.

### Diagrama de Secuencia: Alerta Crítica (Plaga Detectada o Falta de Agua)

```mermaid
sequenceDiagram
    autonumber
    participant Cam as Cámara RGB
    participant Vision as VisionService
    participant Broker as Broker MQTT
    participant Rules as RuleEngine
    participant Db as Base de Datos
    participant Bot as BotService
    actor Usuario as Usuario (Telegram)

    Note over Cam, Vision: Detección Visual (Ejemplo de Plaga)
    Cam->>Vision: Captura imagen (periódica o por evento)
    Vision->>Vision: Ejecuta Inferencia (YOLOv8 Nano)
    
    alt Plaga o anomalía detectada (Confianza > 75%)
        Note over Vision: Guarda imagen con recuadro delimitador en /storage/evidences/
        Vision->>Broker: Publica JSON en topic 'iot/vision/alerta'
        Broker->>Rules: Entrega evento de alerta visual
        
        Note over Rules: Evaluación en Motor de Reglas
        Rules->>Db: Guarda alerta en la tabla 'alerts_history'
        Rules->>Bot: Invoca endpoint de notificación o publica en 'bot/alertas'
        
        Note over Bot: Envío de Evidencia al Usuario
        Bot->>Bot: Carga la imagen desde el storage local
        Bot-->>Usuario: Envía Alerta Crítica ("¡Plaga detectada!") + Foto adjunta
    end
```

### Paso a Paso del Flujo Push:
1.  **Detección:** Los servicios IoT de captura operan de forma autónoma:
    *   *Sensores:* El `ingestion_service` lee constantemente (ej. cada 30 segundos) los sensores ambientales e higrómetros.
    *   *Cámara:* El `vision_service` captura una imagen foliar a intervalos regulares (ej. cada 1 hora).
2.  **Publicación de Datos:** Los servicios publican las mediciones o diagnósticos en el broker MQTT (`iot/sensores/...` o `iot/vision/alerta`).
3.  **Procesamiento y Evaluación (Motor de Reglas):** 
    *   El `rule_engine` recibe la telemetría de forma asíncrona.
    *   Compara los valores con las reglas definidas en su configuración. Por ejemplo:
        *   *Condición Ambiental:* Si la humedad del suelo cae por debajo del 25%, se considera un evento de "Estrés por falta de agua".
        *   *Condición Visual:* Si el servicio de visión detecta una clase del modelo correspondiente a "Araña Roja" (plaga) con más del 70% de confianza.
4.  **Generación y Registro de la Alerta:**
    *   El motor de reglas genera un objeto de alerta con severidad *CRÍTICA* o *ADVERTENCIA*.
    *   Persiste el evento en la base de datos central para mantener la trazabilidad y la consulta del comando `/alertas`.
5.  **Notificación proactiva:**
    *   El `rule_engine` envía un mensaje al `bot_service` con los detalles del evento y la ruta del archivo de la imagen de evidencia (si es una alerta visual).
    *   El `bot_service` busca en su base de datos los identificadores de chat (`chat_id`) activos y registrados en el sistema.
    *   Utiliza la biblioteca de Telegram para realizar una petición HTTP POST asíncrona a la API de Telegram, enviando el mensaje y adjuntando la fotografía del insecto/hongo detectado con su caja delimitadora dibujada.
6.  **Recepción:** El usuario recibe el mensaje de alerta y la foto directamente en su aplicación de Telegram en su teléfono móvil o computadora de manera instantánea.
