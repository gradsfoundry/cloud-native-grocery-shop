# Incident: orders would not start

What happened: starting the orders service failed with "error while attempting to bind on address".
Cause: another copy of the service was already running on port 8000.
How we found it: the last line of the error; netstat showed which process held port 8000.
Fix: stopped the first copy (or used another port).
