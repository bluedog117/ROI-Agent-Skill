FROM python:3.11-slim
WORKDIR /app
COPY . /app
EXPOSE 8787
CMD ["python", "-m", "skill_roi", "serve", "--db", "/data/roi.sqlite", "--port", "8787"]
