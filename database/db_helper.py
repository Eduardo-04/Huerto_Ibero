from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, func
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import matplotlib
import matplotlib.pyplot as plt
import os
import matplotlib.dates as mdates

matplotlib.use('Agg') # para no usar interfaz gráfica

Base = declarative_base()

class Telemetry(Base):
    __tablename__ = 'telemetry'
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    temperature = Column(Float)
    humidity_env = Column(Float)
    humidity_soil = Column(Float)

class Alert(Base):
    __tablename__ = 'alerts'
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    alert_type = Column(String)
    message = Column(String)
    image_path = Column(String, nullable=True)

class DatabaseHelper:
    def __init__(self, db_url="sqlite:///smart_grow.db"):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def insert_telemetry(self, temp, hum_env, hum_soil):
        tel = Telemetry(temperature=temp, humidity_env=hum_env, humidity_soil=hum_soil)
        self.session.add(tel)
        self.session.commit()

    def insert_alert(self, alert_type, message, image_path=None):
        alert = Alert(alert_type=alert_type, message=message, image_path=image_path)
        self.session.add(alert)
        self.session.commit()

    def get_latest_telemetry(self):
        return self.session.query(Telemetry).order_by(Telemetry.timestamp.desc()).first()

    def get_summary(self):
        yesterday = datetime.utcnow() - timedelta(days=1)
        
        stats = self.session.query(
            func.max(Telemetry.temperature),
            func.min(Telemetry.temperature),
            func.avg(Telemetry.temperature),
            func.avg(Telemetry.humidity_env)
        ).filter(Telemetry.timestamp >= yesterday).first()
        
        alerts_count = self.session.query(func.count(Alert.id)).filter(Alert.timestamp >= yesterday).scalar()
        
        if not stats or stats[0] is None:
            return "No hay suficientes datos registrados en las últimas 24 horas."
            
        return (
            f"📊 *Resumen de las últimas 24h:*\n"
            f"🌡 Temp Máx: {stats[0]:.1f}°C\n"
            f"❄️ Temp Mín: {stats[1]:.1f}°C\n"
            f"🌡 Temp Promedio: {stats[2]:.1f}°C\n"
            f"💧 Humedad Ambiental Promedio: {stats[3]:.1f}%\n"
            f"🚨 Alertas generadas: {alerts_count}"
        )

    def generate_history_graph(self):
        yesterday = datetime.utcnow() - timedelta(days=1)
        data = self.session.query(Telemetry).filter(Telemetry.timestamp >= yesterday).order_by(Telemetry.timestamp.asc()).all()
        
        if not data:
            return None
            
        timestamps = [d.timestamp for d in data]
        temps = [d.temperature for d in data]
        hums = [d.humidity_env for d in data]
        hums_soil = [d.humidity_soil for d in data]
        
        plt.figure(figsize=(10, 6))
        plt.plot(timestamps, temps, label='Temperatura (°C)', color='red')
        plt.plot(timestamps, hums, label='Humedad Ambiental (%)', color='blue')
        plt.plot(timestamps, hums_soil, label='Humedad Suelo (%)', color='green')
        
        plt.title('Histórico 24 horas - Huerto Acaponía')
        plt.xlabel('Hora')
        plt.ylabel('Valores')
        plt.legend()
        plt.grid(True)
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        
        graph_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'storage', 'evidences')
        os.makedirs(graph_dir, exist_ok=True)
        graph_path = os.path.join(graph_dir, 'history_graph.png')
        
        plt.savefig(graph_path)
        plt.close()
        
        return graph_path
