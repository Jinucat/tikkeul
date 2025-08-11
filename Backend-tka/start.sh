#!/bin/sh

# Gunicorn 실행(포그라운드, PID 1)
cd /home/tikkeul_admin
exec gunicorn --worker-class eventlet wsgi:app -b 0.0.0.0:5001