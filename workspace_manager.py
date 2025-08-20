"""
Workspace management module for AnythingLLM Document Uploader.
Handles workspace conflict resolution and creation.
"""

import re
from datetime import datetime
from typing import Dict, Optional, Tuple
from api_client import AnythingLLMClient, APIError


class WorkspaceError(Exception):
    """Custom exception for workspace management errors."""
    pass


class WorkspaceManager:
    """Manages workspace operations and conflict resolution."""
    
    def __init__(self, client: AnythingLLMClient):
        """
        Initialize workspace manager.
        
        Args:
            client (AnythingLLMClient): API client instance
        """
        self.client = client
    
    def sanitize_workspace_name(self, name: str) -> str:
        """
        Sanitize workspace name to be valid for AnythingLLM.
        
        Args:
            name (str): Original workspace name
            
        Returns:
            str: Sanitized workspace name
        """
        # Remove or replace invalid characters
        # Keep alphanumeric, spaces, hyphens, and underscores
        sanitized = re.sub(r'[^\w\s\-]', '', name)
        
        # Replace multiple spaces with single space
        sanitized = re.sub(r'\s+', ' ', sanitized)
        
        # Trim whitespace
        sanitized = sanitized.strip()
        
        # Ensure name is not empty
        if not sanitized:
            sanitized = "Untitled Workspace"
        
        # Limit length (AnythingLLM may have limits)
        if len(sanitized) > 50:
            sanitized = sanitized[:47] + "..."
        
        return sanitized
    
    def generate_unique_name(self, base_name: str) -> str:
        """
        Generate a unique workspace name by adding timestamp.
        
        Args:
            base_name (str): Base workspace name
            
        Returns:
            str: Unique workspace name with timestamp
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{base_name}_{timestamp}"
    
    def prompt_workspace_conflict(self, workspace_name: str) -> str:
        """
        Prompt user for workspace conflict resolution.
        
        Args:
            workspace_name (str): Name of the conflicting workspace
            
        Returns:
            str: User's choice ('overwrite', 'create_new', or 'cancel')
        """
        print(f"\n⚠️  Workspace Conflict")
        print(f"A workspace named '{workspace_name}' already exists.")
        print("\nWhat would you like to do?")
        print("1. Use existing workspace (add documents to it)")
        print("2. Create new workspace with timestamp suffix")
        print("3. Cancel operation")
        
        while True:
            try:
                choice = input("\nEnter your choice (1-3): ").strip()
                
                if choice == '1':
                    return 'overwrite'
                elif choice == '2':
                    return 'create_new'
                elif choice == '3':
                    return 'cancel'
                else:
                    print("Invalid choice. Please enter 1, 2, or 3.")
                    
            except KeyboardInterrupt:
                print("\n\nOperation cancelled by user.")
                return 'cancel'
            except EOFError:
                print("\n\nOperation cancelled.")
                return 'cancel'
    
    def resolve_workspace(self, folder_name: str) -> Tuple[Dict, bool]:
        """
        Resolve workspace for the given folder name.
        Handles conflicts by prompting user for resolution.
        
        Args:
            folder_name (str): Name of the folder (will be used as workspace name)
            
        Returns:
            Tuple[Dict, bool]: (workspace_info, is_new_workspace)
            
        Raises:
            WorkspaceError: If workspace resolution fails
            APIError: If API operations fail
        """
        # Sanitize the workspace name
        workspace_name = self.sanitize_workspace_name(folder_name)
        
        print(f"🔍 Checking for existing workspace: '{workspace_name}'")
        
        try:
            # Check if workspace exists
            if not self.client.workspace_exists(workspace_name):
                # Workspace doesn't exist, create new one
                print(f"✅ Workspace '{workspace_name}' doesn't exist. Creating new workspace...")
                workspace = self.client.create_workspace(workspace_name)
                print(f"✅ Created new workspace: '{workspace_name}' with GPT-5 settings (temp=1.0, query mode)")
                return workspace, True
            
            # Workspace exists, prompt user for resolution
            choice = self.prompt_workspace_conflict(workspace_name)
            
            if choice == 'cancel':
                raise WorkspaceError("Operation cancelled by user")
            
            elif choice == 'overwrite':
                # Use existing workspace
                print(f"📁 Using existing workspace: '{workspace_name}'")
                workspaces = self.client.get_workspaces()
                workspace = next((ws for ws in workspaces 
                                if ws.get('name', '').lower() == workspace_name.lower()), None)
                
                if not workspace:
                    raise WorkspaceError(f"Could not find workspace '{workspace_name}' after confirmation")
                
                return workspace, False
            
            elif choice == 'create_new':
                # Create new workspace with unique name
                unique_name = self.generate_unique_name(workspace_name)
                print(f"✅ Creating new workspace: '{unique_name}'")
                workspace = self.client.create_workspace(unique_name)
                print(f"✅ Created new workspace: '{unique_name}' with GPT-5 settings (temp=1.0, query mode)")
                return workspace, True
            
            else:
                raise WorkspaceError(f"Invalid choice: {choice}")
                
        except APIError as e:
            raise WorkspaceError(f"API error during workspace resolution: {e}")
        except Exception as e:
            raise WorkspaceError(f"Unexpected error during workspace resolution: {e}")
    
    def get_workspace_slug(self, workspace: Dict) -> str:
        """
        Extract workspace slug from workspace information.
        
        Args:
            workspace (Dict): Workspace information from API
            
        Returns:
            str: Workspace slug
            
        Raises:
            WorkspaceError: If slug cannot be determined
        """
        # Try different possible fields for slug
        slug = workspace.get('slug') or workspace.get('id') or workspace.get('name')
        
        if not slug:
            raise WorkspaceError("Cannot determine workspace slug from API response")
        
        return str(slug)
    
    def add_documents_to_workspace(self, workspace: Dict, document_locations: list) -> Dict:
        """
        Add documents to workspace and update embeddings.
        
        Args:
            workspace (Dict): Workspace information
            document_locations (list): List of document locations to add
            
        Returns:
            Dict: API response from embedding update
            
        Raises:
            WorkspaceError: If operation fails
        """
        if not document_locations:
            raise WorkspaceError("No documents to add to workspace")
        
        try:
            workspace_slug = self.get_workspace_slug(workspace)
            workspace_name = workspace.get('name', workspace_slug)
            
            total_docs = len(document_locations)
            print(f"📄 Adding {total_docs} documents to workspace '{workspace_name}'...")
            
            # For large document sets, process in batches to avoid timeouts
            batch_size = 20  # Process 20 documents at a time
            
            if total_docs <= batch_size:
                # Small set - process all at once
                print("🔄 Processing all documents in single batch...")
                response = self.client.add_documents_to_workspace(workspace_slug, document_locations)
            else:
                # Large set - process in batches
                print(f"🔄 Processing {total_docs} documents in batches of {batch_size}...")
                
                for i in range(0, total_docs, batch_size):
                    batch = document_locations[i:i + batch_size]
                    batch_num = (i // batch_size) + 1
                    total_batches = (total_docs + batch_size - 1) // batch_size
                    
                    print(f"   Batch {batch_num}/{total_batches}: Adding {len(batch)} documents...")
                    
                    try:
                        response = self.client.add_documents_to_workspace(workspace_slug, batch)
                        print(f"   ✅ Batch {batch_num}/{total_batches} completed")
                    except Exception as e:
                        if "timeout" in str(e).lower():
                            print(f"   ⚠️  Batch {batch_num} timed out - this is normal for large document sets")
                            print(f"   🔄 Embeddings are processing in the background...")
                        else:
                            raise
            
            print(f"✅ Successfully added documents to workspace '{workspace_name}'")
            print("🔄 Embeddings are being updated (this may take several minutes for large document sets)...")
            
            return response
            
        except APIError as e:
            raise WorkspaceError(f"Failed to add documents to workspace: {e}")
        except Exception as e:
            raise WorkspaceError(f"Unexpected error adding documents to workspace: {e}")
    
    def print_workspace_info(self, workspace: Dict, is_new: bool):
        """
        Print formatted workspace information.
        
        Args:
            workspace (Dict): Workspace information
            is_new (bool): Whether this is a newly created workspace
        """
        name = workspace.get('name', 'Unknown')
        slug = workspace.get('slug', workspace.get('id', 'Unknown'))
        
        status = "🆕 NEW" if is_new else "📁 EXISTING"
        
        print(f"\n{status} Workspace Information:")
        print(f"  Name: {name}")
        print(f"  Slug: {slug}")
        
        # Print additional info if available
        if 'createdAt' in workspace:
            print(f"  Created: {workspace['createdAt']}")
        
        if 'documents' in workspace:
            doc_count = len(workspace['documents'])
            print(f"  Documents: {doc_count}")


def create_workspace_manager(client: AnythingLLMClient) -> WorkspaceManager:
    """
    Create workspace manager instance.
    
    Args:
        client (AnythingLLMClient): API client
        
    Returns:
        WorkspaceManager: Configured workspace manager
    """
    return WorkspaceManager(client)


if __name__ == "__main__":
    # Test workspace manager
    from config import load_config
    from api_client import create_client
    
    try:
        config = load_config()
        client = create_client(config.api_url, config.api_key, config.timeout_seconds)
        manager = WorkspaceManager(client)
        
        # Test workspace name sanitization
        test_names = [
            "My Documents",
            "Project@2024!",
            "   spaces   everywhere   ",
            "special-chars_test",
            ""
        ]
        
        print("Testing workspace name sanitization:")
        for name in test_names:
            sanitized = manager.sanitize_workspace_name(name)
            print(f"  '{name}' -> '{sanitized}'")
        
        client.close()
        
    except Exception as e:
        print(f"❌ Workspace manager test failed: {e}")