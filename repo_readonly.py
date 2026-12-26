"""Fixed public repository navigation. No credentials or mutations."""

BASE = "https://github.com/shkshair-create/signal-desk-agent"
PATHS = {"repo": "", "repo files": "/tree/main", "repo prs": "/pulls", "repo runs": "/actions", "repo commits": "/commits/main"}


def repo_reply(text):
    path = PATHS.get(text.strip().lower())
    if path is None:
        return "Read-only: repo, repo files, repo prs, repo runs, repo commits. Changes and deletions are disabled."
    return BASE + path
