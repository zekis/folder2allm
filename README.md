# AnythingLLM Document Uploader

A Python command-line application that recursively scans a folder for documents (markdown, PDF, Word, Excel), uploads them to AnythingLLM via API, creates a workspace based on the folder name, and adds the documents to the workspace for embedding.

## Features

- 📁 **Recursive folder scanning** for supported document types
- 📤 **Batch document upload** to AnythingLLM
- 🏗️ **Automatic workspace creation** based on folder name
- ⚡ **Conflict resolution** for existing workspaces
- 🔄 **Automatic embedding updates** after document upload
- 🛡️ **Comprehensive error handling** with immediate stop on errors
- 📊 **Progress tracking** and detailed reporting
- ⚙️ **Configurable settings** via JSON configuration

## Supported File Types

- Markdown (`.md`)
- PDF (`.pdf`)
- Microsoft Word (`.docx`, `.doc`)
- Microsoft Excel (`.xlsx`, `.xls`)

## Requirements

- Python 3.6 or higher
- AnythingLLM instance with API access
- Valid API key for your AnythingLLM instance

## Installation

1. **Clone or download** this repository to your local machine

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure the application**:
   ```bash
   cp config.json.example config.json
   ```
   
   Edit `config.json` with your AnythingLLM settings:
   ```json
   {
     "api_url": "https://your-anythingllm-instance.com",
     "api_key": "YOUR_API_KEY_HERE",
     "supported_extensions": [".md", ".pdf", ".docx", ".doc", ".xlsx", ".xls"],
     "max_file_size_mb": 50,
     "timeout_seconds": 30
   }
   ```

## Configuration

### config.json Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `api_url` | Base URL of your AnythingLLM instance | Required |
| `api_key` | API key for authentication | Required |
| `supported_extensions` | List of file extensions to process | `[".md", ".pdf", ".docx", ".doc", ".xlsx", ".xls"]` |
| `max_file_size_mb` | Maximum file size in MB | `50` |
| `timeout_seconds` | Request timeout in seconds | `30` |

### Getting Your API Key

1. Log into your AnythingLLM instance
2. Navigate to Settings → API Keys
3. Generate a new API key
4. Copy the key to your `config.json`

## Usage

### Basic Usage

```bash
python main.py /path/to/your/documents
```

### With Verbose Output

```bash
python main.py /path/to/your/documents --verbose
```

### Examples

```bash
# Upload documents from current directory
python main.py ./documents

# Upload from absolute path with detailed output
python main.py /home/user/project-docs --verbose

# Windows path example
python main.py "C:\Users\Documents\My Project"
```

### Help

```bash
python main.py --help
```

## How It Works

1. **📁 Folder Scanning**: Recursively scans the specified folder for supported document types
2. **🔌 API Connection**: Connects to your AnythingLLM instance and validates the API key
3. **📤 Document Upload**: Uploads each found document to AnythingLLM in organized folders
4. **🏗️ Workspace Management**:
   - Creates a workspace named after the folder
   - If workspace exists, prompts for conflict resolution:
     - Use existing workspace (add documents to it)
     - Create new workspace with timestamp suffix
     - Cancel operation
5. **🔗 Document Assignment**: Adds uploaded documents to the workspace
   - **Small sets** (≤20 documents): Processed in single batch
   - **Large sets** (>20 documents): Processed in batches of 20 to avoid timeouts
6. **🔄 Embedding Update**: Triggers embedding update for the workspace
   - **Note**: Large document sets may take several minutes to process embeddings
7. **📊 Summary Report**: Shows completion summary with statistics

## Workspace Conflict Resolution

When a workspace with the same name already exists, you'll be prompted with options:

```
⚠️  Workspace Conflict
A workspace named 'My Documents' already exists.

What would you like to do?
1. Use existing workspace (add documents to it)
2. Create new workspace with timestamp suffix
3. Cancel operation

Enter your choice (1-3):
```

- **Option 1**: Adds your documents to the existing workspace
- **Option 2**: Creates a new workspace like `My Documents_20240118_143022`
- **Option 3**: Cancels the operation

## Error Handling

The application follows a **fail-fast** approach:
- Stops immediately on the first error
- Provides clear error messages
- Validates configuration before starting
- Tests API connection before processing files

Common error scenarios:
- Missing or invalid configuration
- Network connectivity issues
- Invalid API key or permissions
- Unsupported file types
- File access permissions
- API rate limits or server errors

## File Processing

### File Size Limits
- Default maximum: 50 MB per file
- Configurable via `max_file_size_mb` in config
- Files exceeding limit are skipped with warning

### File Filtering
- Only processes files with supported extensions
- Skips hidden files and directories (starting with `.`)
- Ignores common build/cache directories (`__pycache__`, `node_modules`)
- Skips empty files (0 bytes)

### Progress Tracking
```
📁 Scanning directory: /path/to/documents
✅ Found 15 documents to upload

📤 Uploading 15 documents...
  [1/15] Uploading document1.pdf (2.34 MB)...
    ✅ Uploaded successfully
  [2/15] Uploading document2.docx (1.12 MB)...
    ✅ Uploaded successfully
  ...
```

## Testing Individual Components

Each module can be tested independently:

### Test Configuration
```bash
python config.py
```

### Test File Scanner
```bash
python file_scanner.py /path/to/test/folder
```

### Test API Client
```bash
python api_client.py
```

### Test Workspace Manager
```bash
python workspace_manager.py
```

## Troubleshooting

### Common Issues

**"Configuration file not found"**
- Copy `config.json.example` to `config.json`
- Ensure the file is in the same directory as the scripts

**"Authentication failed"**
- Verify your API key is correct
- Check that the API key has necessary permissions
- Ensure your AnythingLLM instance is accessible

**"No supported files found"**
- Check that your folder contains files with supported extensions
- Verify file permissions allow reading
- Use `--verbose` flag to see detailed scan results

**"Permission denied"**
- Ensure you have read access to the folder and files
- On Windows, try running as administrator if needed
- Check that files are not locked by other applications

### Debug Mode

Use the `--verbose` flag for detailed output:
- Configuration details (API key hidden)
- File scan statistics
- Upload progress with file sizes
- Workspace creation details
- API response information

## Security Notes

- **API Key**: Store your API key securely in `config.json`
- **File Access**: The application only reads files, never modifies them
- **Network**: All communication uses HTTPS (ensure your AnythingLLM uses HTTPS)
- **Cleanup**: API connections are properly closed after use

## Project Structure

```
anythingllm-uploader/
├── main.py                 # Main application entry point
├── config.py              # Configuration management
├── file_scanner.py         # File discovery and scanning
├── api_client.py           # AnythingLLM API client
├── workspace_manager.py    # Workspace conflict resolution
├── requirements.txt        # Python dependencies
├── config.json            # Your API configuration
├── config.json.example    # Configuration template
├── README.md              # This file
├── anythingllm_api_reference.md  # API documentation
└── architecture_plan.md   # System design documentation
```

## Contributing

This is a standalone utility. If you encounter issues:
1. Check the troubleshooting section
2. Verify your configuration
3. Test individual components
4. Use verbose mode for debugging

## License

This project is provided as-is for educational and utility purposes.

## Version History

- **v1.0**: Initial release with core functionality
  - Recursive folder scanning
  - Document upload to AnythingLLM
  - Workspace creation and management
  - Conflict resolution
  - Comprehensive error handling