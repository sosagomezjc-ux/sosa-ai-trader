FROM python:3.12-slim
WORKDIR /app
COPY trader.py market.py paper.py historical.py ./
RUN mkdir /data && chown 10001:10001 /data
USER 10001
ENV PYTHONUNBUFFERED=1
CMD ["python","paper.py","--state","/data/state.json"]
