FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m appuser && chown -R appuser /app
USER appuser
EXPOSE 8501
CMD ["sh","-c","python -m scripts.ingest && streamlit run app/streamlit_app.py --server.address=0.0.0.0"]
