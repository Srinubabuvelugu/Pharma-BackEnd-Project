import mysql.connector as SQLC
from config import Config

def databaseConfig():
    db_config = SQLC.connect(
        host = Config.DB_HOST,
        user = Config.DB_USER,
        password = Config.DB_PASSWORD,
        database = Config.DB_NAME,
    )
    return db_config

