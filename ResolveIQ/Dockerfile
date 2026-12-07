FROM python:3.13-slim
WORKDIR /app
COPY app.py .
COPY static static
ENV HOST=0.0.0.0 PORT=8000 RESOLVEIQ_DB=/data/helpdesk.db
RUN mkdir /data && chown 10001:10001 /data
USER 10001
EXPOSE 8000
VOLUME ["/data"]
CMD ["python", "app.py"]
