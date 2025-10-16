# test_connection.py
import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

uri = os.environ.get("NEO4J_URI")
user = os.environ.get("NEO4J_USER")
pwd  = os.environ.get("NEO4J_PASSWORD")

print("Testing Neo4j connection with:")
print(" URI:", uri)
print(" USER:", user)
print(" PASSWORD present:", bool(pwd))

try:
    driver = GraphDatabase.driver(uri, auth=(user, pwd))
    # verify_connectivity is simple and helpful
    driver.verify_connectivity()
    with driver.session() as s:
        r = s.run("RETURN 1 AS ok").single()
        print("Connected OK, cypher test returned:", r["ok"])
    driver.close()
except Exception as e:
    print("Connection failed:")
    print(type(e).__name__, e)
