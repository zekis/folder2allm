# AnythingLLM API Reference

## Base URL
- API Documentation: https://private-chat.tierneymorris.au/api/docs/
- API Key: G88TWGR-3BWMD97-Q7QHVJE-7XN9559

## Key Endpoints for Document Upload and Workspace Management

### Documents

#### Upload Document
- **Endpoint**: `POST /v1/document/upload`
- **Description**: Upload a new file to AnythingLLM to be parsed and prepared for embedding
- **Content-Type**: `multipart/form-data`
- **Parameters**:
  - `file` (required): The file to upload (string/binary)
  - `addToWorkspaces` (optional): Comma-separated text-string of workspace slugs to embed the document into post-upload (e.g., "workspace1,workspace2")
- **Response**: 
  ```json
  {
    "success": true,
    "error": null,
    "documents": [
      {
        "location": "custom-documents/anythingllm.txt-fc6bce64c-c162-4b43-9997-b068c007fe8b.json",
        "name": "anythingllm.txt-fc6bce64c-c162-4b43-9997-b068c007fe8b.json",
        "url": "file://users/tim/Documents/anything-llm/collector/hotdir/anythingllm.txt",
        "title": "anythingllm.txt",
        "docAuthor": "Unknown",
        "description": "Unknown",
        "docSource": "a text file uploaded by the user.",
        "chunkSource": "anythingllm.txt",
        "published": "1/16/2024, 3:07:00 PM",
        "wordCount": 93,
        "token_count_estimate": 115
      }
    ]
  }
  ```

#### Upload Document to Folder
- **Endpoint**: `POST /v1/document/upload/{folderName}`
- **Description**: Upload document to a specific folder

#### Get Documents
- **Endpoint**: `GET /v1/documents`
- **Description**: Get all documents

#### Get Documents by Folder
- **Endpoint**: `GET /v1/documents/folder/{folderName}`
- **Description**: Get documents in a specific folder

#### Get Accepted File Types
- **Endpoint**: `GET /v1/document/accepted-file-types`
- **Description**: Get list of supported file types

#### Create Folder
- **Endpoint**: `POST /v1/document/create-folder`
- **Description**: Create a new folder in documents

#### Move Files
- **Endpoint**: `POST /v1/document/move-files`
- **Description**: Move files within the documents storage directory

### Workspaces

#### Create Workspace
- **Endpoint**: `POST /v1/workspace/new`
- **Description**: Create a new workspace

#### Get All Workspaces
- **Endpoint**: `GET /v1/workspaces`
- **Description**: Get list of all workspaces

#### Get Workspace by Slug
- **Endpoint**: `GET /v1/workspace/{slug}`
- **Description**: Get specific workspace details

#### Update Workspace
- **Endpoint**: `POST /v1/workspace/{slug}/update`
- **Description**: Update workspace settings

#### Delete Workspace
- **Endpoint**: `DELETE /v1/workspace/{slug}`
- **Description**: Delete a workspace

#### Update Workspace Embeddings
- **Endpoint**: `POST /v1/workspace/{slug}/update-embeddings`
- **Description**: Update embeddings for a workspace (add/remove documents)

#### Get Workspace Chats
- **Endpoint**: `GET /v1/workspace/{slug}/chats`
- **Description**: Get chat history for a workspace

## Authentication
All API requests require the API key to be included in the request headers:
```
Authorization: Bearer G88TWGR-3BWMD97-Q7QHVJE-7XN9559
```

## Supported File Types
Based on the API, the following file types are likely supported:
- Markdown (.md)
- PDF (.pdf)
- Word documents (.docx, .doc)
- Excel files (.xlsx, .xls)
- Text files (.txt)

## Workflow for the Python App
1. Scan folder recursively for supported file types
2. Upload each file using `/v1/document/upload`
3. Create workspace using `/v1/workspace/new` with folder name
4. Add uploaded documents to workspace using `/v1/workspace/{slug}/update-embeddings`