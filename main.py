from gevent import monkey
monkey.patch_all(thread=False)

from flask import Flask
from app.config.config import run

if __name__ == "__main__":
    run(Flask(__name__))

