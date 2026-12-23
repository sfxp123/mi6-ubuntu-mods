#!/bin/sh
while true; do
  echo "$(date +%s) cap=$(cat /sys/class/power_supply/bms/capacity 2>/dev/null) v=$(cat /sys/class/power_supply/bms/voltage_now 2>/dev/null) i=$(cat /sys/class/power_supply/bms/current_now 2>/dev/null) t=$(cat /sys/class/power_supply/bms/temp 2>/dev/null) usb=$(cat /sys/class/power_supply/pmi8998_charger/current_now 2>/dev/null) cpu=$(cat /sys/class/thermal/thermal_zone3/temp 2>/dev/null)" >> /var/log/power-live.log
  sync /var/log/power-live.log
  sleep 2
done
