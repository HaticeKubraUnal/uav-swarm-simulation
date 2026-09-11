# UAV Swarm Simulation Platform (C2 System)

<img width="2478" height="1404" alt="Ekran görüntüsü 2026-09-09 200839" src="https://github.com/user-attachments/assets/7a1e33cf-76b4-442c-bd7d-3ca9fd370b9e" />

<br>
<br>

A high-performance Command and Control (C2) simulation platform for Unmanned Aerial Vehicles (UAVs). This project features a decoupled microservices architecture, utilizing a FastAPI backend for mission logic, Redis for high-speed state management, PostgreSQL for persistent data, and a tactical Radar UI communicating via real-time WebSockets.

---

## 🚀 Key Features

* **Real-Time Telemetry:** Live UAV coordinate tracking and state broadcasting at 10Hz via WebSocket protocol (`ws://`).
* **Autonomous Navigation Motor:** Custom vector-based movement math allowing UAVs to calculate the shortest path and independently engage tactical targets.
* **Decoupled Architecture:** Strict separation of concerns between the tactical frontend interface and the backend simulation engine.
* **In-Memory State Management:** Redis integration for ultra-fast, non-blocking simulation loops and real-time state manipulation.
* **Robust Security:** JWT-based user authentication and route protection implemented via FastAPI dependencies (`Depends(oauth2_scheme)`).
* **Comprehensive AAR (After Action Reports):** Automated mission logging to PostgreSQL storing mission duration, payloads expended, and RTB (Return to Base) status.
* **Dockerized Environment:** Fully containerized multi-container setup ensuring identical development and production environments.

---

## 🛠️ Technology Stack

* **Backend:** Python 3.13, FastAPI, Uvicorn
* **Database & ORM:** PostgreSQL, SQLModel, SQLAlchemy
* **Caching & State:** Redis, redis-py (Async)
* **Frontend:** HTML5, CSS3, Vanilla JavaScript, Canvas API
* **DevOps:** Docker, Docker Compose

---

## 📁 Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── core/          # Security, hashing, and JWT configurations
│   │   ├── db/            # PostgreSQL engine and Redis connection clients
│   │   ├── models/        # SQLModel persistent database tables
│   │   ├── routers/       # REST API and WebSocket endpoints
│   │   └── services/      # Core simulation engine and vector math
│   ├── docker-compose.yml # Multi-container orchestration (API, DB, Redis)
│   ├── Dockerfile         # Backend container definition
│   └── requirements.txt   # Pinned project dependencies
├── frontend/
│   ├── index.html         # Tactical Radar UI
│   ├── login.html         # Authentication interface
│   ├── app.js             # WebSocket handler and Canvas rendering logic
│   └── radar.png          # UI asset & favicon
└── README.md
```

---

## ⚙️ Installation & Setup

### Prerequisites

* Docker and Docker Compose installed on your host machine.

### Quick Start (Docker)

**1. Clone the repository:**
```bash
git clone [https://github.com/HaticeKubraUnal/uav-swarm-simulation.git](https://github.com/HaticeKubraUnal/uav-swarm-simulation.git)
cd uav-swarm-simulation/backend
```

**2. Configure Environment Variables:**
Verify or configure your `.env` file in the `backend/` directory:
```bash
SECRET_KEY="your_super_secret_jwt_key"
DATABASE_URL="postgresql://postgres:staj123@db:5432/iha_db"
REDIS_URL="redis://redis:6379/0"
```

**3. Build and spin up the containers:**
```bash
docker-compose up -d --build
```
*(This command builds the FastAPI backend and launches PostgreSQL on Port 5432 and Redis on Port 6379.)*

**4. Access the Application:**
* **API Documentation (Swagger UI):** http://localhost:8000/docs
* **Tactical Radar UI:** Open the `frontend` folder in VSCode and launch `login.html` using the **Live Server** extension.

---

## 📡 Core Logic: Autonomous Movement & Kinematics

The simulation engine (`simulation_service.py`) calculates motion using discrete kinematic updates. During each iteration of the asynchronous event loop ($\Delta t$), the agent updates its spatial state toward assigned target coordinates.

**1. Dynamic Euclidean Distance:**

$$
d = \sqrt{(x_{\text{target}} - x_{\text{uav}})^2 + (y_{\text{target}} - y_{\text{uav}})^2}
$$

**2. Normalized Unit Directional Vector:**

$$
\hat{u} = \frac{\vec{P}_{\text{target}} - \vec{P}_{\text{uav}}}{\|\vec{P}_{\text{target}} - \vec{P}_{\text{uav}}\|}
$$

**3. Spatial Position Update:**

$$
\vec{P}(t + \Delta t) = \vec{P}(t) + \hat{u} \cdot v \cdot \Delta t
$$

Where:
* $\vec{P} = (x, y)$ represents the spatial position vector of the vehicle.
* $v$ denotes the scalar speed parameter.
* $\Delta t$ corresponds to the simulation loop timestep ($0.1\text{ s}$ at $10\text{ Hz}$).

---

## 🛡️ License

This project is developed for academic and internship purposes. All rights reserved.
