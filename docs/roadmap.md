# Roadmap de Desarrollo y Plan de Escalamiento

Este documento establece la planificación temporal por semanas para la implementación y despliegue del prototipo funcional de **Delfín Smart-Grow** en su Fase 1 (Huerto Urbano), y define el plan de trabajo para el posterior escalamiento técnico hacia la Fase 2 (Acuaponia).

---

## 1. Cronograma de Desarrollo de la Maqueta (Fase 1: MVP Huerto Urbano)

El desarrollo del prototipo se estructura en un ciclo de **6 semanas** enfocado en lograr una maqueta funcional integrada y demostrable:

```text
 ┌────────────────────────────────────────────────────────┐
 │                   Cronograma 6 Semanas                 │
 ├────────────────────────────────────────────────────────┤
 │ Semana 1: Configuración de Entorno e Infraestructura   │
 │ Semana 2: Ingesta de Datos y Emulación IoT             │
 │ Semana 3: Desarrollo del Bot de Telegram (Pull)        │
 │ Semana 4: Módulo de Visión Artificial RGB              │
 │ Semana 5: Motor de Reglas e Integración de Alertas     │
 │ Semana 6: Pruebas E2E y Demostración Integrada         │
 └────────────────────────────────────────────────────────┘
```

### Semana 1: Configuración del Entorno e Infraestructura Base
*   **Hitos:**
    *   Creación de la estructura de carpetas sugerida.
    *   Definición del archivo de dependencias de Python (`requirements.txt`).
    *   Diseño y creación del esquema de base de datos relacional local (`SQLite`).
    *   Configuración del broker de mensajería `Eclipse Mosquitto` mediante Docker Compose.
*   **Entregable:** Contenedor de MQTT activo y base de datos inicializada localmente mediante scripts SQL.

### Semana 2: Ingesta de Datos y Emulación IoT
*   **Hitos:**
    *   Desarrollo de `ingestion-service`.
    *   Implementación del generador de datos adaptativo (simulador del ciclo diurno).
    *   Integración del cliente MQTT para publicar de forma periódica en los topics `iot/sensores/temperatura_humedad` y `iot/sensores/humedad_suelo`.
*   **Entregable:** Flujo continuo de telemetría simulada publicándose activamente en el broker local.

### Semana 3: Desarrollo del Bot de Telegram (Flujo Pull)
*   **Hitos:**
    *   Creación y registro del bot a través de `@BotFather`.
    *   Implementación de `bot-service` con `python-telegram-bot` en modo asíncrono.
    *   Programación de los comandos básicos de consulta: `/start`, `/estado`, `/temperatura` e `/humedad`.
    *   Conexión a la base de datos para la recuperación de lecturas históricas.
*   **Entregable:** Bot de Telegram funcional que responde a consultas bajo demanda devolviendo el estado de los sensores.

### Semana 4: Módulo de Visión Artificial RGB
*   **Hitos:**
    *   Desarrollo de `vision-service` e integración de OpenCV para manipulación de imágenes locales.
    *   Integración de la librería `ultralytics` para cargar el modelo YOLOv8 Nano.
    *   Pruebas de inferencia con imágenes estáticas de hojas con plagas para verificar la correctitud de las detecciones y el dibujado de cajas delimitadoras.
*   **Entregable:** Pipeline de visión capaz de analizar una imagen foliar, detectar anomalías y guardar el resultado anotado en `/storage/evidences`.

### Semana 5: Motor de Reglas e Integración de Alertas (Flujo Push)
*   **Hitos:**
    *   Desarrollo de `rule-engine` suscrito a los topics MQTT de telemetría y visión.
    *   Programación de reglas de lógica de umbral (ej: humedad de suelo < 30%).
    *   Conexión de eventos críticos con el endpoint del bot para disparar alertas inmediatas.
    *   Implementación en el bot de la capacidad de adjuntar fotos de evidencias guardadas en el storage.
*   **Entregable:** Notificación de alertas asíncronas automáticas (con imagen de plaga si aplica) en el chat de Telegram tras detectar anomalías en los sensores.

### Semana 6: Pruebas E2E y Demostración Integrada
*   **Hitos:**
    *   Simulación de escenarios reales (ej. "Día caluroso sin riego" para forzar alerta de sequía; "Imagen foliar infectada" para forzar alerta de plaga).
    *   Ajuste y calibración de umbrales.
    *   Pruebas de estabilidad del bot con múltiples comandos concurrentes.
    *   Elaboración de la documentación final de usuario y scripts de automatización de arranque.
*   **Entregable:** Prototipo completamente funcional y reproducible en local listo para presentación.

---

## 2. Plan de Escalamiento a la Fase 2 (Acuaponia)

La acuaponia combina la acuicultura (cría de organismos acuáticos como peces) con la hidroponía (cultivo de plantas en agua) en un sistema de recirculación simbiótico. Los desechos de los peces son transformados por bacterias en nutrientes para las plantas, y estas a su vez filtran el agua para los peces.

La transición del prototipo hacia esta segunda fase se realiza mediante la ampliación del sistema siguiendo la siguiente estrategia:

```mermaid
graph LR
    subgraph Acuicultura
        Peces[Tanque de Peces] -->|Desechos ricos en Amonio| Filtro[Filtro Biológico: Bacterias]
    end
    subgraph Hidroponia
        Filtro -->|Nitratos/Nutrientes| Plantas[Camas de Cultivo]
        Plantas -->|Agua Filtrada y Limpia| Peces
    end
```

### Paso A: Ampliación del Hardware e Ingesta
1.  **Sensores de Agua:** Incorporar el sensor de temperatura DS18B20 sumergido en el tanque de los peces, una sonda de pH para acuaponia (como la SEN0161) y un sensor óptico o de flotador para medir el nivel de agua.
2.  **Actuadores:** Añadir relés eléctricos conectados a la bomba de recirculación de agua y al aireador/oxigenador del tanque.
3.  **Ampliación del Broker:** Publicar telemetrías adicionales bajo el topic:
    *   `iot/sensores/agua/temperatura`
    *   `iot/sensores/agua/ph`
    *   `iot/sensores/agua/oxigeno`
    *   `iot/actuadores/estado` (para saber si la bomba está encendida/apagada)

### Paso B: Actualización del Motor de Reglas (Reglas Acuícolas)
*   **Regla de Rango de pH:** El pH debe mantenerse entre 6.4 y 7.2. Un pH mayor a 7.5 reduce la absorción de hierro en las plantas; un pH menor a 6.0 inhibe la nitrificación bacteriana y pone en riesgo la vida de los peces.
*   **Regla de Temperatura de Agua:** Dependiendo de la especie de pez (ej: Tilapia), la temperatura óptima es de 24°C - 28°C. El motor de reglas debe activar un calentador o disparar una alerta crítica si baja de 18°C.
*   **Regla de Nivel de Agua:** Si el sensor de nivel indica que el depósito está por debajo del 20%, se debe desactivar automáticamente la bomba de recirculación para evitar que trabaje en seco y enviar una alerta de emergencia.

### Paso C: Enriquecimiento del Bot Conversacional
*   **Nuevos Comandos:**
    *   `/agua`: Devuelve las lecturas de pH, temperatura del agua y niveles de oxígeno.
    *   `/bomba [on/off]`: Permite al usuario encender o apagar la bomba de recirculación de forma manual mediante Telegram.
    *   `/peces`: Historial de alimentación y alertas de salud de los peces.

### Paso D: Despliegue en la Nube
*   **Almacenamiento:** Migrar la base de datos a AWS RDS (PostgreSQL) y las imágenes de plagas a un Bucket de AWS S3 utilizando la abstracción del backend.
*   **Computación:** Desplegar el `bot-service` y `rule-engine` en un servidor en la nube (AWS EC2 / Lightsail) para asegurar disponibilidad 24/7, manteniendo el `vision-service` y la ingesta física en la Raspberry Pi instalada en el huerto.
