FROM python:3.10-slim

# WORKDIR /home/tikkeul

# 웹 루트 변경 경로 설정
ENV BACK_ROOT /home/tikkeul

# 소스복사 및 db연결파일 추가
COPY ./tikkeul/ ${BACK_ROOT}
COPY requirements.txt .

# 패키지 설치
RUN pip install --no-cache-dir -r ./requirements.txt && \
	apt-get update && \
	apt-get install -y libpq-dev python3-dev

# 포트 노출
EXPOSE 5000

#서비스쉘
COPY start.sh /start.sh
RUN chmod +x /start.sh
CMD ["/start.sh"]