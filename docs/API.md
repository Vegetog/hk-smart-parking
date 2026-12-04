# HTTP API

Routes below share the `/api` prefix and return JSON. Times are ISO 8601 with an offset. Timestamps are stored in UTC and tariffs use Hong Kong local time. Monetary responses include formatted coins and integer minor units (100 per coin).

Call `GET /bootstrap` to obtain the CSRF token and browser cookie. For writes, send JSON with `X-CSRFToken` and an `Idempotency-Key` of 1–100 characters. Registration and sign-in set an HttpOnly session cookie. An identical retry using the same key returns the original result. Reusing it for a different request returns HTTP 409.

| Method and route | Input or purpose |
| --- | --- |
| GET /health | Check service health |
| POST /players, POST /sessions | Register or sign in with a nickname |
| GET /parking-lots | Filter using q, type, district, height_mm, max_price, available, bbox, offset and limit (up to 100) |
| GET /parking-lots/{id} | Inspect vacancy by vehicle type, tariffs, height limits and operator |
| POST /parking-lots/{id}/refresh | Refresh vacancy (30-second cooldown) |
| POST /parking-lots/{id}/claim | Acquire operating rights |
| GET /vehicle-models, GET /my/vehicles | List catalogue entries or owned vehicles |
| POST /vehicles | Buy a vehicle using model_id |
| POST /vehicles/{id}/recycle | Recycle a vehicle |
| POST /parking-sessions | Start parking using vehicle_id and availability_id |
| POST /parking-sessions/{id}/end | Settle the session and return its charge |
| GET /my/parking-sessions | List parking history and charge details |
| POST /reservations | Book vehicle_id and availability_id between start_at and end_at |
| POST /reservations/{id}/cancel | Cancel an upcoming reservation |
| GET /my/reservations | List bookings, states and reasons for failure |
| GET /my/claims | List current operating rights, occupancy and income |
| GET /my/wallet, GET /my/operations | Read balance and transaction history |
| POST /end-game | Send confirm=true to end the game and revoke the session |

The bounding box is west, south, east, north. For a fresh, exact type A observation, effective capacity subtracts active stays and due reservation holds from the source count, with a lower bound of zero. Direct parking also protects the peak overlap of accepted future bookings. A type B indicator of availability supplies no exact count.

Domain errors return a readable detail and a machine-readable code. Invalid input returns 400, missing authentication 401, denied access 403, missing resources 404 and conflicting operations 409. Django can return HTML for a rejected CSRF token.
