#!/bin/sh
# 电池保养：长期插电时让电池在 LOW~HIGH 之间循环。
#
# charge_control_end_threshold = HIGH → 容量达到 HIGH% 时停止给电池充电，
#   适配器->系统的供电路径保留（旁路直供）。
# charge_control_end_threshold = 0    → 立即停止充电（旁路直供）。
# 降到 LOW% 时恢复充电到 HIGH%。
set -u

BAT=/sys/class/power_supply/bms
CHG=/sys/class/power_supply/pmi8998_charger
CONF=/etc/default/battery-guard

LOW=70          # 下限：降到它恢复充电
HIGH=90         # 上限：充到它停止充电（旁路直供）
TEMP_STOP=450   # 0.1℃ → 45℃ 停充
TEMP_RESUME=430 # 43℃ 以下才恢复

[ -r "$CONF" ] && . "$CONF"

if [ ! -e "$CHG/charge_control_end_threshold" ]; then
    echo "驱动缺少 charge_control_end_threshold" >&2
    exit 1
fi

log() { echo "$(date '+%F %T') $*"; }

set_thr() {
    [ "$(cat "$CHG/charge_control_end_threshold")" = "$1" ] && return 1
    echo "$1" > "$CHG/charge_control_end_threshold"
}

log "启动：capacity=$(cat "$BAT/capacity")% 窗口=${LOW}-${HIGH}%"

while true; do
    cap=$(cat "$BAT/capacity")
    temp=$(cat "$BAT/temp")

    if [ "$temp" -ge "$TEMP_STOP" ]; then
        if set_thr 1; then
            log "过热 $((temp / 10))℃：停止充电"
        fi
    elif [ "$temp" -le "$TEMP_RESUME" ]; then
        if [ "$cap" -ge "$HIGH" ]; then
            if set_thr 0; then
                log "已到 ${cap}%：停止充电（旁路直供）"
            fi
        elif [ "$cap" -le "$LOW" ]; then
            if set_thr "$HIGH"; then
                log "已到 ${cap}%：恢复充电到 ${HIGH}%"
            fi
        fi
    fi

    sleep 60
done
