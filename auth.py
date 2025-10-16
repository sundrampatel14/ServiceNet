from flask_login import UserMixin, LoginManager
from models import get_user
from werkzeug.security import check_password_hash

login_manager = LoginManager()
login_manager.login_view = "login"

class User(UserMixin):
    def __init__(self, username, password_hash, is_admin=False):
        self.id = username
        self.username = username
        self.password_hash = password_hash
        self.is_admin = is_admin

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

@login_manager.user_loader
def load_user(user_id):
    rec = get_user(user_id)
    if not rec:
        return None
    return User(username=rec["username"], password_hash=rec["password"], is_admin=rec.get("is_admin", False))
