"""Keep every test offline unless it explicitly replaces the HTTP transport."""
import os
os.environ["OPENAI_API_KEY"] = ""
