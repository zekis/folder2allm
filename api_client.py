"""
AnythingLLM API client for document upload and workspace management.
"""

import json
import requests
from pathlib import Path
from typing import List, Dict, Optional, Union
from datetime import datetime


class APIError(Exception):
    """Custom exception for API errors."""
    pass


class AnythingLLMClient:
    """Client for interacting with AnythingLLM API."""
    
    def __init__(self, api_url: str, api_key: str, timeout_seconds: int = 30):
        """
        Initialize API client.
        
        Args:
            api_url (str): Base URL of the AnythingLLM API
            api_key (str): API key for authentication
            timeout_seconds (int): Request timeout in seconds
        """
        self.api_url = api_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout_seconds
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {api_key}',
            'User-Agent': 'AnythingLLM-Document-Uploader/1.0'
        })
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """
        Make HTTP request to API.
        
        Args:
            method (str): HTTP method (GET, POST, etc.)
            endpoint (str): API endpoint (without base URL)
            **kwargs: Additional arguments for requests
            
        Returns:
            requests.Response: Response object
            
        Raises:
            APIError: If request fails
        """
        url = f"{self.api_url}{endpoint}"
        kwargs.setdefault('timeout', self.timeout)
        
        try:
            response = self.session.request(method, url, **kwargs)
            
            # Check for authentication errors
            if response.status_code == 401:
                raise APIError("Authentication failed. Please check your API key.")
            elif response.status_code == 403:
                raise APIError("Access forbidden. Please check your API permissions.")
            
            return response
            
        except requests.exceptions.Timeout:
            raise APIError(f"Request timeout after {self.timeout} seconds")
        except requests.exceptions.ConnectionError:
            raise APIError(f"Cannot connect to AnythingLLM at {self.api_url}")
        except requests.exceptions.RequestException as e:
            raise APIError(f"Request failed: {e}")
    
    def _handle_response(self, response: requests.Response) -> Dict:
        """
        Handle API response and extract JSON data.
        
        Args:
            response (requests.Response): Response object
            
        Returns:
            Dict: Parsed JSON response
            
        Raises:
            APIError: If response indicates error or contains invalid JSON
        """
        try:
            data = response.json()
        except json.JSONDecodeError:
            raise APIError(f"Invalid JSON response from API (status {response.status_code})")
        
        # Check for API-level errors
        if not response.ok:
            error_msg = data.get('message', f'HTTP {response.status_code}')
            raise APIError(f"API error: {error_msg}")
        
        # Check for application-level errors
        if isinstance(data, dict) and data.get('success') is False:
            error_msg = data.get('error', 'Unknown error')
            raise APIError(f"Operation failed: {error_msg}")
        
        return data
    
    def test_connection(self) -> bool:
        """
        Test connection to AnythingLLM API.
        
        Returns:
            bool: True if connection successful
            
        Raises:
            APIError: If connection fails
        """
        try:
            response = self._make_request('GET', '/api/v1/auth')
            self._handle_response(response)
            return True
        except APIError:
            raise
    
    def get_workspaces(self) -> List[Dict]:
        """
        Get list of all workspaces.
        
        Returns:
            List[Dict]: List of workspace information
            
        Raises:
            APIError: If request fails
        """
        response = self._make_request('GET', '/api/v1/workspaces')
        data = self._handle_response(response)
        return data.get('workspaces', [])
    
    def get_workspace_by_slug(self, slug: str) -> Optional[Dict]:
        """
        Get workspace information by slug.
        
        Args:
            slug (str): Workspace slug
            
        Returns:
            Optional[Dict]: Workspace information or None if not found
            
        Raises:
            APIError: If request fails
        """
        try:
            response = self._make_request('GET', f'/api/v1/workspace/{slug}')
            data = self._handle_response(response)
            return data.get('workspace')
        except APIError as e:
            if 'not found' in str(e).lower() or '404' in str(e):
                return None
            raise
    
    def workspace_exists(self, name: str) -> bool:
        """
        Check if workspace exists by name.
        
        Args:
            name (str): Workspace name
            
        Returns:
            bool: True if workspace exists
            
        Raises:
            APIError: If request fails
        """
        workspaces = self.get_workspaces()
        return any(ws.get('name', '').lower() == name.lower() for ws in workspaces)
    
    def create_workspace(self, name: str) -> Dict:
        """
        Create a new workspace with optimal settings for GPT-5 and query mode.
        
        Args:
            name (str): Workspace name
            
        Returns:
            Dict: Created workspace information
            
        Raises:
            APIError: If creation fails
        """
        payload = {
            'name': name,
            'openAiTemp': 1.0,  # Required for GPT-5 compatibility
            'chatMode': 'query',  # Query mode for document-focused responses
            'openAiHistory': 20,  # Standard conversation history
            'topN': 4,  # Number of relevant documents to consider
            'similarityThreshold': 0.25  # Default similarity threshold
        }
        
        response = self._make_request('POST', '/api/v1/workspace/new', json=payload)
        data = self._handle_response(response)
        return data.get('workspace', data)
    
    def create_folder(self, folder_name: str) -> Dict:
        """
        Create a folder in the document storage.
        
        Args:
            folder_name (str): Name of the folder to create
            
        Returns:
            Dict: Response from folder creation
            
        Raises:
            APIError: If folder creation fails
        """
        payload = {'name': folder_name}
        response = self._make_request('POST', '/api/v1/document/create-folder', json=payload)
        return self._handle_response(response)
    
    def get_documents_in_folder(self, folder_name: str) -> List[Dict]:
        """
        Get documents in a specific folder.
        
        Args:
            folder_name (str): Name of the folder
            
        Returns:
            List[Dict]: List of documents in the folder
            
        Raises:
            APIError: If request fails
        """
        response = self._make_request('GET', f'/api/v1/documents/folder/{folder_name}')
        data = self._handle_response(response)
        return data.get('documents', [])
    
    def upload_document_to_folder(self, file_path: Union[str, Path], folder_name: str) -> Dict:
        """
        Upload a document to a specific folder in AnythingLLM.
        
        Args:
            file_path (Union[str, Path]): Path to the file to upload
            folder_name (str): Name of the folder to upload to
            
        Returns:
            Dict: Upload response with document information
            
        Raises:
            APIError: If upload fails
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise APIError(f"File does not exist: {file_path}")
        
        if not file_path.is_file():
            raise APIError(f"Path is not a file: {file_path}")
        
        try:
            with open(file_path, 'rb') as f:
                files = {'file': (file_path.name, f, self._get_mime_type(file_path))}
                
                response = self._make_request('POST', f'/api/v1/document/upload/{folder_name}', files=files)
                return self._handle_response(response)
                
        except IOError as e:
            raise APIError(f"Cannot read file {file_path}: {e}")
    
    def upload_document(self, file_path: Union[str, Path], workspace_slugs: Optional[List[str]] = None) -> Dict:
        """
        Upload a document to AnythingLLM (legacy method - kept for compatibility).
        
        Args:
            file_path (Union[str, Path]): Path to the file to upload
            workspace_slugs (Optional[List[str]]): List of workspace slugs to add document to
            
        Returns:
            Dict: Upload response with document information
            
        Raises:
            APIError: If upload fails
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise APIError(f"File does not exist: {file_path}")
        
        if not file_path.is_file():
            raise APIError(f"Path is not a file: {file_path}")
        
        try:
            with open(file_path, 'rb') as f:
                files = {'file': (file_path.name, f, self._get_mime_type(file_path))}
                
                data = {}
                if workspace_slugs:
                    data['addToWorkspaces'] = ','.join(workspace_slugs)
                
                response = self._make_request('POST', '/api/v1/document/upload', files=files, data=data)
                return self._handle_response(response)
                
        except IOError as e:
            raise APIError(f"Cannot read file {file_path}: {e}")
    
    def find_document_locations_by_names(self, document_names: List[str]) -> List[str]:
        """
        Find document locations by matching document names.
        Based on forum discussion: we need to get the actual JSON file locations from /v1/documents
        
        Args:
            document_names (List[str]): List of document names to find
            
        Returns:
            List[str]: List of document locations that can be used for embedding
        """
        try:
            # Get all available documents from the system
            all_docs_response = self._make_request('GET', '/api/v1/documents')
            all_docs_data = self._handle_response(all_docs_response)
            all_documents = all_docs_data.get('documents', [])
            
            print(f"🔍 Debug - Found {len(all_documents)} total documents in system")
            
            found_locations = []
            
            for doc_name in document_names:
                print(f"🔍 Searching for document: {doc_name}")
                
                # Look for documents that match the name (case-insensitive)
                for doc in all_documents:
                    doc_title = doc.get('title', '')
                    doc_name_field = doc.get('name', '')
                    location = doc.get('location', '')
                    
                    # More flexible matching
                    name_lower = doc_name.lower()
                    title_lower = doc_title.lower()
                    name_field_lower = doc_name_field.lower()
                    
                    # Try different matching strategies
                    if (name_lower in title_lower or
                        title_lower in name_lower or
                        name_lower in name_field_lower or
                        name_field_lower in name_lower or
                        name_lower.replace('.md', '') in title_lower or
                        name_lower.replace('.md', '') in location.lower()):
                        
                        if location and location not in found_locations:
                            found_locations.append(location)
                            print(f"✅ Found document location: {location}")
                            print(f"   Title: {doc_title}")
                            print(f"   Name: {doc_name_field}")
                            break
                else:
                    print(f"⚠️  Could not find document location for: {doc_name}")
                    # Show some available documents for debugging
                    print("   Available documents:")
                    for doc in all_documents[:5]:  # Show first 5
                        print(f"     - Title: '{doc.get('title', '')}', Name: '{doc.get('name', '')}', Location: '{doc.get('location', '')}'")
                    if len(all_documents) > 5:
                        print(f"     ... and {len(all_documents) - 5} more")
            
            return found_locations
            
        except APIError as e:
            print(f"⚠️  Error finding document locations: {e}")
            return []
    
    def update_workspace_embeddings(self, workspace_slug: str, document_locations: List[str],
                                   action: str = 'add', timeout_override: int = None) -> Dict:
        """
        Update workspace embeddings by adding or removing documents.
        
        Args:
            workspace_slug (str): Workspace slug
            document_locations (List[str]): List of document locations to add/remove
            action (str): Action to perform ('add' or 'remove')
            timeout_override (int): Override timeout for large operations
            
        Returns:
            Dict: Update response
            
        Raises:
            APIError: If update fails
        """
        if action not in ['add', 'remove']:
            raise APIError("Action must be 'add' or 'remove'")
        
        # Use correct API format: "adds" and "deletes" arrays
        if action == 'add':
            payload = {
                "adds": document_locations
            }
        else:
            payload = {
                "deletes": document_locations
            }
        
        # Use longer timeout for embedding operations, especially with many documents
        timeout = timeout_override or max(120, len(document_locations) * 2)  # At least 2 seconds per document
        
        response = self._make_request('POST', f'/api/v1/workspace/{workspace_slug}/update-embeddings',
                                    json=payload, timeout=timeout)
        result = self._handle_response(response)
        
        return result
    
    def add_documents_to_workspace(self, workspace_slug: str, document_locations: List[str]) -> Dict:
        """
        Add documents to workspace.
        
        Args:
            workspace_slug (str): Workspace slug
            document_locations (List[str]): List of document locations to add
            
        Returns:
            Dict: Update response
            
        Raises:
            APIError: If operation fails
        """
        return self.update_workspace_embeddings(workspace_slug, document_locations, 'add')
    
    def remove_documents_from_workspace(self, workspace_slug: str, document_locations: List[str]) -> Dict:
        """
        Remove documents from workspace.
        
        Args:
            workspace_slug (str): Workspace slug
            document_locations (List[str]): List of document locations to remove
            
        Returns:
            Dict: Update response
            
        Raises:
            APIError: If operation fails
        """
        return self.update_workspace_embeddings(workspace_slug, document_locations, 'remove')
    
    def get_accepted_file_types(self) -> List[str]:
        """
        Get list of accepted file types from API.
        
        Returns:
            List[str]: List of accepted file extensions
            
        Raises:
            APIError: If request fails
        """
        response = self._make_request('GET', '/api/v1/document/accepted-file-types')
        data = self._handle_response(response)
        return data.get('types', [])
    
    def _get_mime_type(self, file_path: Path) -> str:
        """
        Get MIME type for file based on extension.
        
        Args:
            file_path (Path): Path to file
            
        Returns:
            str: MIME type
        """
        extension = file_path.suffix.lower()
        mime_types = {
            '.pdf': 'application/pdf',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.doc': 'application/msword',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.xls': 'application/vnd.ms-excel',
            '.md': 'text/markdown',
            '.txt': 'text/plain'
        }
        return mime_types.get(extension, 'application/octet-stream')
    
    def close(self):
        """Close the session."""
        self.session.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def create_client(api_url: str, api_key: str, timeout_seconds: int = 30) -> AnythingLLMClient:
    """
    Create and test AnythingLLM client.
    
    Args:
        api_url (str): API base URL
        api_key (str): API key
        timeout_seconds (int): Request timeout
        
    Returns:
        AnythingLLMClient: Configured client
        
    Raises:
        APIError: If client creation or connection test fails
    """
    client = AnythingLLMClient(api_url, api_key, timeout_seconds)
    client.test_connection()
    return client


if __name__ == "__main__":
    # Test API client
    from config import load_config
    
    try:
        config = load_config()
        client = create_client(config.api_url, config.api_key, config.timeout_seconds)
        
        print("✅ API connection successful!")
        
        # Test getting workspaces
        workspaces = client.get_workspaces()
        print(f"Found {len(workspaces)} workspaces")
        
        client.close()
        
    except Exception as e:
        print(f"❌ API test failed: {e}")