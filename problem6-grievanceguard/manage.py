"""Create application users.  python manage.py add-user NAME officer"""
import argparse
import getpass
import os

from grie import store

p = argparse.ArgumentParser()
p.add_argument("command", choices=["add-user"])
p.add_argument("name")
p.add_argument("role", choices=store.ROLES)
a = p.parse_args()
pw = os.getenv("GRIE_NEW_PASSWORD") or getpass.getpass("Password (10+ characters): ")
store.add_user(store.connect(), a.name, pw, a.role)
print("User created.")
