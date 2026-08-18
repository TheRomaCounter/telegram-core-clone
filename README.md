# Telegram Core Clone Architecture

A high-performance full-stack communication platform replicating core components of Telegram, featuring a synchronized multi-client PyQt6 desktop app, asynchronous WebSockets, persistent PostgreSQL storage, and automated static media cloud capabilities.

## 🛠️ Tech Stack
* **FastAPI** — High-velocity asynchronous Python web framework orchestration layer.
* **WebSockets** — Full-duplex real-time client-server communication routing pipeline.
* **SQLAlchemy 2.0 & PostgreSQL** — Enterprise-grade persistence layer utilizing async drivers for relational records.
* **PyQt6** — Modular native desktop graphical layout manager using decoupled custom style themes.
* **PyInstaller** — Binary bundling utility compilation wrapper.

## 📐 Chat Flow Lifecycle Network Diagram

```mermaid
graph TD
    Client1[PyQt6 Client 1] -->|1. WS Send: Hello| FastAPI[FastAPI Connection Broker]
    FastAPI -->|2. Async INSERT INTO messages| Postgres[(PostgreSQL Core DB)]
    FastAPI -->|3. WS Broadcast Payload| Client1
    FastAPI -->|3. WS Broadcast Payload| Client2[PyQt6 Client 2]
    
    Client2 -->|POST /upload multipart| FastAPI
    FastAPI -->|Saves byte buffers| Storage[Local OS Storage: /static]
    FastAPI -->|WS Broadcast file_url| Client1
```

## 📂 Project Structure

```text
tg_clone/
├── backend/
│   ├── app/
│   │   ├── config.py         # App variable verification schemes
│   │   ├── database.py       # Async engine configuration factories
│   │   ├── main.py           # REST endpoints, file utilities, and WebSocket manager
│   │   ├── models.py         # Relational database mappings (Users, Messages)
│   │   └── schemas.py        # Strict structural input filtering rules
│   ├── Dockerfile            # Server build optimization rules
│   ├── docker-compose.yml    # App orchestration (FastAPI, Postgres, Redis)
│   └── requirements.txt      # Backend dependency manifest
├── desktop_client/
│   ├── main.py               # Desktop event hooks and QThread listeners
│   └── requirements.txt      # Client GUI dependency manifest
└── README.md                 # System overview and operational setups
```

## 🚀 Getting Started

### Prerequisites
Make sure **Docker Desktop** is running on your engine.

### Launching the Backend Network

1. Go to the backend folder:
   ```bash
   cd backend
   ```

2. Boot up the network layer:
   ```bash
   docker compose up -d --build
   ```
The backend gateway server will bind instantly at: 👉 **http://localhost:8000**

### Launching the PyQt6 Workspaces

1. Navigate to the client directory folder:
   ```bash
   cd ../desktop_client
   ```

2. Install client-side module requirements:
   ```bash
   pip install -r requirements.txt
   ```

3. Initialize the desktop workspace:
   ```bash
   python main.py
   ```

To bundle the application into a portable zero-dependency executable file (`telegram.exe`), execute:
```bash
python -m PyInstaller --onefile --noconsole main.py
```
