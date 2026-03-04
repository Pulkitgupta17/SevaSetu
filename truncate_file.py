#!/usr/bin/env python3
file_path = r"D:\coding\SevaSetu\mcp-servers\sarthi-registry-server\src\opensearch_service.py"

# Read all lines
with open(file_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

original_count = len(lines)

# Keep only first 264 lines
lines_to_keep = lines[:264]

# Write back
with open(file_path, 'w', encoding='utf-8') as f:
    f.writelines(lines_to_keep)

print(f"File truncated successfully!")
print(f"Total lines now: {len(lines_to_keep)}")
print(f"Removed {original_count - len(lines_to_keep)} lines (from line 265 onwards)")
