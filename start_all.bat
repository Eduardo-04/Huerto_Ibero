@echo off
echo Iniciando todos los microservicios de Delfin Smart-Grow...

start "Rule Engine" cmd /k "python services/rule_engine/main.py"
start "Ingestion Service" cmd /k "python services/ingestion_service/main.py"
start "Vision Service" cmd /k "python services/vision_service/main.py"
start "Bot Service" cmd /k "python services/bot_service/main.py"

echo Las 4 terminales se han abierto en ventanas separadas.
