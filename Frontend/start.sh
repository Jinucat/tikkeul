#!/bin/sh

# 백엔드 올라올때까지 기다림
until getent hosts backend-tk.backend; do
  echo "[wait] DNS 등록 전입니다. backend 호스트 기다리는 중..."
  sleep 2
done

until getent hosts backend-tka.backend; do
  echo "[wait] DNS 등록 전입니다. backend_tka 호스트 기다리는 중..."
  sleep 2
done

# Alpine Linux에서는 'service ssh start' 대신 'sshd'를 직접 실행하는 것이 일반적입니다.
/usr/sbin/sshd

# Nginx 포그라운드 실행
nginx -g "daemon off;"