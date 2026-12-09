# Incident: the orders image would not start

What happened: tests passed and the image was pushed, but the container crashed at start-up.
Cause: main.py imported pricing.py, but the Dockerfile only copied main.py into the image.
How we found it: docker compose ps showed orders not running; its logs showed ModuleNotFoundError.
Fix: the Dockerfile copies every .py file.
Prevention: CI now starts each orders image and checks /health before pushing it.
