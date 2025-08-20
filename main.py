#!/usr/bin/env python3
"""
AnythingLLM Document Uploader
Main application for uploading documents to AnythingLLM and creating workspaces.
"""

import sys
import argparse
from pathlib import Path
from typing import List

# Import our modules
from config import load_config, ConfigError
from file_scanner import scan_for_documents, FileScanError, FileInfo
from api_client import create_client, APIError
from workspace_manager import create_workspace_manager, WorkspaceError


class DocumentUploaderError(Exception):
    """Main application error."""
    pass


class DocumentUploader:
    """Main application class for document uploading."""
    
    def __init__(self, verbose: bool = False):
        """
        Initialize document uploader.
        
        Args:
            verbose (bool): Enable verbose output
        """
        self.verbose = verbose
        self.config = None
        self.client = None
        self.workspace_manager = None
    
    def load_configuration(self):
        """Load and validate configuration."""
        try:
            print("🔧 Loading configuration...")
            self.config = load_config()
            if self.verbose:
                print(f"Configuration loaded from config.json")
                print(f"API URL: {self.config.api_url}")
                print(f"Supported extensions: {', '.join(self.config.supported_extensions)}")
                print(f"Max file size: {self.config.max_file_size_mb} MB")
        except ConfigError as e:
            raise DocumentUploaderError(f"Configuration error: {e}")
    
    def initialize_api_client(self):
        """Initialize and test API client."""
        try:
            print("🔌 Connecting to AnythingLLM API...")
            self.client = create_client(
                self.config.api_url,
                self.config.api_key,
                self.config.timeout_seconds
            )
            print("✅ API connection successful!")
            
            # Initialize workspace manager
            self.workspace_manager = create_workspace_manager(self.client)
            
        except APIError as e:
            raise DocumentUploaderError(f"API connection failed: {e}")
    
    def scan_directory(self, directory_path: str) -> List[FileInfo]:
        """
        Scan directory for supported documents.
        
        Args:
            directory_path (str): Path to directory to scan
            
        Returns:
            List[FileInfo]: List of found files
        """
        try:
            print(f"📁 Scanning directory: {directory_path}")
            files = scan_for_documents(
                directory_path,
                self.config.supported_extensions,
                self.config.max_file_size_bytes,
                verbose=self.verbose
            )
            
            if not files:
                raise DocumentUploaderError(
                    f"No supported documents found in {directory_path}. "
                    f"Supported types: {', '.join(self.config.supported_extensions)}"
                )
            
            print(f"✅ Found {len(files)} documents to upload")
            return files
            
        except FileScanError as e:
            raise DocumentUploaderError(f"Directory scan failed: {e}")
    
    def upload_documents_to_folder(self, files: List[FileInfo], folder_name: str) -> List[str]:
        """
        Upload documents to AnythingLLM using folder-based organization.
        
        Args:
            files (List[FileInfo]): List of files to upload
            folder_name (str): Name of the folder to organize documents in
            
        Returns:
            List[str]: List of document locations from successful uploads
        """
        document_locations = []
        total_files = len(files)
        
        # Create folder first
        try:
            print(f"📁 Creating document folder: {folder_name}")
            self.client.create_folder(folder_name)
            print(f"✅ Folder '{folder_name}' created successfully")
        except APIError as e:
            if "already exists" in str(e).lower():
                print(f"📁 Folder '{folder_name}' already exists")
            else:
                print(f"⚠️  Warning: Could not create folder: {e}")
        
        # Check existing documents in folder to avoid duplicates
        existing_docs = []
        existing_identifiers = set()
        
        try:
            existing_docs = self.client.get_documents_in_folder(folder_name)
            print(f"📋 Found {len(existing_docs)} existing documents in folder")
            
            # Create comprehensive set of existing document identifiers
            for doc in existing_docs:
                # Add various possible identifiers to catch duplicates
                name = doc.get('name', '').lower()
                title = doc.get('title', '').lower()
                location = doc.get('location', '').lower()
                
                if name:
                    existing_identifiers.add(name)
                    # Also add name without extension
                    name_no_ext = name.rsplit('.', 1)[0] if '.' in name else name
                    existing_identifiers.add(name_no_ext)
                if title:
                    existing_identifiers.add(title)
                    # Also add title without extension
                    title_no_ext = title.rsplit('.', 1)[0] if '.' in title else title
                    existing_identifiers.add(title_no_ext)
                
                # Extract filename from location path
                if location and '/' in location:
                    location_filename = location.split('/')[-1]
                    # Remove UUID suffix to get original name
                    if '-' in location_filename and location_filename.endswith('.json'):
                        # Extract original filename before UUID
                        parts = location_filename.replace('.json', '').split('-')
                        if len(parts) > 4:  # Has UUID format
                            original_name = '-'.join(parts[:-5]) if len(parts) > 5 else parts[0]
                            existing_identifiers.add(original_name.lower())
            
            if self.verbose and existing_identifiers:
                print(f"🔍 Debug - Existing document identifiers: {list(existing_identifiers)[:10]}...")
                    
        except APIError:
            print(f"📋 No existing documents found in folder")
        
        # Add existing document locations to the list first, reconstructing when missing
        existing_locations = []
        fallback_locations_added = 0
        for doc in existing_docs:
            location = doc.get('location')
            if location:
                existing_locations.append(location)
            else:
                # If API omitted 'location', derive from name field which is accurate for this instance
                name_field = doc.get('name')
                if name_field:
                    derived_location = f"{folder_name}/{name_field}"
                    existing_locations.append(derived_location)
                    fallback_locations_added += 1
                elif self.verbose:
                    # Debug: show what fields are available
                    print(f"🔍 Debug - Document without location and name: {list(doc.keys())}")

        # Deduplicate while preserving order
        seen = set()
        for loc in existing_locations:
            if loc and loc not in seen:
                document_locations.append(loc)
                seen.add(loc)
        existing_included_count = len(seen)

        if self.verbose:
            print(f"🔍 Debug - Added {existing_included_count} existing document locations "
                  f"(reconstructed {fallback_locations_added})")
            if existing_docs and not document_locations:
                print(f"🔍 Debug - Sample existing doc structure: {existing_docs[0]}")
        
        print(f"\n📤 Uploading {total_files} documents to folder '{folder_name}'...")
        
        for i, file_info in enumerate(files, 1):
            try:
                # Check if file already exists (case-insensitive)
                file_name_lower = file_info.name.lower()
                file_name_no_ext = file_name_lower.rsplit('.', 1)[0] if '.' in file_name_lower else file_name_lower
                
                # Check multiple possible matches
                is_duplicate = (
                    file_name_lower in existing_identifiers or
                    file_name_no_ext in existing_identifiers or
                    any(identifier in file_name_lower for identifier in existing_identifiers if len(identifier) > 5)
                )
                
                if is_duplicate:
                    print(f"  [{i}/{total_files}] Skipping {file_info.name} (already exists)...")
                    continue
                
                print(f"  [{i}/{total_files}] Uploading {file_info.name} ({file_info.size_mb:.2f} MB)...")
                
                response = self.client.upload_document_to_folder(file_info.path, folder_name)
                
                # Extract document locations from upload response
                documents = response.get('documents', [])
                if documents:
                    for doc in documents:
                        location = doc.get('location')
                        if location:
                            document_locations.append(location)
                            print(f"    ✅ Uploaded successfully - Location: {location}")
                
            except APIError as e:
                # Stop immediately on first error as requested
                raise DocumentUploaderError(f"Upload failed for {file_info.name}: {e}")
            except Exception as e:
                raise DocumentUploaderError(f"Unexpected error uploading {file_info.name}: {e}")
        
        # Count new uploads vs existing documents (based on included locations)
        total_existing = existing_included_count if 'existing_included_count' in locals() else 0
        new_uploads = max(0, len(document_locations) - total_existing)
        
        if self.verbose:
            print(f"🔍 Debug - Total document locations: {len(document_locations)}")
            print(f"🔍 Debug - Existing docs included: {total_existing}, New uploads: {new_uploads}")
        
        if not document_locations:
            raise DocumentUploaderError("No document locations found - no documents to process")
        
        if new_uploads > 0:
            print(f"✅ Successfully uploaded {new_uploads} new documents")
        if total_existing > 0:
            print(f"📋 Included {total_existing} existing documents")
        
        print(f"✅ Successfully processed {len(document_locations)} total documents")
        return document_locations
    
    def create_or_resolve_workspace(self, folder_name: str):
        """
        Create or resolve workspace for the folder.
        
        Args:
            folder_name (str): Name of the folder
            
        Returns:
            Tuple[Dict, bool]: (workspace_info, is_new)
        """
        try:
            print(f"\n🏗️  Resolving workspace for folder: {folder_name}")
            workspace, is_new = self.workspace_manager.resolve_workspace(folder_name)
            
            if self.verbose:
                self.workspace_manager.print_workspace_info(workspace, is_new)
            
            return workspace, is_new
            
        except WorkspaceError as e:
            raise DocumentUploaderError(f"Workspace resolution failed: {e}")
    
    def add_documents_to_workspace(self, workspace, document_locations: List[str]):
        """
        Add documents to workspace and update embeddings.
        
        Args:
            workspace: Workspace information
            document_locations (List[str]): List of document locations to add
        """
        try:
            print(f"\n🔗 Adding documents to workspace...")
            self.workspace_manager.add_documents_to_workspace(workspace, document_locations)
            print("✅ Documents successfully added to workspace!")
            
        except WorkspaceError as e:
            raise DocumentUploaderError(f"Failed to add documents to workspace: {e}")
    
    def print_summary(self, folder_path: str, workspace, files: List[FileInfo],
                     document_locations: List[str]):
        """
        Print operation summary.
        
        Args:
            folder_path (str): Path that was processed
            workspace: Workspace information
            files (List[FileInfo]): Files that were processed
            document_locations (List[str]): Document locations that were processed
        """
        workspace_name = workspace.get('name', 'Unknown')
        total_size_mb = sum(f.size_mb for f in files)
        
        print(f"\n🎉 Operation completed successfully!")
        print("=" * 50)
        print(f"📁 Source folder: {folder_path}")
        print(f"🏗️  Workspace: {workspace_name}")
        print(f"📄 Files processed: {len(files)}")
        print(f"📤 Documents uploaded: {len(document_locations)}")
        print(f"💾 Total size: {total_size_mb:.2f} MB")
        
        if self.verbose:
            print(f"\nUploaded files:")
            for file_info in files:
                print(f"  • {file_info.name} ({file_info.size_mb:.2f} MB)")
    
    def run(self, directory_path: str):
        """
        Run the complete document upload process.
        
        Args:
            directory_path (str): Path to directory to process
        """
        try:
            # Step 1: Load configuration
            self.load_configuration()
            
            # Step 2: Initialize API client
            self.initialize_api_client()
            
            # Step 3: Scan directory for documents
            files = self.scan_directory(directory_path)
            
            # Step 4: Upload documents to folder
            folder_name = Path(directory_path).name
            document_locations = self.upload_documents_to_folder(files, folder_name)
            
            # Step 5: Create or resolve workspace
            workspace, is_new = self.create_or_resolve_workspace(folder_name)
            
            # Step 6: Add documents to workspace
            self.add_documents_to_workspace(workspace, document_locations)
            
            # Step 7: Print summary
            self.print_summary(directory_path, workspace, files, document_locations)
            
        except DocumentUploaderError as e:
            print(f"\n❌ Error: {e}")
            sys.exit(1)
        except KeyboardInterrupt:
            print(f"\n\n⚠️  Operation cancelled by user")
            sys.exit(1)
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")
            if self.verbose:
                import traceback
                traceback.print_exc()
            sys.exit(1)
        finally:
            # Clean up
            if self.client:
                self.client.close()


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Upload documents from a folder to AnythingLLM and create a workspace",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py /path/to/documents
  python main.py ./my-documents --verbose
  python main.py "C:\\Users\\Documents\\Project Files"

Supported file types: .md, .pdf, .docx, .doc, .xlsx, .xls

The application will:
1. Scan the folder recursively for supported documents
2. Upload all found documents to AnythingLLM
3. Create a workspace named after the folder
4. Add the documents to the workspace for embedding
        """
    )
    
    parser.add_argument(
        'directory',
        help='Path to the directory containing documents to upload'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose output with detailed information'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='AnythingLLM Document Uploader 1.0'
    )
    
    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_arguments()
    
    # Validate directory path
    directory_path = Path(args.directory)
    if not directory_path.exists():
        print(f"❌ Error: Directory does not exist: {args.directory}")
        sys.exit(1)
    
    if not directory_path.is_dir():
        print(f"❌ Error: Path is not a directory: {args.directory}")
        sys.exit(1)
    
    # Create and run uploader
    uploader = DocumentUploader(verbose=args.verbose)
    uploader.run(str(directory_path.resolve()))


if __name__ == "__main__":
    main()