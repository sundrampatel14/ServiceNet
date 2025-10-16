from models import create_user, create_service, user_offers_service, request_service
from werkzeug.security import generate_password_hash
import random

def create_users(n=30):
    for i in range(1, n+1):
        username = f"user{i:02d}"
        create_user(username, generate_password_hash("password"), is_admin=False)

def create_services_list():
    services = ["Plumbing", "Tutoring", "Gardening", "IT Support", "Driving", "Painting",
                "Electrical", "Babysitting", "Carpentry", "Cleaning"]
    for s in services:
        create_service(s, description=f"{s} service")
    return services

def random_offers(services):
    for i in range(1, 31):
        username = f"user{i:02d}"
        offered = random.sample(services, k=random.randint(0,2))
        for s in offered:
            user_offers_service(username, s)

def random_requests(services):
    for _ in range(40):
        a = random.randint(1,30)
        b = random.randint(1,30)
        if a == b: continue
        svc = random.choice(services)
        duration = random.choice([30, 60, 120, 240])
        request_service(f"user{a:02d}", f"user{b:02d}", svc, duration_minutes=duration)

if __name__ == "__main__":
    print("Creating users...")
    create_users()
    print("Creating services...")
    services = create_services_list()
    print("Assigning random offers...")
    random_offers(services)
    print("Creating random requests...")
    random_requests(services)
    print("Done.")
