# AnythingLLM Document Uploader - Architecture Plan

## Overview
A Python command-line application that recursively scans a folder for documents (markdown, PDF, Word, Excel), uploads them to AnythingLLM via API, creates a workspace based on the folder name, and adds the documents to the workspace for embedding.

## System Architecture

### Core Components

#### 1. Configuration Manager (`config.py`)
- Loads API settings from `config.json`
- Validates configuration parameters
- Provides default values and error handling

#### 2. File Discovery Module (`file_scanner.py`)
- Recursively scans directories for supported file types
- Filters files by extension (.md, .pdf, .docx, .doc, .xlsx, .xls)
- Returns list of file paths with metadata

#### 3. AnythingLLM API Client (`api_client.py`)
- Handles all API communication with AnythingLLM
- Manages authentication with API key
- Implements methods for:
  - Checking workspace existence
  - Creating workspaces
  - Uploading documents
  - Adding documents to workspaces
  - Error handling and response parsing

#### 4. Workspace Manager (`workspace_manager.py`)
- Handles workspace conflict resolution
- Prompts user for decisions on existing workspaces
- Manages workspace creation and document assignment

#### 5. Main Application (`main.py`)
- Command-line argument parsing
- Orchestrates the entire workflow
- Progress reporting and error handling
- User interaction for conflict resolution

## Data Flow

```mermaid
graph TD
    A[User runs: python main.py /path/to/folder] --> B[Parse command-line arguments]
    B --> C[Load configuration from config.json]
    C --> D[Scan folder recursively for supported files]
    D --> E[Check if workspace exists with folder name]
    E --> F{Workspace exists?}
    F -->|Yes| G[Prompt user: overwrite or create new?]
    F -->|No| H[Create new workspace]
    G -->|Overwrite| I[Use existing workspace]
    G -->|Create new| J[Create workspace with timestamp suffix]
    H --> K[Upload documents to AnythingLLM]
    I --> K
    J --> K
    K --> L[Add documents to workspace]
    L --> M[Update embeddings]
    M --> N[Success: Report completion]
    
    K -->|Error| O[Stop immediately and show error]
    L -->|Error| O
    M -->|Error| O
```

## File Structure
```
anythingllm-uploader/
├── main.py                 # Entry point and CLI handling
├── config.py              # Configuration management
├── file_scanner.py         # File discovery logic
├── api_client.py           # AnythingLLM API client
├── workspace_manager.py    # Workspace conflict resolution
├── requirements.txt        # Python dependencies
├── config.json            # API configuration (user-created)
├── config.json.example    # Configuration template
├── README.md              # Setup and usage instructions
└── anythingllm_api_reference.md  # API documentation
```

## Configuration Schema (`config.json`)
```json
{
  "api_url": "https://private-chat.tierneymorris.au",
  "api_key": "G88TWGR-3BWMD97-Q7QHVJE-7XN9559",
  "supported_extensions": [".md", ".pdf", ".docx", ".doc", ".xlsx", ".xls"],
  "max_file_size_mb": 50,
  "timeout_seconds": 30
}
```

## Error Handling Strategy
- **Immediate Stop**: Application stops on first error and displays clear error message
- **Error Types**:
  - Configuration errors (missing config.json, invalid API key)
  - Network errors (API unreachable, timeout)
  - File errors (unreadable files, unsupported formats)
  - API errors (authentication failure, workspace creation failure)

## User Interaction Points
1. **Workspace Conflict**: When workspace with same name exists
   - Option 1: Overwrite existing workspace
   - Option 2: Create new workspace with timestamp suffix
   - Option 3: Cancel operation

## Progress Reporting
- File discovery progress
- Upload progress (current file X of Y)
- Workspace creation status
- Embedding update status
- Final summary with statistics

## Dependencies
- `requests`: HTTP client for API calls
- `pathlib`: Modern path handling
- `json`: Configuration file parsing
- `argparse`: Command-line argument parsing
- `os`: File system operations
- `sys`: System operations and exit codes

## Usage Examples
```bash
# Basic usage
python main.py /path/to/documents

# With verbose output
python main.py /path/to/documents --verbose

# Help
python main.py --help
```

## Security Considerations
- API key stored in local config file (not in code)
- Config file should be added to .gitignore
- File size limits to prevent abuse
- Input validation for folder paths

## Future Enhancements (Out of Scope)
- Batch processing multiple folders
- Resume functionality for interrupted uploads
- Dry-run mode to preview actions
- GUI interface
- Configuration via environment variables
- Logging to file