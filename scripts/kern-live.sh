#!/bin/sh
(while true; do sync /var/log/kern-live.log; sleep 1; done) &
exec cat /dev/kmsg >> /var/log/kern-live.log
