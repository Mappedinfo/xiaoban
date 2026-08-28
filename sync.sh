#!/usr/bin/env bash
# sync.sh —— 小伴仓库三方同步(Mac ⇄ 树莓派 ⇄ GitHub)
#
# 为什么不用 git over ssh:Pi 的 git 装在 ~/.local/bin,非交互 SSH 环境下
# git 协议(upload-pack)无法 fork 子进程,实测不可用。因此两个方向都走
# 已验证的替代通道:
#   pull: Pi → tar 流打包 → 本地 fetch + 快进 → GitHub(https)
#   push: 本地 → git bundle 传到 Pi → Pi 上 fetch + 快进 → GitHub(https)
#
# 方向约定:树莓派是开发主力,平时在 Pi 上提交后到 Mac 跑 pull 发布;
# 在 Mac 上改了东西(如本脚本)就跑 push。所有更新只做 fast-forward,
# 出现分叉一律停下来让人处理,绝不强推。
#
# 用法:
#   ./sync.sh status   # 查看本地 / Pi / GitHub 三方位置(默认)
#   ./sync.sh pull     # Pi → 本地 → GitHub
#   ./sync.sh push     # 本地 → Pi → GitHub
#
# Pi 的 IP 是动态的:连不上时更新 ~/.ssh/config 里 xiaoban-pi 的 HostName,
# 或临时用环境变量 PI_SSH=ssh://user@ip 指定。

set -euo pipefail

PI_SSH="${PI_SSH:-xiaoban-pi}"
PI_DIR="${PI_DIR:-/home/sys001/workspace/companion-bot}"
PI_GIT="${PI_GIT:-/home/sys001/.local/bin/git}"

die()  { echo "✗ $*" >&2; exit 1; }
info() { echo "→ $*"; }
ok()   { echo "✓ $*"; }

pi() {  # 在 Pi 上执行命令;BatchMode 保证密钥失效时快速失败而非挂住
  ssh -o BatchMode=yes -o ConnectTimeout=8 "$PI_SSH" "$@"
}

git rev-parse --git-dir >/dev/null 2>&1 || die "请在仓库内运行本脚本"
cd "$(git rev-parse --show-toplevel)"

require_clean() {
  [ -z "$(git status --porcelain)" ] || die "本地工作区不干净,先 commit 或 stash 再同步"
}

require_pi() {
  pi true 2>/dev/null || die "连不上 $PI_SSH —— Pi 的 IP 是动态的,更新 ~/.ssh/config 里的 HostName 后重试"
  pi "[ -x $PI_GIT ] && [ -d $PI_DIR/.git ]" \
    || die "Pi 上 $PI_GIT 或 $PI_DIR 不可用(环境变量 PI_GIT / PI_DIR 可覆盖)"
}

local_head()  { git rev-parse HEAD; }
pi_head()     { pi "$PI_GIT -C $PI_DIR rev-parse HEAD"; }
github_head() {
  local h; h=$(git ls-remote origin refs/heads/main | cut -f1)
  [ -n "$h" ] || die "读不到 GitHub 远端 main(网络或认证问题)"
  echo "$h"
}

sync_github() {  # 收尾:把本地 main 按需 fast-forward 推到 GitHub
  local L G; L=$(local_head); G=$(github_head)
  if [ "$L" = "$G" ]; then
    ok "GitHub 已是最新(${L:0:7})"
  elif git merge-base --is-ancestor "$G" "$L" 2>/dev/null; then
    info "推送 GitHub: ${G:0:7} → ${L:0:7}"
    git push origin main
    ok "GitHub main = $(github_head)"
  else
    die "本地与 GitHub 分叉(本地 ${L:0:7} / 远端 ${G:0:7}),请手动处理后再同步"
  fi
}

cmd_status() {
  local L P G
  L=$(local_head); P=$(pi_head); G=$(github_head)
  echo "本地   ${L:0:7}  $(git log -1 --format=%s)"
  echo "Pi     ${P:0:7}  $(pi "$PI_GIT -C $PI_DIR log -1 --format=%s")"
  echo "GitHub ${G:0:7}"
  if [ "$L" = "$P" ] && [ "$P" = "$G" ]; then
    ok "三方一致"
  else
    echo "· 三方不一致 —— Pi 领先跑 pull,本地领先跑 push"
  fi
}

cmd_pull() {
  require_pi
  require_clean
  local P L; P=$(pi_head); L=$(local_head)
  if [ "$P" = "$L" ]; then ok "本地已与 Pi 一致(${L:0:7})"; sync_github; return; fi

  local TMP; TMP=$(mktemp -d /tmp/xiaoban-sync.XXXXXX)
  trap 'rm -rf "$TMP"' EXIT
  info "tar 流复制 Pi 仓库 → $TMP"
  pi "cd $PI_DIR && tar czf - --exclude=__pycache__ --exclude=node_modules --exclude=.venv ." \
    > "$TMP/repo.tgz"
  mkdir "$TMP/repo" && tar xzf "$TMP/repo.tgz" -C "$TMP/repo"

  info "快进本地 main: ${L:0:7} → ${P:0:7}"
  git fetch "$TMP/repo" main
  git merge --ff-only FETCH_HEAD \
    || die "Pi 落后于本地或历史分叉 —— 反方向请用 ./sync.sh push"
  ok "本地 main = $(local_head)"
  sync_github
}

cmd_push() {
  require_pi
  require_clean
  local P L; P=$(pi_head); L=$(local_head)
  if [ "$P" = "$L" ]; then ok "Pi 已与本地一致(${L:0:7})"; sync_github; return; fi

  [ -z "$(pi "$PI_GIT -C $PI_DIR status --porcelain")" ] \
    || die "Pi 工作区不干净,先登录 Pi 处理再 push"

  info "打包 bundle 并传到 Pi"
  local BUNDLE; BUNDLE=$(mktemp /tmp/xiaoban-bundle.XXXXXX)
  git bundle create -q "$BUNDLE" main
  scp -q -o BatchMode=yes "$BUNDLE" "$PI_SSH:/tmp/xiaoban-sync.bundle"

  info "Pi 上 fetch + 快进: ${P:0:7} → ${L:0:7}"
  pi "$PI_GIT -C $PI_DIR fetch /tmp/xiaoban-sync.bundle main && \
      $PI_GIT -C $PI_DIR merge --ff-only FETCH_HEAD && \
      rm -f /tmp/xiaoban-sync.bundle" \
    || die "Pi 快进失败(Pi 领先或分叉?)—— 先跑 ./sync.sh status 看方向"
  rm -f "$BUNDLE"
  ok "Pi main = $(pi_head)"
  sync_github
}

case "${1:-status}" in
  status) require_pi; cmd_status ;;
  pull)   cmd_pull ;;
  push)   cmd_push ;;
  *) die "用法: ./sync.sh [status|pull|push]" ;;
esac
