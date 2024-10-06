from flask import Flask
from app.config.config import run

app = Flask(__name__)

if __name__ == "__main__":
    run(app)