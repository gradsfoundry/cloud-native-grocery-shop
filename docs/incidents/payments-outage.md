# Incident: orders failed while payments was down

Detected: the "Orders are failing" alert fired; server errors on POST /orders rose above 0.
Cause: the payments service was stopped for maintenance; orders could not reach it and answered 502.
How we found it: orders' ERROR logs in Loki said "payments unreachable"; docker compose ps showed payments stopped.
Fix: started payments again; errors returned to 0 and the alert resolved.
Prevention: announce maintenance in advance, and keep orders' customers informed with a clear error when payments is unavailable.
