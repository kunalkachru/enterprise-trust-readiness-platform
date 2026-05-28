#!/usr/bin/env bash
set -euo pipefail

TARGET_PATH="${1:-/tmp/etrp-demo-target-repo}"

rm -rf "${TARGET_PATH}"
mkdir -p "${TARGET_PATH}/src"

cd "${TARGET_PATH}"
git init >/dev/null
git config user.name "Codex Demo"
git config user.email "codex-demo@example.com"

cat > src/auth.ts <<'EOF'
bypassAdminAuth();
EOF

cat > src/admin-routes.ts <<'EOF'
export const adminRoutes = [];
EOF

cat > package.json <<'EOF'
{
  "name": "etrp-demo-target-repo",
  "private": true,
  "scripts": {
    "test": "node -e \"console.log('repo validation ok')\""
  }
}
EOF

git add src/auth.ts src/admin-routes.ts package.json
git commit -m "seed demo repo" >/dev/null

printf 'Prepared demo target repo at %s\n' "${TARGET_PATH}"
