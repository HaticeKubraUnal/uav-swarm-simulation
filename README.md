# UAV Swarm Simulation Platform (C2 System)

<img width="2478" height="1404" alt="Ekran görüntüsü 2026-09-09 200839" src="https://github.com/user-attachments/assets/7a1e33cf-76b4-442c-bd7d-3ca9fd370b9e" />
<br>
<br>
A high-performance Command and Control (C2) simulation platform for Unmanned Aerial Vehicles (UAVs). This project features a decoupled microservices architecture, utilizing a FastAPI backend for mission logic, Redis for high-speed state management, PostgreSQL for persistent data, and a tactical Radar UI communicating via real-time WebSockets.

## 🚀 Key Features

* **Real-Time Telemetry:** Live UAV coordinate tracking and broadcasting at 10Hz via WebSocket protocol (ws://).
* **Autonomous Navigation Motor:** Custom vector-based movement math allowing UAVs to calculate the shortest path and independently engage targets.
* **Microservices Architecture:** Strict separation of concerns between the tactical frontend interface and backend simulation engine.
* **In-Memory State Management:** Redis integration for ultra-fast, non-blocking simulation loops and real-time state manipulation.
* **Robust Security:** JWT-based user authentication and route protection (Depends(oauth2_scheme)).
* **Comprehensive AAR (After Action Reports):** Automated mission logging to PostgreSQL (mission duration, payloads expended, RTB status).
* **Dockerized Environment:** Fully containerized setup ensuring identical development and production environments.

## 🛠️ Technology Stack

* **Backend:** Python 3.13, FastAPI, Uvicorn
* **Database & ORM:** PostgreSQL, SQLModel, SQLAlchemy
* **Caching & State:** Redis, redis-py (Async)
* **Frontend:** HTML5, CSS3, Vanilla JavaScript, Canvas API
* **DevOps:** Docker, Docker Compose

## 📁 Project Structure

    ├── backend/
    │   ├── app/
    │   │   ├── core/           # Security and JWT configurations
    │   │   ├── db/             # PostgreSQL and Redis connection clients
    │   │   ├── models/         # SQLModel database schemas
    │   │   ├── routers/        # REST API and WebSocket endpoints
    │   │   └── services/       # Core simulation engine and vector math
    │   ├── docker-compose.yml
    │   ├── Dockerfile
    │   └── requirements.txt
    ├── frontend/
    │   ├── index.html          # Tactical Radar UI
    │   ├── login.html          # Auth Interface
    │   ├── app.js              # WebSocket and Canvas rendering logic
    │   └── radar.png           # UI Favicon
    └── README.md

## ⚙️ Installation & Setup

### Prerequisites
* Docker and Docker Compose installed on your machine.

### Quick Start (Docker)

1. Clone the repository:

        git clone [https://github.com/HaticeKubraUnal/uav-swarm-simulation.git](https://github.com/HaticeKubraUnal/uav-swarm-simulation.git)
        cd uav-swarm-simulation/backend

2. Build and spin up the containers:

        docker-compose up -d --build

   (This command will simultaneously launch the FastAPI backend on Port 8000, PostgreSQL database on Port 5432, and Redis cache on Port 6379.)

3. Access the Application:
   * API Documentation (Swagger UI): http://localhost:8000/docs
   * Tactical Radar UI: Open the frontend folder in VSCode and launch login.html using the Live Server extension.

## 📡 Core Logic: Autonomous Movement

The simulation_service.py motor utilizes vector mathematics to simulate realistic engagement patterns. The UAV calculates the dynamic distance to the target, standardizes the directional vector, and applies its speed parameter to update the (x, y) coordinates continuously during the async loop.

## 🛡️ License

This project is developed for academic/internship purposes. All rights reserved.
