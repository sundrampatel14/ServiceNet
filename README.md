# Neo4j Flask Services (with Admin Graph Visualization)

This project is a Flask + Neo4j example implementing:

-   Admin can add/remove users
-   Admin dashboard with a graph visualization of users & service edges (vis-network)
-   Users can offer/request services, approve/reject requests
-   Service edges have durations (TTL) and are removed after expiry
-   Login via Flask-Login

## Windows Quick Start

1. Install Neo4j (Desktop or via Docker). Make sure Bolt listens on bolt://localhost:7687.
2. Create a virtual environment and install dependencies:
    ```
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    ```
3. Copy `.env.example` to `.env` and set NEO4J credentials, or set environment variables:
    - NEO4J_URI (default: bolt://localhost:7687)
    - NEO4J_USER (default: neo4j)
    - NEO4J_PASSWORD (your password)
    - FLASK_SECRET (optional)
4. Initialize constraints and create an admin:
    ```
    python init_db.py
    ```
5. (Optional) Populate dummy data:
    ```
    python dummy_data.py
    ```
6. Run the app:
    ```
    python app.py
    ```
7. Open: http://localhost:5000

-   Login as the admin created during init to access the admin dashboard with graph.
