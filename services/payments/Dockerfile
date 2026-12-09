FROM python:3.15-slim
WORKDIR /app
RUN pip3 install uv
COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev --locked
COPY main.py ./
ENV PYTHONUNBUFFERED=1
EXPOSE 8001
CMD ["uv", "run", "--no-dev", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
