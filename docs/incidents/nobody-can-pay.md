# Incident: nobody could pay

What happened: every order failed with "payments service said 401".
Cause: the payments API key was changed in payments only; orders still sent the old key.
How we found it: orders' logs showed the 401 from payments; payments' logs said "wrong or missing API key".
Fix: restored the shared key, so both services use the same value from .env.
Prevention: change a shared secret in every service at the same time.
