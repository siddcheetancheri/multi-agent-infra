FROM python:3.11-slim
WORKDIR /app
# copy SDK and agent code
COPY sdk/python/agent_sdk /app/agent_sdk
COPY apps/agents/echo/app /app/app
# deps for the SDK + serving
RUN pip install --no-cache-dir fastapi pydantic uvicorn
EXPOSE 8010
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]
