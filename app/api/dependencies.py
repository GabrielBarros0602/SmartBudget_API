"""What endpoints ask for."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db

# scope="function" ends the session before the response is sent. The default ends
# it after, and a commit that failed would already have been answered as a success.
DbSession = Annotated[Session, Depends(get_db, scope="function")]
