from mcp.server.fastmcp import FastMCP
import os
import json
import fnmatch

# Initialize the MCP Server
mcp = FastMCP("Unreal-Aura-Lite")

# Configuration: Folders to ignore to keep context clean
IGNORE_DIRS = {
    "Intermediate", "Saved", "Binaries", "Build", 
    "DerivedDataCache", ".git", ".vs", ".idea", ".vscode"
}

IGNORE_EXTENSIONS = {
    ".dll", ".pdb", ".obj", ".pch", ".lib", ".exe", ".png", ".jpg", ".uasset", ".umap"
}

@mcp.tool()
def get_project_summary(project_root: str) -> str:
    """
    Scans the Unreal project root to find the .uproject file and modules.
    Use this first to understand the project name and enabled plugins.
    """
    if not os.path.exists(project_root):
        return f"Error: Path '{project_root}' does not exist."

    summary = []
    
    # 1. Find .uproject file
    uproject_file = None
    for file in os.listdir(project_root):
        if file.endswith(".uproject"):
            uproject_file = file
            break
            
    if uproject_file:
        summary.append(f"Project File: {uproject_file}")
        try:
            with open(os.path.join(project_root, uproject_file), 'r') as f:
                data = json.load(f)
                summary.append(f"Engine Version: {data.get('EngineAssociation', 'Unknown')}")
                summary.append("Modules:")
                for module in data.get('Modules', []):
                    summary.append(f"  - {module.get('Name')} ({module.get('Type')})")
                
                plugins = data.get('Plugins', [])
                if plugins:
                    summary.append(f"Plugins (Enabled: {len([p for p in plugins if p.get('Enabled')])}):")
                    for p in plugins:
                        if p.get('Enabled'):
                            summary.append(f"  - {p.get('Name')}")
        except Exception as e:
            summary.append(f"Error reading .uproject: {str(e)}")
    else:
        summary.append("No .uproject file found. Is this a valid Unreal Engine project root?")

    return "\n".join(summary)

@mcp.tool()
def scan_source_files(project_root: str) -> str:
    """
    Lists all C++ source files (.h, .cpp) and C# build files (.cs) in the Source directory.
    Returns a file tree structure.
    """
    source_path = os.path.join(project_root, "Source")
    if not os.path.exists(source_path):
        return "No 'Source' directory found."

    tree = []
    for root, dirs, files in os.walk(source_path):
        # Filter directories in place
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        
        rel_path = os.path.relpath(root, project_root)
        
        cpp_files = [f for f in files if f.endswith(('.h', '.cpp', '.cs'))]
        if cpp_files:
            tree.append(f"\nFolder: {rel_path}")
            for f in cpp_files:
                tree.append(f"  - {f}")

    return "\n".join(tree)

@mcp.tool()
def scan_content_assets(project_root: str, search_term: str = "") -> str:
    """
    Lists asset files (.uasset, .umap) in the Content directory.
    Since these are binary, it only lists names/paths to provide context on what exists.
    Optional: Provide 'search_term' to filter results (case-insensitive).
    """
    content_path = os.path.join(project_root, "Content")
    if not os.path.exists(content_path):
        return "No 'Content' directory found."

    results = []
    limit = 100 # Safety limit to prevent overwhelming context
    count = 0
    
    for root, dirs, files in os.walk(content_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        
        for file in files:
            if file.endswith(('.uasset', '.umap')):
                if search_term and search_term.lower() not in file.lower():
                    continue
                
                rel_path = os.path.join(os.path.relpath(root, project_root), file)
                results.append(rel_path)
                count += 1
                if count >= limit:
                    results.append("... (Truncated: Too many assets found)")
                    return "\n".join(results)
                    
    if not results:
        return f"No assets found matching '{search_term}'."
        
    return "\n".join(results)

@mcp.tool()
def read_source_file(file_path: str) -> str:
    """
    Reads the content of a specific text file (C++, C#, Configs).
    Use this to inspect specific logic or class definitions.
    """
    # Security: basic check to ensure we are reading text
    _, ext = os.path.splitext(file_path)
    if ext.lower() in IGNORE_EXTENSIONS:
        return f"Error: Cannot read binary file type '{ext}'."
        
    try:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
            return f"--- Start of {os.path.basename(file_path)} ---\n{content}\n--- End of File ---"
    except Exception as e:
        return f"Error reading file: {str(e)}"

if __name__ == "__main__":
    # Run the server via stdio
    mcp.run(transport='stdio')
