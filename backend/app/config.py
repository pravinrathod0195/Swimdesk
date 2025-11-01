from pydantic import BaseSettings

class Settings(BaseSettings):
    MONGO_URI: str = "mongodb://mongo:27017"
    DB_NAME: str = "supportdb"
    SECRET_KEY: str = "CHANGE_ME_RANDOM"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60*24*7
    UPLOAD_DIR: str = "/app/uploads"
    S3_ENABLED: bool = False
    S3_BUCKET: str = ""
    S3_ENDPOINT: str = ""
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    class Config:
        env_file = ".env"

settings = Settings()
