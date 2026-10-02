from django.urls import path
from parking import views as v

urlpatterns = [
    path("api/health", v.health),
    path("api/bootstrap", v.bootstrap),
    path("api/players", v.auth_action, {"operation": "register"}),
    path("api/sessions", v.auth_action, {"operation": "login"}),
    path("api/end-game", v.end_game),
    path("api/parking-lots", v.lots),
    path("api/parking-lots/<str:park_id>", v.lots),
    path("api/parking-lots/<str:park_id>/claim", v.claim),
    path("api/parking-lots/<str:park_id>/refresh", v.refresh),
    path("api/vehicle-models", v.vehicle_models),
    path("api/vehicles", v.vehicles),
    path("api/vehicles/<int:vehicle_id>/recycle", v.recycle),
    path("api/my/vehicles", v.vehicles),
    path("api/my/claims", v.my_claims),
    path("api/parking-sessions", v.parking_sessions),
    path("api/my/parking-sessions", v.parking_sessions),
    path("api/parking-sessions/<int:session_id>/end", v.parking_end),
    path("api/reservations", v.reservations),
    path("api/my/reservations", v.reservations),
    path("api/reservations/<int:reservation_id>/cancel", v.reservation_cancel),
    path("api/my/wallet", v.wallet),
    path("api/my/operations", v.wallet),
]
