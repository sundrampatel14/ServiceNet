import os
from neo4j import GraphDatabase
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

NEO4J_URI = os.environ.get("NEO4J_URI")
NEO4J_USER = os.environ.get("NEO4J_USER")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

def close_driver():
    driver.close()

def create_constraints():
    with driver.session() as s:
        s.run("CREATE CONSTRAINT IF NOT EXISTS FOR (u:User) REQUIRE u.username IS UNIQUE")
        s.run("CREATE CONSTRAINT IF NOT EXISTS FOR (s:Service) REQUIRE s.name IS UNIQUE")

def create_user(username, password_hash, is_admin=False):
    with driver.session() as s:
        s.run(
            "CREATE (u:User {username:$username, password:$password, is_admin:$is_admin})",
            username=username, password=password_hash, is_admin=is_admin
        )

# def create_user(username, password, email="", department="", skills="", avg_rating=0):
#     with driver.session() as s:
#         s.run(
#             "CREATE (u:User {username:$username, password:$password, email:$email, department:$department, skills:$skills, avg_rating:$avg_rating})",
#             username=username, password=password, email=email, department=department, skills=skills, avg_rating=avg_rating
#         )

def delete_user(username):
    with driver.session() as s:
        s.run("MATCH (u:User {username:$username}) DETACH DELETE u", username=username)

def get_user(username):
    with driver.session() as s:
        rec = s.run("MATCH (u:User {username:$username}) RETURN u.username AS username, u.password AS password, u.is_admin AS is_admin",
                    username=username).single()
        return rec.data() if rec else None

def list_users():
    with driver.session() as s:
        rows = s.run("MATCH (u:User) RETURN u.username AS username, u.is_admin AS is_admin ORDER BY u.username")
        return [r.data() for r in rows]

def create_service(name):
    with driver.session() as s:
        s.run("MERGE (s:Service {name:$name})", name=name)

def list_services():
    with driver.session() as s:
        rows = s.run("MATCH (s:Service) RETURN s.name AS name, s.description AS description ORDER BY s.name")
        return [r.data() for r in rows]

def user_offers_service(username, service_name):
    with driver.session() as s:
        s.run("""
            MATCH (u:User {username:$username}), (s:Service {name:$service})
            MERGE (u)-[:OFFERS]->(s)
        """, username=username, service=service_name)

def user_stops_offering(username, service_name):
    with driver.session() as s:
        s.run("""
            MATCH (u:User {username:$username})-[r:OFFERS]->(s:Service {name:$service})
            DELETE r
        """, username=username, service=service_name)

def request_service(from_user, to_user, service_name, duration_minutes=60):
    now = datetime.utcnow().isoformat()
    with driver.session() as s:
        s.run("""
            MATCH (a:User {username:$from_user}), (b:User {username:$to_user})
            MERGE (a)-[req:REQUESTS {service:$service, status:'pending', requested_at:$now, duration_minutes:$duration}]->(b)
        """, from_user=from_user, to_user=to_user, service=service_name, now=now, duration=duration_minutes)

# def request_service(requester, provider, service_name, duration_hours):
#     expire_time = datetime.utcnow().isoformat()
#     with driver.session() as s:
#         s.run("""
#             MATCH (r:User {username:$requester}), (p:User {username:$provider}), (s:Service {name:$service})
#             MERGE (r)-[:SERVICE_REQUESTED {requested_at: datetime(), expires_at: datetime()}]->(p)
#         """, requester=requester, provider=provider, service=service_name)


def list_requests_for_user(username):
    with driver.session() as s:
        rows = s.run("""
            MATCH (a:User)-[r:REQUESTS]->(b:User {username:$username})
            RETURN a.username AS from_user, r.service AS service, r.status AS status, r.requested_at AS requested_at, r.duration_minutes AS duration
            ORDER BY r.requested_at DESC
        """, username=username)
        return [r.data() for r in rows]

def respond_to_request(from_user, to_user, service_name, approve: bool):
    with driver.session() as s:
        if approve:
            now = datetime.utcnow()
            s.run("""
                MATCH (a:User {username:$from_user})-[r:REQUESTS {service:$service}]->(b:User {username:$to_user})
                SET r.status = 'approved', r.responded_at = $now_iso
                CREATE (a)-[p:SERVICE_PROVIDED {
                    service: $service,
                    started_at: $now_iso,
                    duration_minutes: r.duration_minutes,
                    expires_at: datetime(r.requested_at) + duration({minutes: toInteger(r.duration_minutes)})
                }]->(b)
            """, from_user=from_user, to_user=to_user, service=service_name, now_iso=now.isoformat())
        else:
            s.run("""
                MATCH (a:User {username:$from_user})-[r:REQUESTS {service:$service}]->(b:User {username:$to_user})
                SET r.status = 'rejected', r.responded_at = $now
            """, from_user=from_user, to_user=to_user, service=service_name, now=datetime.utcnow().isoformat())

def remove_expired_service_relationships():
    with driver.session() as s:
        s.run("""
            MATCH ()-[r:SERVICE_PROVIDED]->()
            WHERE r.expires_at <= datetime()
            DELETE r
        """)

def get_user_connections(username):
    with driver.session() as s:
        rows = s.run("""
            MATCH (u:User {username:$username})
            OPTIONAL MATCH (u)-[op:OFFERS]->(s:Service)
            OPTIONAL MATCH (other:User)-[p:SERVICE_PROVIDED]->(u)
            OPTIONAL MATCH (u)-[p2:SERVICE_PROVIDED]->(other2:User)
            RETURN u.username AS username,
                   collect(DISTINCT s.name) AS offers,
                   collect(DISTINCT other.username) AS providers,
                   collect(DISTINCT other2.username) AS consumers
        """, username=username)
        rec = rows.single()
        return rec.data() if rec else {"username": username, "offers": [], "providers": [], "consumers": []}


def provide_service(user, service_name):
    with driver.session() as s:
        s.run("""
            MATCH (u:User {username:$user})
            MERGE (s:Service {name:$service})
            MERGE (u)-[:SERVICE_PROVIDED]->(s)
        """, user=user, service=service_name)
        
def get_graph_data():
    with driver.session() as s:
        nodes = []
        edges = []
        result = s.run("""
            MATCH (u:User)-[p:SERVICE_PROVIDED]->(s:Service)
            RETURN u, p, s
        """)
        for record in result:
            user_node = record["u"]
            service_node = record["s"]
            if {"id": user_node.id} not in nodes:
                nodes.append({"id": user_node.id, "label": user_node["username"], "group": "user"})
            if {"id": service_node.id} not in nodes:
                nodes.append({"id": service_node.id, "label": service_node["name"], "group": "service"})
            edges.append({"from": user_node.id, "to": service_node.id, "color":"green", "label":"provides"})
        
        result2 = s.run("""
            MATCH (r:User)-[req:SERVICE_REQUESTED]->(p:User)
            RETURN r, req, p
        """)
        for record in result2:
            edges.append({"from": record["r"].id, "to": record["p"].id, "color":"red", "label":"requested"})
        
        return {"nodes": nodes, "edges": edges}