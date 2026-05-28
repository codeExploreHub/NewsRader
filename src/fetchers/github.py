"""GitHub fetcher for releases and user activity.

Fetches:
1. Repository releases
2. User activity (commits, PRs, issues)
3. Trending repositories
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import logging

from ..models import ContentItem, SourceType, FetchResult
from .base import BaseFetcher

logger = logging.getLogger(__name__)


class GitHubFetcher(BaseFetcher):
    """Fetch data from GitHub (releases, activity, trending)."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize GitHub fetcher.

        Args:
            config: Configuration with keys:
                - token: GitHub personal access token (optional, increases rate limit)
                - repos: List of "owner/repo" to watch for releases (legacy)
                - users: List of usernames to watch for activity (legacy)
                - sources: List of Horizon-style source dicts with "type" field
                - trending_languages: Languages for trending repos (optional)
                - limit_per_source: Max items per source type
        """
        self.token = config.get("token")
        self.limit_per_source = config.get("limit_per_source", 10)

        # Support both legacy format and Horizon format
        self.sources = config.get("sources", [])
        
        # Convert legacy format to Horizon format
        for repo in config.get("repos", []):
            owner, repo_name = repo.split("/", 1) if "/" in repo else (repo, "")
            self.sources.append({
                "type": "repo_releases",
                "owner": owner,
                "repo": repo_name,
                "enabled": True
            })
        
        for user in config.get("users", []):
            self.sources.append({
                "type": "user_events",
                "username": user,
                "enabled": True
            })

        self.trending_languages = config.get("trending_languages", [])

        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "NewsRader-GitHub-Fetcher",
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"

    async def fetch(self, since: datetime, limit: int = 20) -> FetchResult:
        """Fetch GitHub data.

        Args:
            since: Fetch items after this time
            limit: Maximum total items to fetch

        Returns:
            FetchResult with items and metadata
        """
        items: List[ContentItem] = []
        errors: List[str] = []

        # Process each configured source
        for source in self.sources:
            if not source.get("enabled", True):
                continue
                
            source_type = source.get("type")
            
            if source_type == "repo_releases":
                try:
                    owner = source.get("owner")
                    repo = source.get("repo")
                    releases = await self._fetch_releases_for_repo(owner, repo, since)
                    items.extend(releases)
                except Exception as e:
                    repo_id = f"{source.get('owner', '')}/{source.get('repo', '')}"
                    errors.append(f"Release fetch failed for {repo_id}: {e}")
            
            elif source_type == "user_events":
                try:
                    username = source.get("username")
                    activities = await self._fetch_activity_for_user(username, since)
                    items.extend(activities)
                except Exception as e:
                    username = source.get("username", "unknown")
                    errors.append(f"User activity fetch failed for {username}: {e}")

        # Fetch trending (if configured)
        if self.trending_languages:
            try:
                trending = await self._fetch_trending()
                items.extend(trending)
            except Exception as e:
                errors.append(f"Trending fetch failed: {e}")

        return FetchResult(
            source_name="GitHub",
            items=items[:limit],
            success=len(items) > 0,
            error=", ".join(errors) if errors else None
        )

    async def _fetch_releases_for_repo(self, owner: str, repo: str, since: datetime) -> List[ContentItem]:
        """Fetch recent releases from a specific repository."""
        from ..utils.http_client import HTTPClient
        items = []
        repo_full = f"{owner}/{repo}"
        
        async with HTTPClient(timeout=15) as http_client:
            try:
                url = f"https://api.github.com/repos/{owner}/{repo}/releases"
                response = await http_client.get(url, headers=self.headers)

                if response.status_code == 200:
                    releases = response.json()

                    for release in releases[:self.limit_per_source]:
                        published_at = datetime.fromisoformat(
                            release["published_at"].replace("Z", "+00:00")
                        )

                        if published_at < since:
                            break

                        item = ContentItem(
                            id=f"github_release_{repo_full}_{release['id']}",
                            title=f"{repo_full}: {release['name'] or release['tag_name']}",
                            content=release.get("body", "")[:500] or "New release",
                            url=release["html_url"],
                            published_at=published_at,
                            author=release["author"]["login"],
                            source_type=SourceType.GITHUB,
                            metadata={
                                "repo": repo_full,
                                "tag_name": release["tag_name"],
                                "prerelease": release.get("prerelease", False),
                                "type": "release",
                            },
                        )
                        items.append(item)
            except Exception as e:
                logger.error(f"Error fetching releases for {repo_full}: {e}")

        return items

    async def _fetch_activity_for_user(self, username: str, since: datetime) -> List[ContentItem]:
        """Fetch recent activity from a specific user."""
        from ..utils.http_client import HTTPClient
        items = []
        
        async with HTTPClient(timeout=15) as http_client:
            try:
                url = f"https://api.github.com/users/{username}/events"
                response = await http_client.get(url, headers=self.headers)

                if response.status_code == 200:
                    events = response.json()

                    for event in events[:self.limit_per_source]:
                        created_at = datetime.fromisoformat(
                            event["created_at"].replace("Z", "+00:00")
                        )

                        if created_at < since:
                            break

                        if event["type"] in ["PushEvent", "PullRequestEvent", "IssuesEvent", "CreateEvent"]:
                            item = self._event_to_item(event, username, created_at)
                            if item:
                                items.append(item)
            except Exception as e:
                logger.error(f"Error fetching activity for {username}: {e}")

        return items

    def _event_to_item(self, event: Dict, username: str, created_at: datetime) -> Optional[ContentItem]:
        """Convert GitHub event to ContentItem."""
        event_type = event["type"]
        repo = event["repo"]["name"]

        if event_type == "PushEvent":
            commits = event.get("payload", {}).get("commits", [])
            if commits:
                first_commit = commits[0]
                return ContentItem(
                    id=f"github_event_{event['id']}",
                    title=f"{username} pushed to {repo}",
                    content=first_commit.get("message", "Code push")[:500],
                    url=f"https://github.com/{repo}/commits",
                    published_at=created_at,
                    author=username,
                    source_type=SourceType.GITHUB,
                    metadata={
                        "repo": repo,
                        "type": "push",
                        "commit_count": len(commits),
                    },
                )

        elif event_type == "PullRequestEvent":
            payload = event.get("payload", {})
            pr = payload.get("pull_request", {})
            action = payload.get("action", "opened")

            return ContentItem(
                id=f"github_event_{event['id']}",
                title=f"{username} {action} PR in {repo}: {pr.get('title', 'PR')}",
                content=pr.get("body", "")[:500] or f"Pull request {action}",
                url=pr.get("html_url", f"https://github.com/{repo}/pulls"),
                published_at=created_at,
                author=username,
                source_type=SourceType.GITHUB,
                metadata={
                    "repo": repo,
                    "type": "pull_request",
                    "action": action,
                },
            )

        elif event_type == "IssuesEvent":
            payload = event.get("payload", {})
            issue = payload.get("issue", {})
            action = payload.get("action", "opened")

            return ContentItem(
                id=f"github_event_{event['id']}",
                title=f"{username} {action} issue in {repo}: {issue.get('title', 'Issue')}",
                content=issue.get("body", "")[:500] or f"Issue {action}",
                url=issue.get("html_url", f"https://github.com/{repo}/issues"),
                published_at=created_at,
                author=username,
                source_type=SourceType.GITHUB,
                metadata={
                    "repo": repo,
                    "type": "issue",
                    "action": action,
                },
            )

        return None

    async def _fetch_trending(self) -> List[ContentItem]:
        """Fetch trending repositories (via GitHub API search)."""
        from ..utils.http_client import HTTPClient

        items = []

        async with HTTPClient(timeout=15) as http_client:
            for language in self.trending_languages[:3]:
                try:
                    query = f"language:{language} stars:>1000"
                    url = f"https://api.github.com/search/repositories"
                    params = {
                        "q": query,
                        "sort": "stars",
                        "order": "desc",
                        "per_page": 5,
                    }

                    response = await http_client.get(url, headers=self.headers, params=params)

                    if response.status_code == 200:
                        data = response.json()

                        for repo in data.get("items", []):
                            item = ContentItem(
                                id=f"github_trending_{repo['id']}",
                                title=f"Trending: {repo['full_name']} ({language})",
                                content=repo.get("description", "No description")[:500],
                                url=repo["html_url"],
                                published_at=datetime.fromisoformat(
                                    repo["updated_at"].replace("Z", "+00:00")
                                ),
                                author=repo["owner"]["login"],
                                source_type=SourceType.GITHUB,
                                metadata={
                                    "repo": repo["full_name"],
                                    "type": "trending",
                                    "language": language,
                                    "stars": repo["stargazers_count"],
                                    "forks": repo["forks_count"],
                                },
                            )
                            items.append(item)
                except Exception as e:
                    print(f"Error fetching trending for {language}: {e}")

        return items
