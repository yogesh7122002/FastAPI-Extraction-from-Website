from fastapi import FastAPI, HTTPException
import logging as log
from server_utils import start_local_db

# Configure logging to show all levels including INFO and DEBUG
log.basicConfig(
    level=log.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = FastAPI(     
    title="Web Scraper and info Prover",
    version='1.0'
)


@app.on_event("startup")
async def init_app():
    """
    Server Dependency Installation
    """
    log.info("################################ SERVER STARTUP ################################")

    if not start_local_db():
        log.error("Error while local Database setup")
        raise Exception("Error while DB Startup")
    

    log.info("############################# SERVER STARTUP COMPLETE ###############################")


@app.get("/")
def root():
    return {"status": "ok"}


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)