from celery import Celery
from app.core.config import settings

celery = Celery(__name__, broker=settings.REDIS_URL)


@celery.task
def send_email(email):
    print("sending email", email)
