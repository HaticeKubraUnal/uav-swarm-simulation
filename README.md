# UAV Swarm Simulation Platform (C2 System)

<img width="2478" height="1404" alt="Ekran görüntüsü 2026-09-09 200839" src="https://github.com/user-attachments/assets/7a1e33cf-76b4-442c-bd7d-3ca9fd370b9e" />

<br>
<br>

A real-time Command and Control (C2) simulation platform for Unmanned Aerial Vehicles (UAVs). This project features a decoupled multi-container architecture, utilizing a FastAPI backend for mission logic, Redis for high-speed in-memory state management, PostgreSQL for persistent data, and a tactical Radar UI communicating via real-time WebSockets.

## 🚀 Key Features
- **Real-Time Telemetry:** Live UAV coordinate tracking and state broadcasting at 10Hz via WebSocket protocol (`ws://`).
- **Autonomous Navigation Engine:** Custom vector-based kinematic movement math allowing UAVs to calculate distances and independently engage tactical targets.
- **Decoupled Architecture:** Clear separation of concerns between the tactical frontend interface and the backend simulation engine.
- **In-Memory State Management:** Async Redis integration for fast, non-blocking simulation loops and real-time state updates.
- **Authentication & Security:** JWT-based user authentication and route protection implemented via FastAPI dependencies (`Depends(oauth2_scheme)`).
- **Comprehensive AAR (After-Action Reports):** Automated mission logging to PostgreSQL storing mission duration, payloads expended, and RTB (Return to Base) status.
- **Dockerized Environment:** Multi-container setup orchestrated with Docker Compose for reproducible development and testing environments.

## 🛠️ Technology Stack
- **Backend:** Python 3.13, FastAPI, Uvicorn
- **Database & ORM:** PostgreSQL, SQLModel, SQLAlchemy
- **Caching & State:** Redis, redis-py (Async)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Canvas API
- **DevOps:** Docker, Docker Compose

## 📁 Project Structure
```text
├── backend/
│   ├── app/
│   │   ├── core/          # Security, hashing, and JWT configurations
│   │   ├── db/            # PostgreSQL engine and Redis connection clients
│   │   ├── models/        # SQLModel persistent database tables
│   │   ├── routers/       # REST API and WebSocket endpoints
│   │   └── services/      # Core simulation engine and vector math
│   ├── .env.example       # Sample environment variables
│   ├── docker-compose.yml # Multi-container orchestration (API, DB, Redis)
│   ├── Dockerfile         # Backend container definition
│   └── requirements.txt   # Pinned project dependencies
├── frontend/
│   ├── index.html         # Tactical Radar UI
│   ├── login.html         # Authentication interface
│   ├── app.js             # WebSocket handler and Canvas rendering logic
│   └── radar.png          # UI asset & favicon
├── .gitignore
└── README.md
```

## ⚙️ Installation & Setup

### Prerequisites
- Docker and Docker Compose installed on your host machine.

### Quick Start (Docker)

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/HaticeKubraUnal/uav-swarm-simulation.git](https://github.com/HaticeKubraUnal/uav-swarm-simulation.git)
   cd uav-swarm-simulation/backend
   ```

2. **Configure environment variables:** Copy `.env.example` to `.env` in the `backend/` directory and update the values:
   ```bash
   cp .env.example .env
   ```
   ```env
   SECRET_KEY="replace_with_a_strong_random_secret"
   POSTGRES_PASSWORD="your_db_password"
   DATABASE_URL="postgresql://postgres:your_db_password@db:5432/iha_db"
   REDIS_URL="redis://redis:6379/0"
   ```

3. **Build and spin up the containers:**
   ```bash
   docker compose up -d --build
   ```
   *(This starts the FastAPI backend along with PostgreSQL on port `5432` and Redis on port `6379`. If you use standalone Docker Compose v1, run `docker-compose up -d --build`.)*

4. **Access the application:**
   - **API Documentation (Swagger UI):** `http://localhost:8000/docs`
   - **Tactical Radar UI:** Open the `frontend/` folder in VS Code and launch `login.html` using the Live Server extension.

## 📡 Core Logic: Autonomous Movement & Kinematics
The simulation engine (`simulation_service.py`) calculates motion using discrete kinematic updates. During each iteration of the asynchronous event loop ($\Delta t$), each agent updates its spatial state toward assigned target coordinates.

1. **Dynamic Euclidean Distance:**
   $$d = \sqrt{(x_{\text{target}} - x_{\text{uav}})^2 + (y_{\text{target}} - y_{\text{uav}})^2}$$

2. **Normalized Unit Directional Vector:**
   $$\hat{u} = \frac{\vec{P}_{\text{target}} - \vec{P}_{\text{uav}}}{\|\vec{P}_{\text{target}} - \vec{P}_{\text{uav}}\|}$$

3. **Spatial Position Update:**
   $$\vec{P}(t + \Delta t) = \vec{P}(t) + \hat{u} \cdot v \cdot \Delta t$$

Where:
- $\vec{P} = (x, y)$ represents the spatial position vector of the vehicle.
- $v$ denotes the scalar speed parameter.
- $\Delta t$ corresponds to the simulation loop timestep ($0.1\text{ s}$ at $10\text{ Hz}$).

## 🛡️ License
This project is developed for academic and portfolio purposes. All rights reserved.