#!/bin/sh

# Gunicorn 실행(포그라운드, PID 1)
cd /home/tikkeul_admin
exec gunicorn --worker-class eventlet wsgi:app -b 0.0.0.0:5001 \
    --access-logfile - \
    --error-logfile - \
    --access-logformat '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s"'