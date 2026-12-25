from fastapi import APIRouter

from app.api.v1.appointments import router as appointments_router
from app.api.v1.auth import router as auth_router
from app.api.v1.doctors import router as doctors_router
from app.api.v1.patients import router as patients_router
from app.api.v1.staff import router as staff_router


api_router = APIRouter()
api_router.include_router(appointments_router)
api_router.include_router(auth_router)
api_router.include_router(doctors_router)
api_router.include_router(patients_router)
api_router.include_router(staff_router)
