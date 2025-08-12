from typing import Annotated

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select, insert
import uvicorn
from pydantic_settings import BaseSettings, SettingsConfigDict
from model import InfoOrm
from pydantic import BaseModel
from fastapi import Query, Depends


class InfoAdd(BaseModel):
    title: Annotated[str | None, Query(None, max_length=24)]
    description: Annotated[str | None, Query(None, max_length=100)]


InfoDep = Annotated[InfoAdd, Depends()]

class Settings(BaseSettings):
    DB_NAME: str | None = None
    DB_PORT: int | None = None
    DB_USER: str | None = None
    DB_PASS: str | None = None
    DB_HOST: str | None = None

    model_config = SettingsConfigDict(env_file=".env")

    @property
    def DB_URL(self):
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASS}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

settings = Settings()

engine = create_async_engine(settings.DB_URL)

async_session = async_sessionmaker(bind=engine, expire_on_commit=False)

app = FastAPI()


@app.get("/get_info")
async def get_info():
    async with async_session() as session:
        query = select(InfoOrm)
        res = await session.execute(query)
        return {
            "Status": "Ok",
            "Data": res.scalars().all()
        }


@app.post("/add_info")
async def create_info(
    data: InfoDep
):
    async with async_session() as session:
        stmt = insert(InfoOrm).values(**data.model_dump()).returning(InfoOrm.title, InfoOrm.description)
        result = await session.execute(stmt)
        await session.commit()
        return {
            "status": "OK",
            "data": result.mappings().all()}

if __name__ == '__main__':
    uvicorn.run(app="main:app", host="0.0.0.0", reload=True)
