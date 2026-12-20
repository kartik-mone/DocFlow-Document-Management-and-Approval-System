from fastapi import FastAPI
from app.controllers import auth_controller, document_controller, user_controller
from app.database import Base, engine
import app.models  # registers the tables

Base.metadata.create_all(engine)

api = FastAPI(title="DocFlow")

for module in (auth_controller, document_controller, user_controller):
    api.include_router(module.router)
