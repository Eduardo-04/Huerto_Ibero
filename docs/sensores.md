# Catálogo y Selección de Sensores

Este documento presenta los sensores base considerados para la primera fase de **Delfín Smart-Grow** y sugiere sensores adicionales prioritarios que incrementan el valor práctico de la maqueta, ordenados bajo un análisis de costo/beneficio, facilidad de integración y utilidad para el análisis de salud agrícola.

---

## 1. Sensores Base (Fase Actual)

Son los componentes mínimos requeridos para validar el funcionamiento del MVP terrestre:

1.  **Sensor de Humedad del Suelo (Higrómetro):**
    *   *Modelo Recomendado:* **Capacitivo v1.2** (en lugar de los resistivos tradicionales, ya que los capacitivos no sufren de corrosión por electrólisis al estar en contacto directo con la tierra húmeda).
    *   *Utilidad:* Determinar el nivel de agua en las raíces para evitar estrés hídrico por sequía o pudrición por asfixia radicular.
2.  **Sensor de Temperatura y Humedad Ambiental:**
    *   *Modelo Recomendado:* **DHT22 (AM2302)** o **SHT31-D**. El DHT22 es económico y fácil de leer, mientras que el SHT31-D ofrece comunicación I2C con mayor precisión e inmunidad a ruidos.
    *   *Utilidad:* Monitorear el microclima del huerto urbano y predecir condiciones propicias para la aparición de hongos (alta humedad relativa combinada con temperaturas moderadas).
3.  **Cámara de Monitoreo Visual:**
    *   *Modelo Recomendado:* **Raspberry Pi Camera Module V2/V3 (RGB)** o una Webcam USB convencional de resolución mínima de 1080p con enfoque ajustable.
    *   *Utilidad:* Capturar imágenes en alta definición para el servicio de visión artificial. El enfoque manual o el autofoco del módulo V3 facilitan la macrofotografía de las plagas en las hojas.

---

## 2. Sensores Adicionales Recomendados para la Maqueta

Para mejorar el sentido analítico del prototipo y facilitar la transición a la Fase 2 (Acuaponia), se recomienda incorporar los siguientes sensores, priorizados por orden de importancia:

### Tabla de Sensores Adicionales Priorizados

| Prioridad | Sensor | Variable Medida | Costo / Beneficio | Complejidad de Integración | Justificación Agrícola y de Ingeniería |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **1** | **LDR o Sensor BH1750 (Luz)** | Intensidad lumínica (Lux / radiación solar) | **Excelente** (Muy bajo costo) | **Baja** (I2C o entrada analógica) | Permite correlacionar la fotosíntesis potencial de la planta, automatizar ciclos de luz artificial o alertar si el huerto no está recibiendo suficiente luz directa. |
| **2** | **DS18B20 (Temperatura Sumergible)** | Temperatura del sustrato o depósito de agua | **Muy Buena** (Bajo costo, resistente) | **Baja** (Protocolo 1-Wire) | Clave para detectar estrés térmico en las raíces. Es el sensor de transición perfecto para medir la temperatura del tanque de peces en acuaponia. |
| **3** | **Sensor de Nivel de Agua (Flotador/Ultrasonido)** | Nivel del tanque de reserva de agua de riego | **Buena** (Bajo costo) | **Baja** (Señal digital High/Low o distancia) | Evita que la bomba de agua gire en seco y se queme cuando el depósito se vacía. Dispara alertas críticas en Telegram para rellenar el depósito. |
| **4** | **Sensor de pH del Agua (Kit analógico)** | Nivel de acidez/alcalinidad del agua de riego | **Media** (Costo moderado) | **Media** (Requiere calibración frecuente) | Las plantas absorben nutrientes óptimamente a pHs específicos (5.5 - 6.5). En acuaponia es sumamente crítico para no intoxicar a los peces. |

---

## 3. Justificación Técnica de la Priorización

### Prioridad 1: Sensor de Intensidad Lumínica (BH1750)
*   *Por qué:* Las plantas necesitan luz solar para crecer. Medir únicamente la temperatura y la humedad no es suficiente para explicar por qué una planta no prospera. El BH1750 proporciona lecturas directas en lux mediante comunicación digital I2C, lo que evita conversiones analógicas complejas. Su costo en el mercado es menor a $3 USD.

### Prioridad 2: Sensor de Temperatura Sumergible (DS18B20)
*   *Por qué:* Este sensor utiliza una interfaz de bus único (1-Wire), lo que significa que se pueden conectar múltiples sensores en un mismo pin de datos. Su encapsulado de acero inoxidable lo hace impermeable, ideal para medir la temperatura de la solución nutritiva de riego o enterrarse en el sustrato del huerto. Es una inversión de bajo costo que prepara el terreno de hardware para el tanque acuapónico.

### Prioridad 3: Sensor de Nivel de Agua
*   *Por qué:* Una maqueta funcional que incluye alertas push por falta de agua debe poder monitorizar si el sistema tiene con qué regar. El uso de un sensor de ultrasonidos (HC-SR04) permite medir la distancia de la superficie del agua en un contenedor, ofreciendo lecturas porcentuales de llenado que se ven sumamente atractivas en la consulta de `/estado` del bot.

---

## 4. Estrategia de Emulación de Sensores para Demostración

Dado que el prototipo inicial puede ejecutarse en ordenadores locales sin hardware físico conectado, implementamos un **Generador Adaptativo de Telemetría** en el `ingestion-service`. 

El emulador genera un flujo de datos basado en curvas senoidales para imitar el comportamiento del ciclo diurno (temperatura más alta a mediodía, humedad ambiental inversa a la temperatura) e introduce picos aleatorios de anomalías para comprobar el disparo de las alarmas push:

```python
# Ejemplo de lógica interna del simulador en services/ingestion_service/simulator.py
import math
import random
import time

def generar_lecturas_simuladas(segundos_simulados):
    # Simula un ciclo de 24 horas usando funciones trigonométricas
    hora_dia = (segundos_simulados % 86400) / 3600.0
    
    # Temperatura ambiente oscila entre 15°C y 32°C con pico a las 14:00
    temp_ambiente = 23.5 + 8.5 * math.sin(math.pi * (hora_dia - 8) / 12) + random.uniform(-0.5, 0.5)
    
    # Humedad ambiente oscila de forma inversa a la temperatura
    hum_ambiente = 60.0 - 20.0 * math.sin(math.pi * (hora_dia - 8) / 12) + random.uniform(-1.0, 1.0)
    
    # Humedad de suelo decae lentamente a menos que ocurra un riego
    hum_suelo = max(20.0, 75.0 - (segundos_simulados * 0.0005) % 60)
    
    # Inyectar una anomalía crítica de sequía en el suelo con 5% de probabilidad
    if random.random() < 0.05:
        hum_suelo = 15.0 # Fuerza la activación del motor de reglas
        
    return {
        "timestamp": time.time(),
        "temperatura_ambiente": round(temp_ambiente, 2),
        "humedad_ambiente": round(hum_ambiente, 2),
        "humedad_suelo": round(hum_suelo, 2)
    }
```
Esta simulación permite validar la lógica de software en cualquier computadora sin necesidad de soldar componentes ni conectar microcontroladores para la entrega inicial del prototipo.
