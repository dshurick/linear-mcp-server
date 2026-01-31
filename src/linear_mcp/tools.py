"""MCP tool definitions for Linear operations."""

from typing import Any

from mcp.server import Server
from mcp.types import Tool, TextContent

from .linear_client import LinearClient


def register_tools(server: Server, client: LinearClient):
    """Register all Linear tools with the MCP server.

    Args:
        server: MCP server instance
        client: Linear API client
    """

    @server.call_tool()
    async def linear_get_teams() -> list[TextContent]:
        """Get all teams accessible to the user."""
        teams = await client.get_teams()

        if not teams:
            return [TextContent(type="text", text="No teams found")]

        result = "Available teams:\n\n"
        for team in teams:
            result += f"- **{team['name']}** (`{team['key']}`)\n"
            result += f"  ID: `{team['id']}`\n"
            if team.get("description"):
                result += f"  {team['description']}\n"
            result += "\n"

        return [TextContent(type="text", text=result)]

    @server.call_tool()
    async def linear_get_workflow_states(team_id: str) -> list[TextContent]:
        """Get workflow states for a team.

        Args:
            team_id: Team identifier
        """
        states = await client.get_workflow_states(team_id)

        if not states:
            return [TextContent(type="text", text=f"No workflow states found for team {team_id}")]

        # Sort by position
        states = sorted(states, key=lambda s: s.get("position", 0))

        result = f"Workflow states for team {team_id}:\n\n"
        for state in states:
            result += f"- **{state['name']}** (`{state['type']}`)\n"
            result += f"  ID: `{state['id']}`\n"

        return [TextContent(type="text", text=result)]

    @server.call_tool()
    async def linear_create_issue(
        title: str,
        team_id: str,
        description: str = "",
        state_id: str = "",
        priority: int = 0,
        assignee_id: str = "",
        project_id: str = "",
    ) -> list[TextContent]:
        """Create a new Linear issue.

        Args:
            title: Issue title
            team_id: Team identifier
            description: Issue description (markdown)
            state_id: Workflow state ID (optional)
            priority: Priority (0=No priority, 1=Urgent, 2=High, 3=Medium, 4=Low)
            assignee_id: User ID to assign (optional)
            project_id: Project ID to add issue to (optional)
        """
        result = await client.create_issue(
            title=title,
            team_id=team_id,
            description=description if description else None,
            state_id=state_id if state_id else None,
            priority=priority if priority > 0 else None,
            assignee_id=assignee_id if assignee_id else None,
            project_id=project_id if project_id else None,
        )

        if result.get("success"):
            issue = result["issue"]
            response = f"✅ Created issue **{issue['identifier']}**: {issue['title']}\n\n"
            response += f"URL: {issue['url']}\n"
            response += f"State: {issue['state']['name']}\n"
            response += f"ID: `{issue['id']}`"
            return [TextContent(type="text", text=response)]
        else:
            return [TextContent(type="text", text="❌ Failed to create issue")]

    @server.call_tool()
    async def linear_update_issue(
        issue_id: str,
        title: str = "",
        description: str = "",
        state_id: str = "",
        priority: int = -1,
    ) -> list[TextContent]:
        """Update an existing Linear issue.

        Args:
            issue_id: Issue identifier
            title: New title (optional)
            description: New description (optional)
            state_id: New workflow state ID (optional)
            priority: New priority (0=No priority, 1=Urgent, 2=High, 3=Medium, 4=Low, -1=no change)
        """
        result = await client.update_issue(
            issue_id=issue_id,
            title=title if title else None,
            description=description if description else None,
            state_id=state_id if state_id else None,
            priority=priority if priority >= 0 else None,
        )

        if result.get("success"):
            issue = result["issue"]
            response = f"✅ Updated issue **{issue['identifier']}**: {issue['title']}\n\n"
            response += f"State: {issue['state']['name']}\n"
            response += f"ID: `{issue['id']}`"
            return [TextContent(type="text", text=response)]
        else:
            return [TextContent(type="text", text="❌ Failed to update issue")]

    @server.call_tool()
    async def linear_list_issues(
        team_id: str,
        limit: int = 20,
        state_type: str = "",
        assignee_id: str = "",
    ) -> list[TextContent]:
        """List issues for a team.

        Args:
            team_id: Team identifier
            limit: Maximum number of issues to return (default: 20)
            state_type: Filter by state type: backlog, unstarted, started, completed, canceled (optional)
            assignee_id: Filter by assignee ID (optional)
        """
        issues = await client.list_issues(
            team_id=team_id,
            limit=limit,
            state_type=state_type if state_type else None,
            assignee_id=assignee_id if assignee_id else None,
        )

        if not issues:
            return [TextContent(type="text", text="No issues found")]

        result = f"Found {len(issues)} issue(s):\n\n"
        for issue in issues:
            result += f"### {issue['identifier']}: {issue['title']}\n"
            result += f"**State:** {issue['state']['name']} ({issue['state']['type']})\n"

            priority_map = {0: "No priority", 1: "Urgent", 2: "High", 3: "Medium", 4: "Low"}
            result += f"**Priority:** {priority_map.get(issue.get('priority', 0), 'Unknown')}\n"

            if issue.get("assignee"):
                result += f"**Assignee:** {issue['assignee']['name']}\n"

            result += f"**URL:** {issue['url']}\n"
            result += f"**ID:** `{issue['id']}`\n\n"

        return [TextContent(type="text", text=result)]

    @server.call_tool()
    async def linear_add_comment(issue_id: str, body: str) -> list[TextContent]:
        """Add a comment to a Linear issue.

        Args:
            issue_id: Issue identifier
            body: Comment body (markdown)
        """
        result = await client.add_comment(issue_id=issue_id, body=body)

        if result.get("success"):
            comment = result["comment"]
            response = f"✅ Added comment to issue\n\n"
            response += f"Created at: {comment['createdAt']}\n"
            response += f"Comment ID: `{comment['id']}`"
            return [TextContent(type="text", text=response)]
        else:
            return [TextContent(type="text", text="❌ Failed to add comment")]


def get_tool_definitions() -> list[Tool]:
    """Get tool definitions for MCP server registration.

    Returns:
        List of tool definitions
    """
    return [
        Tool(
            name="linear_get_teams",
            description="Get all Linear teams accessible to the user. Returns team names, keys, and IDs.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        Tool(
            name="linear_get_workflow_states",
            description="Get workflow states for a Linear team. Returns state names, types, and IDs.",
            inputSchema={
                "type": "object",
                "properties": {
                    "team_id": {
                        "type": "string",
                        "description": "Team identifier",
                    },
                },
                "required": ["team_id"],
            },
        ),
        Tool(
            name="linear_create_issue",
            description="Create a new issue in Linear. Returns the created issue identifier and URL.",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Issue title",
                    },
                    "team_id": {
                        "type": "string",
                        "description": "Team identifier",
                    },
                    "description": {
                        "type": "string",
                        "description": "Issue description in markdown format (optional)",
                    },
                    "state_id": {
                        "type": "string",
                        "description": "Workflow state ID (optional, defaults to team default)",
                    },
                    "priority": {
                        "type": "integer",
                        "description": "Priority: 0=No priority, 1=Urgent, 2=High, 3=Medium, 4=Low (default: 0)",
                    },
                    "assignee_id": {
                        "type": "string",
                        "description": "User ID to assign the issue to (optional)",
                    },
                    "project_id": {
                        "type": "string",
                        "description": "Project ID to add the issue to (optional)",
                    },
                },
                "required": ["title", "team_id"],
            },
        ),
        Tool(
            name="linear_update_issue",
            description="Update an existing Linear issue. Can update title, description, state, or priority.",
            inputSchema={
                "type": "object",
                "properties": {
                    "issue_id": {
                        "type": "string",
                        "description": "Issue identifier",
                    },
                    "title": {
                        "type": "string",
                        "description": "New issue title (optional)",
                    },
                    "description": {
                        "type": "string",
                        "description": "New issue description in markdown (optional)",
                    },
                    "state_id": {
                        "type": "string",
                        "description": "New workflow state ID (optional)",
                    },
                    "priority": {
                        "type": "integer",
                        "description": "New priority: 0=No priority, 1=Urgent, 2=High, 3=Medium, 4=Low (optional, -1 for no change)",
                    },
                },
                "required": ["issue_id"],
            },
        ),
        Tool(
            name="linear_list_issues",
            description="List issues for a Linear team with optional filters. Returns issue identifiers, titles, states, and URLs.",
            inputSchema={
                "type": "object",
                "properties": {
                    "team_id": {
                        "type": "string",
                        "description": "Team identifier",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of issues to return (default: 20)",
                    },
                    "state_type": {
                        "type": "string",
                        "description": "Filter by state type: backlog, unstarted, started, completed, canceled (optional)",
                    },
                    "assignee_id": {
                        "type": "string",
                        "description": "Filter by assignee user ID (optional)",
                    },
                },
                "required": ["team_id"],
            },
        ),
        Tool(
            name="linear_add_comment",
            description="Add a comment/progress update to a Linear issue. Supports markdown formatting.",
            inputSchema={
                "type": "object",
                "properties": {
                    "issue_id": {
                        "type": "string",
                        "description": "Issue identifier",
                    },
                    "body": {
                        "type": "string",
                        "description": "Comment body in markdown format",
                    },
                },
                "required": ["issue_id", "body"],
            },
        ),
    ]
