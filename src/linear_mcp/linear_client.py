"""Linear GraphQL API client."""

import os
from typing import Any, Optional

import httpx
from pydantic import BaseModel


class LinearConfig(BaseModel):
    """Configuration for Linear API client."""

    api_key: str
    api_url: str = "https://api.linear.app/graphql"
    timeout: int = 30


class LinearClient:
    """Client for interacting with Linear's GraphQL API."""

    def __init__(self, config: Optional[LinearConfig] = None):
        """Initialize Linear client.

        Args:
            config: LinearConfig object. If not provided, will read from environment.
        """
        if config is None:
            api_key = os.getenv("LINEAR_API_KEY")
            if not api_key:
                raise ValueError("LINEAR_API_KEY environment variable is required")
            config = LinearConfig(api_key=api_key)

        self.config = config
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": f"{self.config.api_key}",
                "Content-Type": "application/json",
            },
            timeout=self.config.timeout,
        )

    async def _execute_query(self, query: str, variables: Optional[dict] = None) -> dict:
        """Execute a GraphQL query.

        Args:
            query: GraphQL query string
            variables: Query variables

        Returns:
            Response data from Linear API

        Raises:
            httpx.HTTPError: If request fails
        """
        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        response = await self.client.post(self.config.api_url, json=payload)
        response.raise_for_status()

        data = response.json()
        if "errors" in data:
            error_messages = [e.get("message", str(e)) for e in data["errors"]]
            raise Exception(f"GraphQL errors: {', '.join(error_messages)}")

        return data.get("data", {})

    async def get_viewer(self) -> dict:
        """Get current user information.

        Returns:
            User information
        """
        query = """
        query {
            viewer {
                id
                name
                email
            }
        }
        """
        return await self._execute_query(query)

    async def get_teams(self) -> list[dict]:
        """Get all teams accessible to the user.

        Returns:
            List of teams
        """
        query = """
        query {
            teams {
                nodes {
                    id
                    name
                    key
                    description
                }
            }
        }
        """
        data = await self._execute_query(query)
        return data.get("teams", {}).get("nodes", [])

    async def get_workflow_states(self, team_id: str) -> list[dict]:
        """Get workflow states for a team.

        Args:
            team_id: Team identifier

        Returns:
            List of workflow states
        """
        query = """
        query($teamId: String!) {
            team(id: $teamId) {
                states {
                    nodes {
                        id
                        name
                        type
                        position
                    }
                }
            }
        }
        """
        data = await self._execute_query(query, {"teamId": team_id})
        return data.get("team", {}).get("states", {}).get("nodes", [])

    async def create_issue(
        self,
        title: str,
        team_id: str,
        description: Optional[str] = None,
        state_id: Optional[str] = None,
        priority: Optional[int] = None,
        assignee_id: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> dict:
        """Create a new issue.

        Args:
            title: Issue title
            team_id: Team identifier
            description: Issue description (markdown)
            state_id: Workflow state ID
            priority: Priority (0=No priority, 1=Urgent, 2=High, 3=Medium, 4=Low)
            assignee_id: User ID to assign
            project_id: Project ID to add issue to

        Returns:
            Created issue data
        """
        query = """
        mutation($input: IssueCreateInput!) {
            issueCreate(input: $input) {
                success
                issue {
                    id
                    identifier
                    title
                    url
                    state {
                        id
                        name
                    }
                }
            }
        }
        """

        input_data: dict[str, Any] = {
            "title": title,
            "teamId": team_id,
        }

        if description:
            input_data["description"] = description
        if state_id:
            input_data["stateId"] = state_id
        if priority is not None:
            input_data["priority"] = priority
        if assignee_id:
            input_data["assigneeId"] = assignee_id
        if project_id:
            input_data["projectId"] = project_id

        data = await self._execute_query(query, {"input": input_data})
        return data.get("issueCreate", {})

    async def update_issue(
        self,
        issue_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        state_id: Optional[str] = None,
        priority: Optional[int] = None,
    ) -> dict:
        """Update an existing issue.

        Args:
            issue_id: Issue identifier
            title: New title
            description: New description
            state_id: New workflow state ID
            priority: New priority

        Returns:
            Updated issue data
        """
        query = """
        mutation($id: String!, $input: IssueUpdateInput!) {
            issueUpdate(id: $id, input: $input) {
                success
                issue {
                    id
                    identifier
                    title
                    state {
                        id
                        name
                    }
                }
            }
        }
        """

        input_data: dict[str, Any] = {}
        if title:
            input_data["title"] = title
        if description is not None:
            input_data["description"] = description
        if state_id:
            input_data["stateId"] = state_id
        if priority is not None:
            input_data["priority"] = priority

        data = await self._execute_query(query, {"id": issue_id, "input": input_data})
        return data.get("issueUpdate", {})

    async def list_issues(
        self,
        team_id: str,
        limit: int = 50,
        state_type: Optional[str] = None,
        assignee_id: Optional[str] = None,
    ) -> list[dict]:
        """List issues for a team.

        Args:
            team_id: Team identifier
            limit: Maximum number of issues to return
            state_type: Filter by state type (backlog, unstarted, started, completed, canceled)
            assignee_id: Filter by assignee

        Returns:
            List of issues
        """
        query = """
        query($teamId: String!, $first: Int!, $filter: IssueFilter) {
            team(id: $teamId) {
                issues(first: $first, filter: $filter) {
                    nodes {
                        id
                        identifier
                        title
                        description
                        url
                        priority
                        state {
                            id
                            name
                            type
                        }
                        assignee {
                            id
                            name
                        }
                    }
                }
            }
        }
        """

        filter_obj: dict[str, Any] = {}
        if state_type:
            filter_obj["state"] = {"type": {"eq": state_type}}
        if assignee_id:
            filter_obj["assignee"] = {"id": {"eq": assignee_id}}

        variables = {
            "teamId": team_id,
            "first": limit,
        }
        if filter_obj:
            variables["filter"] = filter_obj

        data = await self._execute_query(query, variables)
        return data.get("team", {}).get("issues", {}).get("nodes", [])

    async def add_comment(self, issue_id: str, body: str) -> dict:
        """Add a comment to an issue.

        Args:
            issue_id: Issue identifier
            body: Comment body (markdown)

        Returns:
            Created comment data
        """
        query = """
        mutation($input: CommentCreateInput!) {
            commentCreate(input: $input) {
                success
                comment {
                    id
                    body
                    createdAt
                }
            }
        }
        """

        input_data = {
            "issueId": issue_id,
            "body": body,
        }

        data = await self._execute_query(query, {"input": input_data})
        return data.get("commentCreate", {})

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
