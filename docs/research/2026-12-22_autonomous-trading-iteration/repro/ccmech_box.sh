#!/bin/bash
# 试隔离箱里能不能干项目的活（测试、git 提交、多进程），不含联网。联网口见 indep_box_gate.py。
# 用法: ccmech_box.sh <项目克隆目录，已 uv sync> <空的家目录> <只读数据目录> 命令...
W=$(realpath "$1") H=$(realpath "$2") R=$(realpath "$3"); shift 3
PY=$(dirname "$(dirname "$(readlink -f "$W/.venv/bin/python")")"); mkdir -p "$W/ro_demo"
exec bwrap --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
 --proc /proc --dev /dev --tmpfs /tmp --ro-bind "$PY" "$PY" --ro-bind "$HOME/.local/bin/uv" /opt/uv \
 --bind "$H" /home/w --bind "$W" /work --ro-bind "$R" /work/ro_demo --chdir /work \
 --clearenv --setenv PATH /opt:/usr/bin:/bin --setenv HOME /home/w --unshare-net --unshare-pid --die-with-parent "$@"
