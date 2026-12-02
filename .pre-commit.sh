#!/usr/bin/env bash

set -euo pipefail
uv lock
git add uv.lock
