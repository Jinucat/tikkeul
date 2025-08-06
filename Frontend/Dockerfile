FROM nginx:alpine

# 웹 루트 변경 경로 설정
ENV DOC_ROOT /home/tikkeul
ENV DOC_ROOT2 /home/tikkeul_admin

# Nginx 기본 설정 디렉토리 생성 (필요하다면)
RUN mkdir -p /etc/nginx/conf.d

# 소스 복사
COPY ./tikkeul/ ${DOC_ROOT}
COPY ./tikkeul_admin/ ${DOC_ROOT2}
COPY start.sh /start.sh

# SSH 설치
RUN apk update && \
    apk add openssh && \
    mkdir /var/run/sshd && \
	ssh-keygen -A

# root 비밀번호 설정(예: root / root)
RUN echo 'root:1' | chpasswd

# PermitRootLogin 허용
RUN sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config

# Nginx 설정 파일 복사 및 활성화
COPY vhosts.conf /etc/nginx/conf.d/default.conf

# 포트 노출  
EXPOSE 80
EXPOSE 22

# 서비스 쉘 실행
RUN chmod +x /start.sh

# start.sh 스크립트를 진입점으로 설정
ENTRYPOINT ["/start.sh"]