from core.access import protect_previews
from core.client import (
    get_client,
    load_credentials,
)
from core.dns import (
    ensure_cname,
    find_zone_id,
)
from core.pages import (
    attach_domain,
    create_git_project,
    project_exists,
)
from core.redirects import (
    add_redirects,
    build_redirects,
    ensure_redirect_rule,
    find_or_create_list,
)


REPO = "owner/repo"
PROJECT = "my-site"
DOMAIN = "example.com"
BRANCH = "main"
BUILD_CONFIG = {"build_command": "npm ci && npm run build", "destination_dir": "dist", "root_dir": ""}
WATCH_PATHS = ["*"]
IGNORE_PATHS = []
NODE_VERSION = "26"
PREVIEW_DEPLOYMENTS = "none"
PREVIEW_ACCESS_EMAILS = ["you@example.com"]
APPLY = False


def main(
    repo: str,
    project: str,
    domain: str,
    branch: str,
    build_config: dict[str, str],
    watch_paths: list[str],
    ignore_paths: list[str],
    node_version: str,
    preview_setting: str,
    access_emails: list[str],
    apply: bool,
) -> None:
    """Create a Git-connected Pages site with its custom domain, www, and redirects.

    Args:
        repo: The GitHub repository as owner/name.
        project: The Pages project name (lowercase letters, digits, hyphens).
        domain: The bare domain, whose zone must be in this account.
        branch: The production branch.
        build_config: The Pages build_config: build_command, destination_dir (output folder), root_dir.
        watch_paths: Repo paths whose changes trigger a build, e.g. ["*"] for everything.
        ignore_paths: Repo paths whose changes never trigger a build.
        node_version: The NODE_VERSION used by the build.
        preview_setting: Which branches build previews: "none", "all", or "custom".
        access_emails: Emails allowed to view previews through Cloudflare Access; empty skips Access.
        apply: Whether to make the changes or only print what would change.
    """
    token, account_id = load_credentials()
    client = get_client(token)
    if project_exists(client, account_id, project):
        raise SystemExit(f"Pages project {project} already exists. Nothing changed.")
    zone_id = find_zone_id(client, account_id, domain)
    if zone_id is None:
        raise SystemExit(f"No zone for {domain} in this account. Nothing changed.")

    pages_subdomain = f"{project}.pages.dev"
    domains = [domain, f"www.{domain}"]
    create_git_project(
        client, account_id, project, repo, branch, build_config, watch_paths, ignore_paths, node_version, preview_setting, apply
    )
    if access_emails:
        protect_previews(client, account_id, project, access_emails, apply)
    for hostname in domains:
        attach_domain(client, account_id, project, hostname, apply)
        ensure_cname(client, zone_id, hostname, pages_subdomain, apply)

    list_id = find_or_create_list(client, account_id, apply)
    add_redirects(client, account_id, list_id, build_redirects(pages_subdomain, domains, domain), apply)
    ensure_redirect_rule(client, account_id, apply)
    if apply:
        print(f"\nDone. Push to {branch} to trigger the first build.")
    else:
        print("\nDry run only. Set APPLY = True to make these changes.")


if __name__ == "__main__":
    main(
        REPO,
        PROJECT,
        DOMAIN,
        BRANCH,
        BUILD_CONFIG,
        WATCH_PATHS,
        IGNORE_PATHS,
        NODE_VERSION,
        PREVIEW_DEPLOYMENTS,
        PREVIEW_ACCESS_EMAILS,
        APPLY,
    )
