from fastapi import APIRouter

from app.services.dataset_registry import get_dataset_catalog


router = APIRouter(prefix="/api")


@router.get("/datasets/catalog")
def dataset_catalog() -> dict:
    return get_dataset_catalog()
