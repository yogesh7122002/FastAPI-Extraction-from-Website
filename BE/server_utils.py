import tempfile
import docker 
import docker.errors
import os
import shutil
import logging
log = logging.getLogger("uvicorn")
log.setLevel(logging.DEBUG)

def get_running_container_names():
    client = docker.from_env()
    try:
        containers = client.containers.list()
        return [container.name for container in containers]
    except Exception as e:
        log.error("Error while getting running containers: %s", str(e))

    return []


def start_local_db():
    try:
        log.info("Starting the local db")
        container_list = get_running_container_names()
        if "market_postgres" in container_list:
            log.info("Postgres DB container already running")
            return True
        
        try:
            client = docker.from_env()
        except Exception as e:
            log.error(f"Failed to connect to Docker daemon: {str(e)}")
            raise
            
        images = client.images.list()
        image_found = False
        for image in images:
            if "market_postgres" in str(image.tags):
                log.info("Found existing market_postgres image")
                image_found = True
                break
        
        if not image_found:
            log.info("Postgres image not found locally, building it")
            dockerfile_dir = os.path.join(os.path.dirname(__file__), "docker_files")
            dockerfile_path = os.path.join(dockerfile_dir, "pg_db")
            log.info(f"Dockerfile path: {dockerfile_path}")
            
            if not os.path.exists(dockerfile_path):
                raise FileNotFoundError(f"Dockerfile not found at {dockerfile_path}")
            
            if not os.path.exists(os.path.join(dockerfile_dir, "custom_pg_config.conf")):
                raise FileNotFoundError(f"custom_pg_config.conf not found at {dockerfile_dir}")
            
            with tempfile.TemporaryDirectory() as temp_dir:
                shutil.copy(dockerfile_path, os.path.join(temp_dir, "Dockerfile"))
                shutil.copy(os.path.join(dockerfile_dir, "custom_pg_config.conf"), os.path.join(temp_dir, "custom_pg_config.conf"))
                log.info("Building Docker image...")
                client.images.build(path=temp_dir, dockerfile="Dockerfile", tag="market_postgres")
            log.info("Building the Postgresql docker image finished successfully")
        
        # Try to run the container
        try:
            log.info("Starting market_postgres container")
            client.containers.run("market_postgres", detach=True, name="market_postgres", 
                                environment={
                                    "POSTGRES_DB": "postgres",
                                    "POSTGRES_USER": "postgres", 
                                    "POSTGRES_PASSWORD": "mypassword"
                                })
            log.info("Postgres container started successfully")
        except docker.errors.APIError as e:
            if "already in use" in str(e):
                log.info("Container name already exists, attempting to start it")
                container = client.containers.get("market_postgres")
                if container.status == "exited":
                    container.start()
                    log.info("Existing Postgres container restarted")
                else:
                    log.info("Container is already running")
            else:
                raise
        
        return True
    except Exception as e:
        log.error(f"Error while Local Db startup: {type(e).__name__}: {str(e)}", exc_info=True)
        return False