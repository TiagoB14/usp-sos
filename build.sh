#!/usr/bin/env bash
# Script de build usado pelo Render (um único Web Service: API + frontend).
set -o errexit

pip install -r backend/requirements.txt

# Build do React: vai para frontend/dist, de onde o Django (WhiteNoise) serve os arquivos.
cd frontend
npm ci
npm run build
cd ..

cd backend
python manage.py collectstatic --no-input
python manage.py migrate

# O db.sqlite3 não vai para o repositório, então o banco é recriado e
# populado com os dados de exemplo a cada deploy.
python manage.py seed
