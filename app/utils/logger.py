import logging
from app.config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("app.log")
    ]
)

logger = logging.getLogger(__name__)


def log_request(method: str, path: str, status_code: int, user_id: int = None):
    """Log API request"""
    user_info = f" (User: {user_id})" if user_id else ""
    logger.info(f"{method} {path} - {status_code}{user_info}")


def log_error(error: Exception, context: str = ""):
    """Log application errors"""
    logger.error(f"Error in {context}: {str(error)}", exc_info=True) 