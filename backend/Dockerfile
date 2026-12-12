FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN groupadd -g 10001 app && useradd -u 10001 -g app -M -s /usr/sbin/nologin app
COPY requirements.txt constraints-linux.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c constraints-linux.txt
COPY --chown=app:app . .
USER app
EXPOSE 8000
CMD ["gunicorn","config.wsgi:application","--bind","0.0.0.0:8000","--workers","2","--threads","2","--timeout","90","--access-logfile","-","--access-logformat","%(m)s %(U)s %(s)s %(D)s","--error-logfile","-"]
