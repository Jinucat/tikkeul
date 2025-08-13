#!/bin/sh

# Alpine Linux에서는 'service ssh start' 대신 'sshd'를 직접 실행하는 것이 일반적입니다.
/usr/sbin/sshd

# Nginx 포그라운드 실행
nginx -g "daemon off;"