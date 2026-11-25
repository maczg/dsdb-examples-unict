import os

# the configuration of booking: its database, where catalogue is, how to call it

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./booking.db")
CATALOGUE_URL = os.environ.get("CATALOGUE_URL", "http://127.0.0.1:8001")
CATALOGUE_TIMEOUT = float(os.environ.get("CATALOGUE_TIMEOUT", "2"))
CATALOGUE_ATTEMPTS = int(os.environ.get("CATALOGUE_ATTEMPTS", "3"))
PAUSE = float(os.environ.get("PAUSE", "0.5"))            # seconds before the second attempt
REPLY_DELAY = float(os.environ.get("REPLY_DELAY", "0"))  # only for the demo: seconds before a reply
