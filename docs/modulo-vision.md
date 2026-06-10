# Módulo de Visión Artificial: Detección de Plagas con Cámara RGB

Este documento describe la propuesta técnica para el **Servicio de Visión Artificial (`vision-service`)** en el sistema **Delfín Smart-Grow**. Se detalla cómo implementar una detección de plagas y anomalías fitosanitarias efectiva utilizando una **cámara RGB convencional** (sin sensores multiespectrales), un modelo de aprendizaje profundo ligero y algoritmos clásicos de procesamiento de imágenes.

---

## 1. Viabilidad de Detección con Cámara RGB Convencional

Las cámaras multiespectrales (que capturan bandas de luz infrarroja y ultravioleta) son ideales para calcular índices de vegetación (como el NDVI) y detectar estrés hídrico o plagas antes de que sean visibles al ojo humano. Sin embargo, para un huerto urbano a nivel MVP, su alto costo es prohibitivo.

Una cámara RGB convencional (como la *Raspberry Pi Camera Module V2/V3* o una webcam USB convencional) puede capturar imágenes de alta resolución en el espectro de luz visible. En esta fase, el sistema se enfoca en detectar plagas y enfermedades que ya muestran manifestaciones físicas visibles en las hojas o tallos:

| Plaga / Enfermedad | Manifestación Visual Detectable en Espectro RGB |
| :--- | :--- |
| **Araña Roja** | Pequeños puntos rojizos/amarillentos en el envés de la hoja y finas telarañas. |
| **Pulgones** | Agrupaciones de insectos verdes, negros o amarillos en brotes tiernos y hojas enrolladas. |
| **Mosca Blanca** | Diminutos insectos alados de color blanco y presencia de melaza brillante en las hojas. |
| **Oídio (Hongo)** | Manchas de polvo blanco o grisáceo con apariencia algodonosa sobre la superficie foliar. |
| **Necrosis / Quemaduras** | Manchas marrones o negras que indican muerte del tejido por estrés térmico o falta de riego. |

---

## 2. Pipeline del Procesamiento Visual (OpenCV + Inferencia)

Para optimizar los recursos y evitar falsos positivos, el `vision-service` ejecuta un pipeline de procesamiento secuencial estructurado de la siguiente forma:

```text
 ┌──────────────┐      ┌─────────────────────┐      ┌────────────────────┐
 │  Captura de  ├─────►│   Preprocesamiento  ├─────►│ Segmentación Verde │
 │  Imagen RGB  │      │(Filtros y Contraste)│      │  (Filtro de Máscara│
 └──────────────┘      └─────────────────────┘      └─────────┬──────────┘
                                                              │
                                                              ▼
 ┌──────────────┐      ┌─────────────────────┐      ┌────────────────────┐
 │  Guardado y  │◄─────┤ Anotación de Imagen ├◄─────┤  Inferencia YOLO   │
 │ Publicación  │      │(Recuadro + Etiqueta)│      │ (Modelo LightWeight│
 └──────────────┘      └─────────────────────┘      └────────────────────┘
```

### Paso A: Preprocesamiento de la Imagen (OpenCV)
1.  **Reducción de Ruido:** Se aplica un filtro Gaussiano o Bilateral para suavizar la imagen sin perder la nitidez de los bordes de los insectos o manchas.
2.  **Ajuste de Iluminación (CLAHE):** Dado que el huerto urbano puede estar expuesto a cambios bruscos de luz (sol directo, sombras, luz artificial), se aplica la técnica *Contrast Limited Adaptive Histogram Equalization* para normalizar el contraste local de la hoja.
3.  **Segmentación del Fondo (Máscara de Color HSV):** Para evitar analizar objetos ajenos a la planta (como el suelo, macetas o la estructura del invernadero), se transforma la imagen al espacio de color HSV y se genera una máscara que aísla los tonos verdes. Solo los píxeles dentro de la máscara verde son procesados por el modelo de inferencia.

### Paso B: Inferencia con Modelo de Deep Learning Ligero
En lugar de procesar la imagen en un servidor web externo, la inferencia se realiza localmente utilizando un modelo de la familia **YOLO (You Only Look Once)**, optimizado para tareas de detección de objetos en tiempo real en hardware de recursos limitados (Edge Computing).

*   **Modelo Sugerido:** **YOLOv8 Nano (o YOLOv11 Nano)** de *Ultralytics*.
*   **Justificación:** 
    *   *Tamaño del Modelo:* El archivo de pesos `.pt` pesa aproximadamente **6 MB** en su versión Nano.
    *   *Rendimiento:* Puede correr en una Raspberry Pi 4/5 a velocidades de inferencia de 200 ms a 500 ms por imagen utilizando la CPU mediante la librería *ONNX Runtime*.
    *   *Precisión:* Con un dataset de entrenamiento adecuado (como *PlantDoc* o *Roboflow Universe* sobre plagas agrícolas), alcanza un mAP50 superior al 85% para las clases principales.
*   **Formato de Salida:** El modelo devuelve las coordenadas de la caja delimitadora (Bounding Box), la etiqueta de la clase detectada y la probabilidad/confianza de la predicción.

---

## 3. Integración con el Bot de Telegram y Envío de Evidencias

Una vez finalizada la inferencia, el servicio actúa de la siguiente manera:

1.  **Evaluación del Umbral:** Solo se consideran válidas las detecciones que superen un umbral de confianza mínimo del **70%** (`CONFIDENCE_THRESHOLD = 0.70`).
2.  **Dibujo de Anotaciones:** Mediante la biblioteca OpenCV, se dibujan cajas delimitadoras rojas alrededor de las plagas y amarillas para las sospechas de hongos o necrosis. Se añade una etiqueta de texto con la clase y la precisión (ej. `"Pulgon: 86%"`).
3.  **Persistencia Física:** La imagen anotada se guarda en el storage local utilizando una nomenclatura estructurada para evitar colisiones:
    `storage/evidences/PLAGA_YYYYMMDD_HHMMSS.jpg`
4.  **Emisión del Evento (MQTT):** Se publica un payload JSON en el topic `iot/vision/alerta`:
    ```json
    {
      "timestamp": "2026-06-09T22:19:00Z",
      "alerta_tipo": "plaga",
      "detalles": {
        "clase": "pulgon",
        "confianza": 0.86,
        "coordenadas": [120, 45, 250, 190]
      },
      "ruta_evidencia": "storage/evidences/PLAGA_20260609_221900.jpg"
    }
    ```
5.  **Recepción y Envío en el Bot:**
    *   El `bot_service` recibe el evento.
    *   Utiliza el método asíncrono `send_photo` de la API de Telegram:
        ```python
        await bot.send_photo(
            chat_id=CHAT_ID,
            photo=open(data['ruta_evidencia'], 'rb'),
            caption=f"⚠️ *¡ALERTA DE PLAGA DETECTADA!*\n\n"
                    f"• *Tipo:* {data['detalles']['clase'].capitalize()}\n"
                    f"• *Confianza:* {data['detalles']['confianza']*100:.1f}%\n"
                    f"• *Fecha/Hora:* {data['timestamp']}\n\n"
                    f"Se recomienda inspeccionar visualmente el envés de las hojas afectadas.",
            parse_mode='Markdown'
        )
        ```

---

## 4. Estrategia de Entrenamiento del Modelo (Para Implementación Real)

Aunque para la maqueta se puede usar un modelo pre-entrenado básico o simular la salida del pipeline cargando imágenes de prueba que ya tienen plagas anotadas, la estrategia de entrenamiento recomendada para escalar el prototipo es:

1.  **Colección de Datos:** Descargar datasets públicos específicos como *PlantVillage* (clasificación de enfermedades de plantas) o *PlantDoc* (anotaciones RGB de plagas).
2.  **Aumento de Datos (Data Augmentation):** Utilizar técnicas de rotación, cambio de contraste, ruido de sal y pimienta y zoom para que el modelo aprenda a identificar las plagas bajo diferentes condiciones de luz y posiciones de la cámara del huerto.
3.  **Transfer Learning:** Cargar los pesos pre-entrenados en COCO de `yolov8n.pt` y realizar un ajuste fino (fine-tuning) durante 50-100 épocas enfocándose únicamente en las clases de interés para el huerto (por ejemplo: tomate con araña roja, lechuga con pulgón).
