# Docker
docker build -t tiara-backend:latest .
docker run -d -p 8000:8000 -e PORT=8000 --name tiara-backend-app tiara-backend 

# Cloud Run

Sample - https://github.com/GoogleCloudPlatform/python-docs-samples/tree/main/run/django

https://cloud.google.com/run/docs/securing/managing-access#making_a_service_public

gcloud run deploy