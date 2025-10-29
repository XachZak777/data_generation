import os
from langfuse import Langfuse
from langfuse.decorators import langfuse_context, observe
import config


class LangfuseManager:
    """Manage Langfuse observability integration."""
    
    def __init__(self):
        self.client = None
        self.enabled = False
        self._initialize()
    
    def _initialize(self):
        """Initialize Langfuse client if credentials are configured."""
        if config.LANGFUSE_PUBLIC_KEY and config.LANGFUSE_SECRET_KEY:
            try:
                self.client = Langfuse(
                    public_key=config.LANGFUSE_PUBLIC_KEY,
                    secret_key=config.LANGFUSE_SECRET_KEY,
                    host=config.LANGFUSE_HOST,
                    silent=True  # Suppress warnings
                )
                self.enabled = True
            except Exception as e:
                print(f"Failed to initialize Langfuse: {e}")
                self.enabled = False
        else:
            # Silent - no Langfuse configured
            self.enabled = False
    
    @observe()
    def track_generation(self, table_name: str, rows_generated: int, **kwargs):
        """Track a data generation event."""
        if self.client:
            try:
                self.client.trace(
                    name=f"generate_data_{table_name}",
                    input={"table_name": table_name, "rows": rows_generated},
                    output={"status": "completed", **kwargs}
                )
            except Exception as e:
                print(f"Error tracking generation: {e}")
    
    @observe()
    def track_modification(self, table_name: str, modification_prompt: str, **kwargs):
        """Track a data modification event."""
        if self.client:
            try:
                self.client.trace(
                    name=f"modify_data_{table_name}",
                    input={"table_name": table_name, "prompt": modification_prompt},
                    output={"status": "completed", **kwargs}
                )
            except Exception as e:
                print(f"Error tracking modification: {e}")

