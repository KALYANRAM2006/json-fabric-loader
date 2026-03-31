"""
JSON-to-Fabric Pipeline Builder - Backend Entry Point
"""

import os
import sys

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from app import create_app

app = create_app()

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5002))
    print(f"\n>> JSON-to-Fabric Pipeline Builder Backend")
    print(f"   Server: http://0.0.0.0:{port}")
    print(f"   Press CTRL+C to quit\n")
    app.run(host='0.0.0.0', port=port, debug=False)
