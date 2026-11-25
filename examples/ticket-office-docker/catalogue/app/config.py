import os

# the configuration of catalogue, read from the environment when the service starts

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./catalogue.db")
REPLY_DELAY = float(os.environ.get("REPLY_DELAY", "0"))  # only for the demo: seconds before a reply to POST
