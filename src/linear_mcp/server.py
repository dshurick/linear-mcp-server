"""Linear MCP Server implementation."""

import asyncio
import logging
import os
from typing import Any

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server

from .linear_client import LinearClient
from .tools import get_tool_definitions, register_tools

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("linear-mcp-server")


async def main():
    """Run the Linear MCP server."""
    # Validate environment
    api_key = os.getenv("LINEAR_API_KEY")
    if not api_key:
        logger.error("LINEAR_API_KEY environment variable is required")
        raise ValueError("LINEAR_API_KEY environment variable is required")

    logger.info("Starting Linear MCP server...")

    # Initialize Linear client
    client = LinearClient()

    # Test connection
    try:
        viewer = await client.get_viewer()
        logger.info(f"Connected to Linear as: {viewer['viewer']['name']} ({viewer['viewer']['email']})")
    except Exception as e:
        logger.error(f"Failed to connect to Linear API: {e}")
        raise

    # Create MCP server
    server = Server("linear-mcp-server")

    # Register tools
    register_tools(server, client)

    # List available tools
    logger.info("Registered tools:")
    for tool in get_tool_definitions():
        logger.info(f"  - {tool.name}: {tool.description}")

    # Run server
    async with stdio_server() as (read_stream, write_stream):
        logger.info("Server running on stdio")
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )

    # Cleanup
    await client.close()
    logger.info("Server shutdown complete")


def run():
    """Entry point for the server."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server interrupted by user")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    run()
