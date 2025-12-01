"""
Simple multipart form data parser for Lambda
"""
import re
from typing import Dict, Tuple, Optional

def parse_multipart(body: bytes, content_type: str) -> Tuple[Optional[bytes], Dict[str, str]]:
    """
    Parse multipart/form-data from Lambda event
    
    Returns:
        Tuple of (video_bytes, form_fields)
    """
    # Extract boundary from content-type
    boundary_match = re.search(r'boundary=([^;]+)', content_type)
    if not boundary_match:
        return None, {}
    
    boundary = boundary_match.group(1).strip('"')
    boundary_bytes = f'--{boundary}'.encode()
    
    # Split by boundary
    parts = body.split(boundary_bytes)
    
    video_data = None
    form_fields = {}
    
    for part in parts:
        if not part or part == b'--\r\n' or part == b'--':
            continue
        
        # Split headers and content
        try:
            header_end = part.find(b'\r\n\r\n')
            if header_end == -1:
                continue
            
            headers = part[:header_end].decode('utf-8', errors='ignore')
            content = part[header_end + 4:]
            
            # Remove trailing \r\n
            if content.endswith(b'\r\n'):
                content = content[:-2]
            
            # Check if this is a file or form field
            if 'filename=' in headers:
                # This is the video file
                video_data = content
            else:
                # This is a form field
                name_match = re.search(r'name="([^"]+)"', headers)
                if name_match:
                    field_name = name_match.group(1)
                    field_value = content.decode('utf-8', errors='ignore').strip()
                    form_fields[field_name] = field_value
        except Exception as e:
            print(f"Error parsing part: {e}")
            continue
    
    return video_data, form_fields

