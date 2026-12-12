import os
from dotenv import load_dotenv
load_dotenv()

class Settings:
    LOGFIRE_TOKEN = os.getenv('LOGFIRE_TOKEN')


settings = Settings()