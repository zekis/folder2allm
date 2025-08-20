"""
File discovery module for AnythingLLM Document Uploader.
Recursively scans directories for supported document types.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional


class FileScanError(Exception):
    """Custom exception for file scanning errors."""
    pass


class FileInfo:
    """Container for file information."""
    
    def __init__(self, path: Path, size_bytes: int):
        """
        Initialize file information.
        
        Args:
            path (Path): Path to the file
            size_bytes (int): File size in bytes
        """
        self.path = path
        self.size_bytes = size_bytes
        self.size_mb = size_bytes / (1024 * 1024)
        self.name = path.name
        self.extension = path.suffix.lower()
        self.relative_path = None  # Will be set by scanner
    
    def __str__(self):
        return f"{self.name} ({self.size_mb:.2f} MB)"
    
    def __repr__(self):
        return f"FileInfo(path='{self.path}', size_mb={self.size_mb:.2f})"


class FileScanner:
    """Scans directories for supported document files."""
    
    def __init__(self, supported_extensions: List[str], max_file_size_bytes: int):
        """
        Initialize file scanner.
        
        Args:
            supported_extensions (List[str]): List of supported file extensions (e.g., ['.pdf', '.docx'])
            max_file_size_bytes (int): Maximum file size in bytes
        """
        self.supported_extensions = [ext.lower() for ext in supported_extensions]
        self.max_file_size_bytes = max_file_size_bytes
        self.max_file_size_mb = max_file_size_bytes / (1024 * 1024)
    
    def scan_directory(self, directory_path: str) -> List[FileInfo]:
        """
        Recursively scan directory for supported files.
        
        Args:
            directory_path (str): Path to the directory to scan
            
        Returns:
            List[FileInfo]: List of found files with their information
            
        Raises:
            FileScanError: If directory doesn't exist or can't be accessed
        """
        directory = Path(directory_path)
        
        if not directory.exists():
            raise FileScanError(f"Directory does not exist: {directory_path}")
        
        if not directory.is_dir():
            raise FileScanError(f"Path is not a directory: {directory_path}")
        
        try:
            files = []
            self._scan_recursive(directory, directory, files)
            return files
        except PermissionError as e:
            raise FileScanError(f"Permission denied accessing directory: {e}")
        except Exception as e:
            raise FileScanError(f"Error scanning directory: {e}")
    
    def _scan_recursive(self, current_path: Path, base_path: Path, files: List[FileInfo]):
        """
        Recursively scan directory and subdirectories.
        
        Args:
            current_path (Path): Current directory being scanned
            base_path (Path): Base directory for relative path calculation
            files (List[FileInfo]): List to append found files to
        """
        try:
            for item in current_path.iterdir():
                if item.is_file():
                    self._process_file(item, base_path, files)
                elif item.is_dir():
                    # Skip hidden directories and common ignore patterns
                    if not item.name.startswith('.') and item.name not in ['__pycache__', 'node_modules']:
                        self._scan_recursive(item, base_path, files)
        except PermissionError:
            # Skip directories we can't access
            print(f"Warning: Permission denied accessing {current_path}")
        except Exception as e:
            print(f"Warning: Error scanning {current_path}: {e}")
    
    def _process_file(self, file_path: Path, base_path: Path, files: List[FileInfo]):
        """
        Process a single file and add to list if it meets criteria.
        
        Args:
            file_path (Path): Path to the file
            base_path (Path): Base directory for relative path calculation
            files (List[FileInfo]): List to append file to if valid
        """
        try:
            # Check if file extension is supported
            if file_path.suffix.lower() not in self.supported_extensions:
                return
            
            # Get file size
            file_size = file_path.stat().st_size
            
            # Check file size limit
            if file_size > self.max_file_size_bytes:
                print(f"Warning: Skipping large file {file_path.name} "
                      f"({file_size / (1024 * 1024):.2f} MB > {self.max_file_size_mb:.2f} MB)")
                return
            
            # Skip empty files
            if file_size == 0:
                print(f"Warning: Skipping empty file {file_path.name}")
                return
            
            # Create file info
            file_info = FileInfo(file_path, file_size)
            file_info.relative_path = file_path.relative_to(base_path)
            files.append(file_info)
            
        except (OSError, PermissionError) as e:
            print(f"Warning: Cannot access file {file_path}: {e}")
        except Exception as e:
            print(f"Warning: Error processing file {file_path}: {e}")
    
    def get_scan_summary(self, files: List[FileInfo]) -> Dict[str, any]:
        """
        Generate summary statistics for scanned files.
        
        Args:
            files (List[FileInfo]): List of scanned files
            
        Returns:
            Dict[str, any]: Summary statistics
        """
        if not files:
            return {
                'total_files': 0,
                'total_size_mb': 0.0,
                'by_extension': {},
                'largest_file': None,
                'smallest_file': None
            }
        
        # Calculate statistics
        total_size_mb = sum(f.size_mb for f in files)
        by_extension = {}
        
        for file_info in files:
            ext = file_info.extension
            if ext not in by_extension:
                by_extension[ext] = {'count': 0, 'size_mb': 0.0}
            by_extension[ext]['count'] += 1
            by_extension[ext]['size_mb'] += file_info.size_mb
        
        # Find largest and smallest files
        largest_file = max(files, key=lambda f: f.size_bytes)
        smallest_file = min(files, key=lambda f: f.size_bytes)
        
        return {
            'total_files': len(files),
            'total_size_mb': total_size_mb,
            'by_extension': by_extension,
            'largest_file': largest_file,
            'smallest_file': smallest_file
        }
    
    def print_scan_summary(self, files: List[FileInfo], directory_path: str):
        """
        Print a formatted summary of the scan results.
        
        Args:
            files (List[FileInfo]): List of scanned files
            directory_path (str): Path that was scanned
        """
        summary = self.get_scan_summary(files)
        
        print(f"\n📁 Scan Results for: {directory_path}")
        print("=" * 50)
        
        if summary['total_files'] == 0:
            print("No supported files found.")
            return
        
        print(f"Total files found: {summary['total_files']}")
        print(f"Total size: {summary['total_size_mb']:.2f} MB")
        
        print("\nFiles by type:")
        for ext, stats in summary['by_extension'].items():
            print(f"  {ext}: {stats['count']} files ({stats['size_mb']:.2f} MB)")
        
        print(f"\nLargest file: {summary['largest_file']}")
        print(f"Smallest file: {summary['smallest_file']}")
        print()


def scan_for_documents(directory_path: str, supported_extensions: List[str], 
                      max_file_size_bytes: int, verbose: bool = False) -> List[FileInfo]:
    """
    Convenience function to scan directory for documents.
    
    Args:
        directory_path (str): Path to scan
        supported_extensions (List[str]): Supported file extensions
        max_file_size_bytes (int): Maximum file size in bytes
        verbose (bool): Whether to print detailed summary
        
    Returns:
        List[FileInfo]: List of found files
        
    Raises:
        FileScanError: If scanning fails
    """
    scanner = FileScanner(supported_extensions, max_file_size_bytes)
    files = scanner.scan_directory(directory_path)
    
    if verbose:
        scanner.print_scan_summary(files, directory_path)
    
    return files


if __name__ == "__main__":
    # Test file scanning
    import sys
    
    if len(sys.argv) != 2:
        print("Usage: python file_scanner.py <directory_path>")
        sys.exit(1)
    
    directory = sys.argv[1]
    extensions = ['.md', '.pdf', '.docx', '.doc', '.xlsx', '.xls']
    max_size = 50 * 1024 * 1024  # 50 MB
    
    try:
        files = scan_for_documents(directory, extensions, max_size, verbose=True)
        print(f"Found {len(files)} files ready for upload.")
    except FileScanError as e:
        print(f"Scan error: {e}")
        sys.exit(1)