from uuid import UUID

from fastapi import Header

from .board import (BoardIn, BoardOut, CreatedBoard, ContributeIn, initialize,
                    create_board, read_board, contribute)
from .capabilities import read_lesson, list_practice
from .delegation import Children
from .schemas import ErrorOut

MCP_TOOLS = [read_lesson, list_practice]


def register(app, database, compare_handler, feature_tools):
    errors = {401: {"model": ErrorOut}, 403: {"model": ErrorOut},
              409: {"model": ErrorOut}, 503: {"model": ErrorOut}}

    @app.post("/boards", response_model=CreatedBoard, responses=errors)
    def create(request: BoardIn):
        """Create a single original VLAN misconception board; save its local bearer capability."""
        return create_board(database(), request)

    @app.get("/boards/{identity}", response_model=BoardOut, responses=errors)
    def read(identity: UUID, authorization: str | None = Header(default=None)):
        return read_board(database(), identity, authorization)

    @app.post("/boards/{identity}/contributions", response_model=BoardOut, responses=errors)
    async def write(identity: UUID, request: ContributeIn,
                    authorization: str | None = Header(default=None)):
        """Ask one scoped specialist; atomically commit only at the expected board revision."""
        return await contribute(database(), feature_tools or Children(), identity, request, authorization)
