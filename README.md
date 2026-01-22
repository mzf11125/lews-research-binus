# LEWS - Landslide Early Warning System

An integrated InSAR-IoT-ML Landslide Early Warning System that combines satellite data, ground sensor readings, and machine learning for real-time landslide risk assessment.

## Architecture

```
lews-research-binus/
+-- backend/              # FastAPI application
|   +-- app/
|       +-- main.py              # API entry point
|       +-- database.py          # PostgreSQL connection
|       +-- models.py            # SQLAlchemy models
|       +-- schemas.py           # Pydantic validation
|       +-- ml_integration.py    # ML bridge
|       +-- routers/
|           +-- ingestion.py     # Data ingestion endpoints
|           +-- dashboard.py     # Dashboard API endpoints
|
+-- frontend/             # Next.js dashboard
|   +-- app/
|       +-- page.tsx             # Main dashboard
|       +-- layout.tsx           # Root layout
|       +-- globals.css          # Global styles
|   +-- components/
|       +-- MapView.tsx          # Leaflet map
|       +-- SensorChart.tsx      # Recharts visualization
|       +-- AlertPanel.tsx       # Alerts display
|       +-- StatCard.tsx         # Stats cards
|   +-- lib/
|       +-- api.ts               # API client
|
+-- ml_models/            # Machine Learning
|   +-- config.py              # Configuration
|   +-- data_generator.py      # Synthetic data
|   +-- train_model.py         # Training script
|   +-- predict.py             # Prediction module
|
+-- iot_simulator/        # IoT Device Simulation
|   +-- sensor_node.py         # ESP32 sensor simulator
|   +-- insar_ingestor.py      # InSAR data simulator
|   +-- run_all.py             # Run all simulators
|
+-- docker-compose.yml    # Database services
```

## Features

### Backend (FastAPI)
- RESTful API for data ingestion and retrieval
- PostgreSQL + PostGIS for geospatial data storage
- Real-time risk calculation using ML models
- MQTT-style ingestion endpoints

### Frontend (Next.js)
- Real-time dashboard with live updates
- Interactive map (Leaflet) showing sensors and InSAR data
- Time-series charts for sensor readings
- Alert management system
- Dark mode UI with TailwindCSS

### ML Module
- Random Forest classifier for landslide prediction
- Data fusion from IoT and InSAR sources
- Risk scoring based on multiple factors
- Synthetic data generator for training

### IoT Simulator
- ESP32 sensor node simulation
- InSAR satellite data ingestion
- Configurable alert scenarios

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.14+
- Node.js 20+
- npm/yarn/pnpm

### 1. Start Database

```bash
docker-compose up -d
```

### 2. Start Backend

```bash
cd backend
pip install -r requirements.txt  # or create from venv
uvicorn app.main:app --reload --port 8000
```

### 3. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

### 4. Run IoT Simulator (optional)

```bash
cd iot_simulator
pip install aiohttp
python run_all.py --api-url http://localhost:8000
```

### 5. Train ML Model (optional)

```bash
cd ml_models
pip install scikit-learn pandas numpy
python train_model.py
```

## API Endpoints

### Ingestion

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/sensors/register` | Register new sensor |
| POST | `/api/v1/measurements` | Submit sensor reading |
| POST | `/api/v1/measurements/batch` | Batch measurements |
| POST | `/api/v1/insar/ingest` | Submit InSAR data |
| POST | `/api/v1/insar/batch` | Batch InSAR data |

### Dashboard

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/dashboard/stats` | System statistics |
| GET | `/api/v1/dashboard/complete` | Full dashboard data |
| GET | `/api/v1/dashboard/map/sensors` | Sensor locations |
| GET | `/api/v1/dashboard/map/insar` | InSAR pixel data |
| GET | `/api/v1/dashboard/alerts` | Active alerts |
| GET | `/api/v1/dashboard/measurements/timeseries/{id}` | Sensor time-series |
| POST | `/api/v1/dashboard/predict-risk` | Calculate risk score |

## Data Model

### Sensor Types
- **piezometer** - Measures pore water pressure (kPa)
- **extensometer** - Measures ground displacement (mm)
- **rain_gauge** - Measures rainfall (mm)
- **accelerometer** - Measures ground vibration (g)

### Risk Factors
- Pore pressure > 150 kPa (high risk)
- Displacement > 20 mm (high risk)
- Rainfall > 100 mm/24h (high risk)
- InSAR velocity < -30 mm/yr (subsidence)

## Dashboard Access

- Frontend: http://localhost:3000
- API Docs: http://localhost:8000/docs
- Database: localhost:5432

## Stopping the System

```bash
# Stop database
docker-compose down

# Stop backend (Ctrl+C in terminal)

# Stop frontend (Ctrl+C in terminal)

# Stop simulator (Ctrl+C in terminal)
```

## License

MIT License - See LICENSE file for details.
