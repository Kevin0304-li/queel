import os

# Use basic API with networking features (avoids database auth issues)
print("Using basic API with full networking functionality...")
from queel import create_app
app = create_app()


