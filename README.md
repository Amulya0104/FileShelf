# FileShelf

FileShelf is a small document organizer for PDFs, images, and text files. It is designed as a practical Azure project: the site is hosted as a Static Web App, Azure Functions handles the API, Blob Storage holds uploaded files, and Cosmos DB stores the document details.

## What it does

- Upload PDF, PNG, JPG, WEBP, or TXT files up to 10 MB
- Give each file a title and category
- Search and filter documents
- Open a file through a short-lived Blob Storage link
- Remove a document and its stored file together

## Architecture

```mermaid
flowchart LR
    U[Browser] --> S[Azure Static Web Apps]
    S --> F[Python Azure Functions]
    F --> B[Azure Blob Storage\nfile content]
    F --> C[Azure Cosmos DB\ndocument metadata]
```

## Project layout

```text
file-shelf/
├── web/                 static frontend
├── api/                 Python Azure Functions app
└── README.md
```

## Run locally

### Frontend

Open `web/index.html` with a local static server. The frontend expects the API at `/api`; the Azure Static Web Apps CLI is the easiest way to run both sides together.

### API

1. Install a current Python release locally and Azure Functions Core Tools. Azure Static Web Apps deploys this API on its supported Python 3.11 managed runtime.
2. In `api`, create and activate a virtual environment.
3. Install dependencies with `pip install -r requirements.txt`.
4. Copy `local.settings.sample.json` to `local.settings.json`.
5. Replace the Cosmos DB settings with either the Cosmos DB Emulator values or your Azure Cosmos DB account values.
6. Start it with `func start`.

For local Blob Storage, install and start Azurite, then keep `UseDevelopmentStorage=true` in the storage connection settings.

## Azure deployment

Create these resources only if you have a free/student subscription or credits available:

1. A **Cosmos DB for NoSQL** account. Turn on **Free Tier** when creating it.
2. A standard Azure Storage account and a private blob container named `documents`.
3. An Azure Function App for Python. Add the values in `local.settings.sample.json` as Function App application settings.
4. An Azure Static Web App. Connect it to this repository, set the app location to `/web` and the API location to `/api`. Static Web Apps deploys the managed Functions API with the frontend. Add the same storage and Cosmos settings to the Static Web App application settings.

Never commit `local.settings.json`, account keys, or connection strings.

## CV description

> Built FileShelf, a serverless document organizer using Azure Static Web Apps, Python Azure Functions, Azure Blob Storage, and Azure Cosmos DB. Implemented file upload, metadata search, short-lived download links, and cloud deployment configuration.
