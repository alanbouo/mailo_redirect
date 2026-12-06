FROM python:3.12-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir imap-tools requests

COPY forwarder.py filters.py ./

CMD ["python", "forwarder.py"]
