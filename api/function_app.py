import json
import logging
import mimetypes
import os
import uuid
from datetime import datetime, timedelta, timezone

import azure.functions as func
from azure.core.exceptions import ResourceExistsError
from azure.cosmos import CosmosClient, PartitionKey
from azure.storage.blob import BlobSasPermissions, BlobServiceClient, ContentSettings, generate_blob_sas

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

ALLOWED_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
    "text/plain",
}
MAX_FILE_SIZE = 10 * 1024 * 1024


def settings():
    return {
        "storage": os.environ["AZURE_STORAGE_CONNECTION_STRING"],
        "blob_container": os.environ.get("BLOB_CONTAINER", "documents"),
        "cosmos_endpoint": os.environ["COSMOS_ENDPOINT"],
        "cosmos_key": os.environ["COSMOS_KEY"],
        "database": os.environ.get("COSMOS_DATABASE", "fileshelf"),
        "container": os.environ.get("COSMOS_CONTAINER", "documents"),
    }


def document_container():
    config = settings()
    client = CosmosClient(config["cosmos_endpoint"], credential=config["cosmos_key"])
    database = client.create_database_if_not_exists(id=config["database"])
    return database.create_container_if_not_exists(
        id=config["container"], partition_key=PartitionKey(path="/owner")
    )


def blob_container():
    config = settings()
    service = BlobServiceClient.from_connection_string(config["storage"])
    return service.get_container_client(config["blob_container"])


def response(data, status=200):
    return func.HttpResponse(
        json.dumps(data),
        status_code=status,
        mimetype="application/json",
        headers={"Cache-Control": "no-store"},
    )


def error(message, status=400):
    return response({"error": message}, status)


@app.route(route="documents", methods=["GET"])
def list_documents(req: func.HttpRequest) -> func.HttpResponse:
    try:
        items = list(
            document_container().query_items(
                query="SELECT * FROM c WHERE c.owner = @owner ORDER BY c.uploadedAt DESC",
                parameters=[{"name": "@owner", "value": "public"}],
                enable_cross_partition_query=True,
            )
        )
        return response(items)
    except Exception:
        logging.exception("Could not load documents")
        return error("Could not load documents.", 500)


@app.route(route="documents", methods=["POST"])
def upload_document(req: func.HttpRequest) -> func.HttpResponse:
    try:
        uploaded_file = req.files.get("file")
        if not uploaded_file or not uploaded_file.filename:
            return error("Choose a file before uploading.")

        file_data = uploaded_file.read()
        content_type = uploaded_file.content_type or mimetypes.guess_type(uploaded_file.filename)[0]
        if content_type not in ALLOWED_TYPES:
            return error("Only PDF, PNG, JPG, WEBP, and TXT files are allowed.")
        if len(file_data) > MAX_FILE_SIZE:
            return error("Files must be 10 MB or smaller.")

        title = (req.form.get("title") or os.path.splitext(uploaded_file.filename)[0]).strip()
        tag = (req.form.get("tag") or "General").strip()
        document_id = str(uuid.uuid4())
        extension = os.path.splitext(uploaded_file.filename)[1].lower()
        blob_name = f"{document_id}{extension}"

        blobs = blob_container()
        try:
            blobs.create_container()
        except ResourceExistsError:
            pass
        blobs.upload_blob(
            name=blob_name,
            data=file_data,
            overwrite=False,
            content_settings=ContentSettings(content_type=content_type),
        )

        item = {
            "id": document_id,
            "owner": "public",
            "title": title[:120] or "Untitled document",
            "tag": tag[:40] or "General",
            "fileName": uploaded_file.filename,
            "blobName": blob_name,
            "contentType": content_type,
            "size": len(file_data),
            "uploadedAt": datetime.now(timezone.utc).isoformat(),
        }
        document_container().create_item(item)
        return response(item, 201)
    except Exception:
        logging.exception("Could not upload document")
        return error("Upload failed. Please try again.", 500)


@app.route(route="documents/{document_id}", methods=["DELETE"])
def delete_document(req: func.HttpRequest) -> func.HttpResponse:
    document_id = req.route_params.get("document_id")
    try:
        documents = document_container()
        item = documents.read_item(item=document_id, partition_key="public")
        blob_container().delete_blob(item["blobName"], delete_snapshots="include")
        documents.delete_item(item=document_id, partition_key="public")
        return response({"deleted": True})
    except Exception:
        logging.exception("Could not delete document")
        return error("Could not delete this document.", 500)


@app.route(route="documents/{document_id}/download", methods=["GET"])
def download_document(req: func.HttpRequest) -> func.HttpResponse:
    document_id = req.route_params.get("document_id")
    try:
        item = document_container().read_item(item=document_id, partition_key="public")
        config = settings()
        account_name = BlobServiceClient.from_connection_string(config["storage"]).account_name
        account_key = BlobServiceClient.from_connection_string(config["storage"]).credential.account_key
        token = generate_blob_sas(
            account_name=account_name,
            container_name=config["blob_container"],
            blob_name=item["blobName"],
            account_key=account_key,
            permission=BlobSasPermissions(read=True),
            expiry=datetime.now(timezone.utc) + timedelta(minutes=10),
        )
        url = f"https://{account_name}.blob.core.windows.net/{config['blob_container']}/{item['blobName']}?{token}"
        return func.HttpResponse(status_code=302, headers={"Location": url})
    except Exception:
        logging.exception("Could not prepare document download")
        return error("Could not open this document.", 500)
