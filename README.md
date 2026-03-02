# 📊 Smart Sales Forecasting System

> A production-ready, AI-powered sales forecasting system for clothing retail businesses.

Built with **FastAPI** · **React** · **PostgreSQL** · **ARIMA** · **Prophet** · **LSTM** · **Docker**

---

## 🏗 Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   React UI   │────▶│  FastAPI API  │────▶│  PostgreSQL  │
│  (Port 3000) │     │  (Port 8000)  │     │  (Port 5432) │
└──────────────┘     └──────┬───────┘     └──────────────┘
                            │
                     ┌──────▼───────┐
                     │  ML Engine   │
                     │  (Port 8001) │
                     └──────────────┘
                       ARIMA │ Prophet │ LSTM
```

## 📁 Folder Structure

```
Sales-Bit/
├── backend/                  # FastAPI Backend API
│   ├── app/
│   │   ├── main.py          # Application entry point
│   │   ├── config.py        # Environment configuration
│   │   ├── auth.py          # JWT authentication
│   │   ├── database.py      # Async SQLAlchemy setup
│   │   ├── models.py        # ORM models
│   │   ├── schemas.py       # Pydantic validation
│   │   ├── logging_config.py # Structured logging
│   │   └── routers/
│   │       ├── sales.py     # Sales CRUD + analytics
│   │       ├── events.py    # Calendar events management
│   │       ├── forecasts.py # Forecast trigger + comparison
│   │       ├── reports.py   # Daily reports + PDF export
│   │       └── models.py    # Model performance tracking
│   └── requirements.txt
├── ml_engine/                # ML Forecasting Microservice
│   ├── server.py            # FastAPI prediction server
│   ├── retrain.py           # Monthly retraining pipeline
│   ├── backtest.py          # Rolling window backtesting
│   ├── models/
│   │   ├── arima.py         # ARIMA (statsmodels)
│   │   ├── prophet_model.py # Prophet (Facebook)
│   │   └── lstm.py          # LSTM (TensorFlow/Keras)
│   └── requirements.txt
├── frontend/                 # React Dashboard
│   ├── public/
│   ├── src/
│   │   ├── App.js           # Main dashboard
│   │   ├── index.css        # Glassmorphic design system
│   │   ├── components/
│   │   │   ├── MetricCard.js
│   │   │   ├── SalesChart.js
│   │   │   ├── CategoryPieChart.js
│   │   │   ├── Heatmap.js
│   │   │   ├── ForecastAccuracy.js
│   │   │   └── ForecastComparison.js
│   │   └── services/
│   │       └── api.js       # Axios API client
│   └── package.json
├── database/
│   └── init.sql             # PostgreSQL schema + seed data
├── docker/
│   ├── backend.Dockerfile
│   ├── ml_engine.Dockerfile
│   └── frontend.Dockerfile
├── tests/                    # Test suites
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🚀 Quick Start

### Prerequisites
- [Docker](https://docs.docker.com/get-docker/) & Docker Compose
- Git

### 1. Clone & Configure

```bash
git clone <repository-url>
cd Sales-Bit
cp .env.example .env
```

### 2. Start All Services

```bash
docker compose up --build
```

### 3. Access the Application

| Service       | URL                          |
|---------------|------------------------------|
| **Dashboard** | http://localhost:3000         |
| **API Docs**  | http://localhost:8000/docs    |
| **ML Engine** | http://localhost:8001/docs    |
| **Database**  | localhost:5432                |

### 4. Login Credentials (Demo)
- **Username:** `admin`
- **Password:** `admin123`

---

## 🔌 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | Get JWT access token |

### Sales
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/sales/` | Create sale |
| GET | `/api/v1/sales/` | List sales (filterable) |
| GET | `/api/v1/sales/summary` | Aggregated summary |
| GET | `/api/v1/sales/daily` | Daily time series |
| GET | `/api/v1/sales/by-category` | Category breakdown |

### Forecasts
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/forecasts/trigger` | Run ML forecast |
| GET | `/api/v1/forecasts/latest` | Get latest predictions |
| GET | `/api/v1/forecasts/compare` | Forecast vs Actual |

### Reports
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/reports/daily` | Daily sales report |
| GET | `/api/v1/reports/pdf` | Export PDF report |
| GET | `/api/v1/reports/monthly-heatmap` | Heatmap data |

### Models
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/models/` | List model performances |
| GET | `/api/v1/models/comparison` | Compare active models |
| GET | `/api/v1/models/best` | Best model by metric |

---

## 🤖 ML Models

| Model | Description | Key Features |
|-------|-------------|--------------|
| **ARIMA** | Statistical time series | ADF stationarity test, auto (p,d,q) tuning |
| **Prophet** | Facebook's forecasting | Seasonality, holidays, promotion regressors |
| **LSTM** | Deep learning neural net | 2-layer architecture, dropout, early stopping |

---

## 🔒 Security

- JWT token-based authentication
- Password hashing with bcrypt
- Environment variable configuration (no hardcoded secrets)
- CORS middleware configured
- Input validation with Pydantic

---

## 📦 Running Without Docker

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### ML Engine
```bash
cd ml_engine
pip install -r requirements.txt
uvicorn server:app --reload --port 8001
```

### Frontend
```bash
cd frontend
npm install
npm start
```

### Database
```bash
# Ensure PostgreSQL is running, then:
psql -U admin -d sales_forecast -f database/init.sql
```
