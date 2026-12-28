#!/usr/bin/python3
import sys
import logging

logging.basicConfig(stream=sys.stderr)
sys.path.insert(0, "/var/www/html/meowdybrain")  # Adjust to your symlinked path

from app import app as application  # assuming your Flask app is in app.py
