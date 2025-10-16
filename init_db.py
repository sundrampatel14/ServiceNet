import getpass
from models import create_constraints, create_user
from werkzeug.security import generate_password_hash

def main():
    create_constraints()
    print("Constraints created/ensured.")
    admin_name = input("Enter admin username to create (or press Enter to skip): ").strip()
    if admin_name:
        pwd = getpass.getpass("Admin password: ")
        create_user(admin_name, generate_password_hash(pwd), is_admin=True)
        print(f"Admin '{admin_name}' created.")
    else:
        print("Skipping admin creation.")

if __name__ == "__main__":
    main()
