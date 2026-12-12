#!/bin/zsh
# usage: gen.sh name [name...]  — one GPT Image call per name, 4 in parallel
# CODEX_IMG: a script called as `CODEX_IMG <out.png> <prompt>` that writes one image. The author used a private wrapper
# around the Codex CLI's built-in GPT Image generator (not included); any image model with the same two arguments works.
: ${CODEX_IMG:?set CODEX_IMG to an image generator script}
export CODEX_IMG
cd "$(dirname "$0")"
printf '%s\n' "$@" | xargs -P 4 -I{} sh -c 'p=$(python3 -c "import json,sys;print(json.load(open(\"prompts.json\"))[sys.argv[1]])" {}); "$CODEX_IMG" "$PWD/{}.png" "$p" > {}.log 2>&1; tail -1 {}.log'
