FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python fix_bot.py
RUN mkdir -p data
EXPOSE 10000
CMD ["python", "bot.py"]
